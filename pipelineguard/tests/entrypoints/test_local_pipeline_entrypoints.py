import sys
from types import SimpleNamespace

import pytest

from pipelineguard.detection import incident_manager
from pipelineguard.entrypoints import detection_main, gold_main, ingest_main, silver_main
from pipelineguard.lakehouse.runtime import get_delta_tables


class FakeSpark:
    def __init__(self):
        self.stopped = False

    def stop(self):
        self.stopped = True


def test_ingest_entrypoint_uses_bronze_ingestion(monkeypatch):
    spark = FakeSpark()
    session_names = []
    ingestion_calls = []
    monkeypatch.setattr(
        ingest_main,
        "create_spark_session",
        lambda name: session_names.append(name) or spark,
    )
    monkeypatch.setattr(
        ingest_main,
        "ingest_bronze",
        lambda **kwargs: ingestion_calls.append(kwargs),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["pipelineguard-ingest", "--source", "input", "--bronze", "bronze"],
    )

    ingest_main.main()

    assert session_names == ["PipelineGuard-Bronze"]
    assert ingestion_calls == [{
        "spark": spark,
        "source_dir": "input",
        "target_dir": "bronze",
    }]
    assert spark.stopped


@pytest.mark.parametrize(
    ("entrypoint", "arguments", "session_name", "transform_name"),
    [
        (
            silver_main,
            ["--bronze", "bronze"],
            "PipelineGuard-Silver",
            "transform_silver",
        ),
        (
            gold_main,
            ["--silver", "silver"],
            "PipelineGuard-Gold",
            "transform_gold",
        ),
    ],
)
def test_layer_entrypoints_transform_each_delta_table(
    monkeypatch,
    tmp_path,
    entrypoint,
    arguments,
    session_name,
    transform_name,
):
    source = tmp_path / "source" / "job_runs"
    (source / "_delta_log").mkdir(parents=True)
    target = tmp_path / "target"
    spark = FakeSpark()
    transforms = []
    monkeypatch.setattr(
        entrypoint,
        "create_spark_session",
        lambda name: spark if name == session_name else None,
    )
    monkeypatch.setattr(
        entrypoint,
        "get_delta_tables",
        lambda path: [source],
    )
    monkeypatch.setattr(
        entrypoint,
        transform_name,
        lambda **kwargs: transforms.append(kwargs),
    )
    target_option = "--silver" if entrypoint is silver_main else "--gold"
    monkeypatch.setattr(
        sys,
        "argv",
        ["pipelineguard-layer", *arguments, target_option, str(target)],
    )

    entrypoint.main()

    assert transforms == [{
        "spark": spark,
        "source_path": str(source),
        "target_path": str(target / "job_runs"),
    }]
    assert spark.stopped


def test_detection_entrypoint_uses_local_delta_paths(monkeypatch, tmp_path):
    source = tmp_path / "silver" / "job_runs"
    source.mkdir(parents=True)
    billing_source = tmp_path / "silver" / "billing_usage"
    billing_source.mkdir()
    target = tmp_path / "gold" / "failed_jobs"
    slow_target = tmp_path / "gold" / "slow_runs"
    cost_target = tmp_path / "gold" / "cost_spikes"
    spark = FakeSpark()
    calls = []
    monkeypatch.setattr(
        detection_main,
        "create_spark_session",
        lambda name: spark,
    )
    monkeypatch.setattr(
        detection_main,
        "create_failure_incidents_from_path",
        lambda **kwargs: calls.append(kwargs),
    )
    monkeypatch.setattr(
        detection_main,
        "create_slow_run_incidents_from_path",
        lambda **kwargs: calls.append(kwargs),
    )
    monkeypatch.setattr(
        detection_main,
        "create_cost_spike_incidents_from_path",
        lambda **kwargs: calls.append(kwargs),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "pipelineguard-detect",
            "--source",
            str(source),
            "--target",
            str(target),
            "--billing-source",
            str(billing_source),
            "--slow-target",
            str(slow_target),
            "--cost-target",
            str(cost_target),
            "--slow-run-threshold-seconds",
            "900",
            "--slow-run-baseline-multiplier",
            "2.5",
            "--cost-spike-threshold",
            "0.8",
            "--cost-spike-baseline-multiplier",
            "3",
            "--minimum-baseline-observations",
            "4",
        ],
    )

    detection_main.main()

    assert calls == [
        {
            "spark": spark,
            "source_path": str(source),
            "target_path": str(target),
        },
        {
            "spark": spark,
            "source_path": str(source),
            "target_path": str(slow_target),
            "threshold_seconds": 900.0,
            "baseline_multiplier": 2.5,
            "minimum_baseline_runs": 4,
        },
        {
            "spark": spark,
            "source_path": str(billing_source),
            "target_path": str(cost_target),
            "threshold_amount": 0.8,
            "baseline_multiplier": 3.0,
            "minimum_baseline_observations": 4,
        },
    ]
    assert spark.stopped


def test_detection_entrypoint_reports_missing_source(monkeypatch, tmp_path):
    monkeypatch.setattr(
        sys,
        "argv",
        ["pipelineguard-detect", "--source", str(tmp_path / "missing")],
    )
    monkeypatch.setattr(
        detection_main,
        "create_spark_session",
        lambda name: pytest.fail("Spark should not start without source data"),
    )

    with pytest.raises(FileNotFoundError, match="Silver Delta path not found"):
        detection_main.main()


def test_get_delta_tables_returns_only_delta_directories(tmp_path):
    delta_table = tmp_path / "job_runs"
    (delta_table / "_delta_log").mkdir(parents=True)
    (tmp_path / "not_delta").mkdir()

    assert get_delta_tables(tmp_path) == [delta_table]


def test_get_delta_tables_rejects_missing_or_empty_directory(tmp_path):
    with pytest.raises(FileNotFoundError):
        get_delta_tables(tmp_path / "missing")

    with pytest.raises(RuntimeError, match="No Delta tables found"):
        get_delta_tables(tmp_path)


def test_failure_detection_reads_and_writes_delta_paths(monkeypatch, tmp_path):
    source_frame = object()
    incidents_frame = SimpleNamespace(write=None)

    class FakeWriter:
        def __init__(self):
            self.options = []
            self.target = None

        def format(self, value):
            assert value == "delta"
            return self

        def mode(self, value):
            assert value == "overwrite"
            return self

        def option(self, name, value):
            self.options.append((name, value))
            return self

        def save(self, target):
            self.target = target

    writer = FakeWriter()
    incidents_frame.write = writer

    class FakeReader:
        def format(self, value):
            assert value == "delta"
            return self

        def load(self, source):
            assert source == str(tmp_path / "silver")
            return source_frame

    class Spark:
        read = FakeReader()

    monkeypatch.setattr(
        incident_manager,
        "detect_failed_jobs",
        lambda frame: incidents_frame if frame is source_frame else None,
    )

    incident_manager.create_failure_incidents_from_path(
        spark=Spark(),
        source_path=str(tmp_path / "silver"),
        target_path=str(tmp_path / "gold" / "failed_jobs"),
    )

    assert writer.target == str(tmp_path / "gold" / "failed_jobs")
    assert writer.options == [("overwriteSchema", "true")]
