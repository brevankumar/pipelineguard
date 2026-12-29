import json
import sys
from datetime import date
from types import SimpleNamespace

import pytest

from pipelineguard.entrypoints import billing_main
from pipelineguard.ingestion.billing import fetch_billing_usage

RESULT_COLUMNS = [
    "usage_id",
    "workspace_id",
    "job_id",
    "run_id",
    "usage_date",
    "compute_type",
    "sku_name",
    "usage_quantity",
    "usage_unit",
    "estimated_cost",
    "currency",
    "cost_type",
]


def _response(
    rows: list[list[str | None]],
    next_chunk_index: int | None = None,
    *,
    state: str = "SUCCEEDED",
    error_message: str | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        statement_id="statement-1",
        status=SimpleNamespace(
            state=state,
            error=SimpleNamespace(message=error_message) if error_message else None,
        ),
        manifest=SimpleNamespace(
            schema=SimpleNamespace(columns=[SimpleNamespace(name=name) for name in RESULT_COLUMNS])
        ),
        result=SimpleNamespace(
            data_array=rows,
            next_chunk_index=next_chunk_index,
        ),
    )


def _billing_row(
    usage_id: str = "usage-1",
    estimated_cost: str | None = "0.42",
) -> list[str | None]:
    return [
        usage_id,
        "workspace-1",
        "42",
        "501",
        "2026-12-01",
        "JOBS",
        "STANDARD_JOBS_COMPUTE",
        "2.1",
        "DBU",
        estimated_cost,
        "USD" if estimated_cost else None,
        "DATABRICKS_LIST_PRICE_ESTIMATE" if estimated_cost else None,
    ]


def _cli_records(**kwargs: object) -> list[dict[str, str]]:
    assert kwargs["warehouse_id"] == "warehouse-1"
    assert kwargs["max_rows"] == 10_000
    return [{"usage_id": "usage-1"}]


def _empty_cli_records(**kwargs: object) -> list[dict[str, str]]:
    assert kwargs["warehouse_id"] == "warehouse-1"
    return []


class FakeStatementExecution:
    def __init__(
        self,
        response: SimpleNamespace,
        chunks: dict[int, SimpleNamespace] | None = None,
        poll_response: SimpleNamespace | None = None,
    ) -> None:
        self.response = response
        self.chunks = chunks or {}
        self.poll_response = poll_response
        self.statement: str | None = None
        self.warehouse_id: str | None = None
        self.chunk_calls: list[int] = []
        self.poll_calls: list[str] = []

    def execute_statement(
        self,
        statement: str,
        warehouse_id: str,
        *,
        wait_timeout: str | None = None,
    ) -> SimpleNamespace:
        assert wait_timeout == "50s"
        self.statement = statement
        self.warehouse_id = warehouse_id
        return self.response

    def get_statement(self, statement_id: str) -> SimpleNamespace:
        self.poll_calls.append(statement_id)
        if self.poll_response is None:
            raise AssertionError(f"Unexpected statement polling for {statement_id}.")
        return self.poll_response

    def get_statement_result_chunk_n(
        self,
        statement_id: str,
        chunk_index: int,
    ) -> SimpleNamespace:
        assert statement_id == "statement-1"
        self.chunk_calls.append(chunk_index)
        return self.chunks[chunk_index]


class FakeClient:
    def __init__(self, service: FakeStatementExecution) -> None:
        self.statement_execution = service


def test_fetch_billing_usage_builds_bounded_query_and_normalizes_rows() -> None:
    service = FakeStatementExecution(_response([_billing_row()]))

    records = fetch_billing_usage(
        warehouse_id="warehouse-1",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 8),
        client=FakeClient(service),
        max_rows=100,
    )

    assert records == [
        {
            "usage_id": "usage-1",
            "workspace_id": "workspace-1",
            "job_id": "42",
            "run_id": "501",
            "usage_date": "2026-12-01",
            "compute_type": "JOBS",
            "sku_name": "STANDARD_JOBS_COMPUTE",
            "usage_quantity": 2.1,
            "usage_unit": "DBU",
            "estimated_cost": 0.42,
            "currency": "USD",
            "cost_type": "DATABRICKS_LIST_PRICE_ESTIMATE",
            "source_system": "DATABRICKS_SYSTEM_TABLES",
        }
    ]
    assert service.warehouse_id == "warehouse-1"
    assert service.statement is not None
    assert "u.billing_origin_product = 'JOBS'" in service.statement
    assert "DATE '2026-12-01'" in service.statement
    assert "DATE '2026-12-08'" in service.statement
    assert "HAVING SUM(usage_quantity) != 0" in service.statement
    assert "COUNT(price_start_time) = COUNT(*)" in service.statement
    assert "LIMIT 101" in service.statement


