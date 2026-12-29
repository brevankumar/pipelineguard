import math
import time
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any, Protocol


class StatementExecutionService(Protocol):
    def execute_statement(
        self,
        statement: str,
        warehouse_id: str,
        *,
        wait_timeout: str | None = None,
    ) -> object: ...

    def get_statement(self, statement_id: str) -> object: ...

    def get_statement_result_chunk_n(
        self,
        statement_id: str,
        chunk_index: int,
    ) -> object: ...


class WorkspaceSqlClient(Protocol):
    statement_execution: StatementExecutionService


def _create_workspace_client() -> WorkspaceSqlClient:
    try:
        from databricks.sdk import WorkspaceClient
    except ImportError as exc:
        raise RuntimeError(
            "Databricks billing ingestion requires the databricks extra. "
            "Install it with `pip install -e '.[databricks]'`."
        ) from exc

    return WorkspaceClient()


def _field(value: object, name: str) -> object | None:
    if isinstance(value, Mapping):
        return value.get(name)
    return getattr(value, name, None)


def _enum_text(value: object | None) -> str | None:
    if value is None:
        return None
    value = getattr(value, "value", value)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Databricks returned an invalid statement status.")
    return value.upper()


def _statement_state(response: object) -> str:
    status = _field(response, "status")
    state = _enum_text(_field(status, "state"))
    if state is None:
        raise RuntimeError("Databricks returned a statement without a status.")
    return state


def _statement_error(response: object, state: str) -> RuntimeError:
    status = _field(response, "status")
    error = _field(status, "error")
    message = _field(error, "message")
    detail = f": {message}" if isinstance(message, str) and message else ""
    statement_id = _field(response, "statement_id")
    statement_ref = f" {statement_id}" if isinstance(statement_id, str) else ""
    return RuntimeError(f"Databricks SQL statement{statement_ref} ended with {state}{detail}")


def _execute_statement(
    service: StatementExecutionService,
    statement: str,
    warehouse_id: str,
    timeout_seconds: int,
) -> object:
    deadline = time.monotonic() + timeout_seconds
    response = service.execute_statement(
        statement=statement,
        warehouse_id=warehouse_id,
        wait_timeout=f"{min(timeout_seconds, 50)}s",
    )
    state = _statement_state(response)
    while state in {"PENDING", "RUNNING"}:
        statement_id = _field(response, "statement_id")
        if not isinstance(statement_id, str) or not statement_id:
            raise RuntimeError("Databricks returned a running statement without an ID.")
        remaining_seconds = deadline - time.monotonic()
        if remaining_seconds <= 0:
            raise TimeoutError(
                f"Databricks SQL statement {statement_id} exceeded {timeout_seconds} seconds."
            )
        time.sleep(min(1.0, remaining_seconds))
        response = service.get_statement(statement_id=statement_id)
        state = _statement_state(response)

    if state != "SUCCEEDED":
        raise _statement_error(response, state)
    return response


def _statement_rows(
    service: StatementExecutionService,
    response: object,
) -> list[dict[str, object]]:
    manifest = _field(response, "manifest")
    schema = _field(manifest, "schema")
    columns = _field(schema, "columns")
    if not isinstance(columns, (list, tuple)) or not columns:
        raise RuntimeError("Databricks SQL response did not include a result schema.")

    column_names = []
    for column in columns:
        name = _field(column, "name")
        if not isinstance(name, str) or not name:
            raise RuntimeError("Databricks SQL response included an invalid column name.")
        column_names.append(name)
    if len(set(column_names)) != len(column_names):
        raise RuntimeError("Databricks SQL response included duplicate column names.")

    statement_id = _field(response, "statement_id")
    result = _field(response, "result")
    rows: list[dict[str, object]] = []
    seen_chunks: set[int] = set()
    while result is not None:
        data_array = _field(result, "data_array")
        if data_array is not None:
            if not isinstance(data_array, (list, tuple)):
                raise RuntimeError("Databricks SQL response included invalid row data.")
            for row in data_array:
                if not isinstance(row, (list, tuple)) or len(row) != len(column_names):
                    raise RuntimeError("Databricks SQL response row did not match its schema.")
                rows.append(dict(zip(column_names, row, strict=True)))

        next_chunk_index = _field(result, "next_chunk_index")
        if next_chunk_index is None:
            break
        if (
            isinstance(next_chunk_index, bool)
            or not isinstance(next_chunk_index, int)
            or next_chunk_index < 0
        ):
            raise RuntimeError("Databricks SQL response included an invalid chunk index.")
        if next_chunk_index in seen_chunks:
            raise RuntimeError("Databricks SQL response repeated a result chunk.")
        if not isinstance(statement_id, str) or not statement_id:
            raise RuntimeError("Databricks result has more chunks but no statement ID.")
        seen_chunks.add(next_chunk_index)
        result = service.get_statement_result_chunk_n(
            statement_id=statement_id,
            chunk_index=next_chunk_index,
        )

    return rows


def _required_text(row: Mapping[str, object], name: str) -> str:
    value = row.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Billing query returned an invalid {name}.")
    return value


def _optional_text(row: Mapping[str, object], name: str) -> str | None:
    value = row.get(name)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"Billing query returned an invalid {name}.")
    return value


def _optional_number(row: Mapping[str, object], name: str) -> float | None:
    value = row.get(name)
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"Billing query returned an invalid {name}.")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Billing query returned an invalid {name}.") from exc
    if not math.isfinite(number):
        raise ValueError(f"Billing query returned a non-finite {name}.")
    return number


def _normalize_usage(row: Mapping[str, object]) -> dict[str, Any]:
    usage_date = _required_text(row, "usage_date")
    try:
        normalized_date = date.fromisoformat(usage_date).isoformat()
    except ValueError as exc:
        raise ValueError("Billing query returned an invalid usage_date.") from exc

    usage_quantity = _optional_number(row, "usage_quantity")
    if usage_quantity is None:
        raise ValueError("Billing query returned a usage record without usage_quantity.")
    estimated_cost = _optional_number(row, "estimated_cost")
    record = {
        "usage_id": _required_text(row, "usage_id"),
        "workspace_id": _required_text(row, "workspace_id"),
        "job_id": _optional_text(row, "job_id"),
        "run_id": _optional_text(row, "run_id"),
        "usage_date": normalized_date,
        "compute_type": _optional_text(row, "compute_type"),
        "sku_name": _optional_text(row, "sku_name"),
        "usage_quantity": usage_quantity,
        "usage_unit": _optional_text(row, "usage_unit"),
        "estimated_cost": estimated_cost,
        "currency": _optional_text(row, "currency"),
        "cost_type": _optional_text(row, "cost_type"),
        "source_system": "DATABRICKS_SYSTEM_TABLES",
    }
    return {key: value for key, value in record.items() if value is not None}