def test_fetch_billing_usage_reads_all_statement_result_chunks() -> None:
    first_page = _response([_billing_row()], next_chunk_index=1)
    final_page = SimpleNamespace(
        data_array=[_billing_row("usage-2", None)],
        next_chunk_index=None,
    )
    service = FakeStatementExecution(first_page, {1: final_page})

    records = fetch_billing_usage(
        warehouse_id="warehouse-1",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 8),
        client=FakeClient(service),
    )

    assert [record["usage_id"] for record in records] == ["usage-1", "usage-2"]
    assert "estimated_cost" not in records[1]
    assert service.chunk_calls == [1]


def test_fetch_billing_usage_polls_until_statement_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = FakeStatementExecution(
        _response([], state="RUNNING"),
        poll_response=_response([_billing_row()]),
    )
    monkeypatch.setattr("pipelineguard.ingestion.billing.time.sleep", lambda _: None)

    records = fetch_billing_usage(
        warehouse_id="warehouse-1",
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 8),
        client=FakeClient(service),
    )

    assert len(records) == 1
    assert service.poll_calls == ["statement-1"]


def test_fetch_billing_usage_fails_instead_of_returning_a_truncated_result() -> None:
    service = FakeStatementExecution(_response([_billing_row("usage-1"), _billing_row("usage-2")]))

    with pytest.raises(ValueError, match="more than max_rows=1"):
        fetch_billing_usage(
            warehouse_id="warehouse-1",
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 8),
            client=FakeClient(service),
            max_rows=1,
        )


def test_fetch_billing_usage_surfaces_statement_failure() -> None:
    service = FakeStatementExecution(
        _response([], state="FAILED", error_message="Permission denied.")
    )

    with pytest.raises(RuntimeError, match="Permission denied"):
        fetch_billing_usage(
            warehouse_id="warehouse-1",
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 8),
            client=FakeClient(service),
        )


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"warehouse_id": ""}, "warehouse_id"),
        ({"start_date": "2026-12-01"}, "start_date"),
        (
            {"start_date": date(2026, 12, 8), "end_date": date(2026, 12, 1)},
            "earlier",
        ),
        ({"max_rows": 0}, "max_rows"),
    ],
)
def test_fetch_billing_usage_validates_arguments(
    kwargs: dict[str, object],
    message: str,
) -> None:
    arguments: dict[str, object] = {
        "warehouse_id": "warehouse-1",
        "start_date": date(2026, 12, 1),
        "end_date": date(2026, 12, 8),
        "client": FakeClient(FakeStatementExecution(_response([]))),
    }
    arguments.update(kwargs)

    with pytest.raises(ValueError, match=message):
        fetch_billing_usage(**arguments)


def test_billing_cli_writes_billing_usage_json(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    output_dir = tmp_path / "billing"
    monkeypatch.setattr(
        sys,
        "argv",
        ["billing_main", "--warehouse-id", "warehouse-1", "--output-dir", str(output_dir)],
    )
    monkeypatch.setattr(
        billing_main,
        "fetch_billing_usage",
        _cli_records,
    )

    billing_main.main()

    assert json.loads((output_dir / "billing_usage.json").read_text(encoding="utf-8")) == [
        {"usage_id": "usage-1"}
    ]


def test_billing_cli_rejects_stale_file_when_query_is_empty(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    output_dir = tmp_path / "billing"
    output_dir.mkdir()
    (output_dir / "billing_usage.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        ["billing_main", "--warehouse-id", "warehouse-1", "--output-dir", str(output_dir)],
    )
    monkeypatch.setattr(billing_main, "fetch_billing_usage", _empty_cli_records)

    with pytest.raises(FileExistsError, match="stale data"):
        billing_main.main()