def _build_usage_query(start_date: date, end_date: date, max_rows: int) -> str:
    return f"""
        WITH priced_usage AS (
            SELECT
                u.workspace_id,
                u.usage_metadata.job_id AS job_id,
                u.usage_metadata.job_run_id AS run_id,
                u.usage_date,
                u.usage_start_time,
                u.billing_origin_product AS compute_type,
                u.sku_name,
                u.usage_quantity,
                u.usage_unit,
                p.price_start_time,
                p.currency_code AS currency,
                TRY_CAST(
                    COALESCE(
                        p.pricing.effective_list.default,
                        p.pricing.default
                    ) AS DECIMAL(22, 10)
                ) AS unit_price
            FROM system.billing.usage AS u
            LEFT JOIN system.billing.list_prices AS p
                ON u.cloud = p.cloud
                AND u.sku_name = p.sku_name
                AND u.usage_start_time >= p.price_start_time
                AND (
                    u.usage_end_time <= p.price_end_time
                    OR p.price_end_time IS NULL
                )
            WHERE u.billing_origin_product = 'JOBS'
                AND u.usage_date >= DATE '{start_date.isoformat()}'
                AND u.usage_date < DATE '{end_date.isoformat()}'
        )
        SELECT
            SHA2(
                CONCAT_WS(
                    '|',
                    CAST(workspace_id AS STRING),
                    COALESCE(CAST(job_id AS STRING), ''),
                    COALESCE(CAST(run_id AS STRING), ''),
                    CAST(usage_date AS STRING),
                    COALESCE(currency, '')
                ),
                256
            ) AS usage_id,
            CAST(workspace_id AS STRING) AS workspace_id,
            CAST(job_id AS STRING) AS job_id,
            CAST(run_id AS STRING) AS run_id,
            CAST(usage_date AS STRING) AS usage_date,
            compute_type,
            CONCAT_WS(',', SORT_ARRAY(COLLECT_SET(sku_name))) AS sku_name,
            CASE
                WHEN COUNT(DISTINCT usage_unit) = 1
                    THEN CAST(SUM(usage_quantity) AS DOUBLE)
            END AS usage_quantity,
            CASE
                WHEN COUNT(DISTINCT usage_unit) = 1 THEN MIN(usage_unit)
                ELSE 'MIXED'
            END AS usage_unit,
            CASE
                WHEN COUNT(price_start_time) = COUNT(*)
                    THEN CAST(SUM(usage_quantity * unit_price) AS DOUBLE)
            END AS estimated_cost,
            currency,
            CASE
                WHEN COUNT(price_start_time) = COUNT(*)
                    THEN 'DATABRICKS_LIST_PRICE_ESTIMATE'
            END AS cost_type
        FROM priced_usage
        GROUP BY workspace_id, job_id, run_id, usage_date, compute_type, currency
        HAVING SUM(usage_quantity) != 0
        ORDER BY MIN(usage_start_time), usage_id
        LIMIT {max_rows + 1}
    """


def fetch_billing_usage(
    warehouse_id: str,
    start_date: date,
    end_date: date,
    client: WorkspaceSqlClient | None = None,
    *,
    max_rows: int = 10_000,
    timeout_seconds: int = 180,
) -> list[dict[str, Any]]:
    """Fetch Jobs billing usage and list-price estimates from system tables.

    The start date is inclusive and the end date is exclusive. Results are
    bounded so callers cannot accidentally export unbounded billing history.
    """
    if not isinstance(warehouse_id, str) or not warehouse_id.strip():
        raise ValueError("warehouse_id must be a non-empty string.")
    if not isinstance(start_date, date) or isinstance(start_date, datetime):
        raise ValueError("start_date must be a date.")
    if not isinstance(end_date, date) or isinstance(end_date, datetime):
        raise ValueError("end_date must be a date.")
    if start_date >= end_date:
        raise ValueError("start_date must be earlier than end_date.")
    if isinstance(max_rows, bool) or not isinstance(max_rows, int) or max_rows <= 0:
        raise ValueError("max_rows must be a positive integer.")
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, int)
        or timeout_seconds <= 0
    ):
        raise ValueError("timeout_seconds must be a positive integer.")

    workspace_client = client if client is not None else _create_workspace_client()
    query = _build_usage_query(start_date, end_date, max_rows)
    response = _execute_statement(
        workspace_client.statement_execution,
        statement=query,
        warehouse_id=warehouse_id,
        timeout_seconds=timeout_seconds,
    )
    rows = _statement_rows(workspace_client.statement_execution, response)
    if len(rows) > max_rows:
        raise ValueError(
            f"Billing query returned more than max_rows={max_rows}; "
            "narrow the date range or increase max_rows."
        )
    return [_normalize_usage(row) for row in rows]
