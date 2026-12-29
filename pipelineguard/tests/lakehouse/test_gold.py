
import pytest

from pipelineguard.lakehouse.gold import transform_gold


def _write_delta(df, path):
    (
        df.write
        .format("delta")
        .mode("overwrite")
        .save(str(path))
    )


def _read_delta(spark, path):
    return (
        spark.read
        .format("delta")
        .load(str(path))
    )


def test_gold_aggregates_job_runs(spark, tmp_path):
    source_path = tmp_path / "silver" / "job_runs_clean"
    target_path = tmp_path / "gold" / "job_runs_summary"

    source_path.mkdir(parents=True)

    df = spark.createDataFrame(
        [
            ("workspace_1", "101", "daily_job", "SUCCESS", 300),
            ("workspace_1", "101", "daily_job", "FAILED", 600),
            ("workspace_1", "101", "daily_job", "SUCCESS", 300),
        ],
        [
            "workspace_id",
            "job_id",
            "job_name",
            "status",
            "duration_seconds"
        ]
    )

    _write_delta(df, source_path)

    transform_gold(
        spark=spark,
        source_path=str(source_path),
        target_path=str(target_path)
    )

    result = _read_delta(spark, target_path)

    row = result.first()

    assert result.count() == 1
    assert row["total_runs"] == 3
    assert row["failed_runs"] == 1
    assert row["successful_runs"] == 2
    assert row["avg_duration_seconds"] == 400.0


def test_gold_aggregates_task_runs(spark, tmp_path):
    source_path = tmp_path / "silver" / "task_runs_clean"
    target_path = tmp_path / "gold" / "task_runs_summary"

    source_path.mkdir(parents=True)

    df = spark.createDataFrame(
        [
            ("101", "extract", "SUCCESS"),
            ("101", "extract", "FAILED"),
            ("101", "load", "SUCCESS"),
        ],
        ["job_id", "task_key", "status"]
    )

    _write_delta(df, source_path)

    transform_gold(
        spark=spark,
        source_path=str(source_path),
        target_path=str(target_path)
    )

    result = _read_delta(spark, target_path)

    extract_row = (
        result.filter(result.task_key == "extract").first()
    )

    load_row = (
        result.filter(result.task_key == "load").first()
    )

    assert extract_row["total_tasks"] == 2
    assert extract_row["failed_tasks"] == 1

    assert load_row["total_tasks"] == 1
    assert load_row["failed_tasks"] == 0


def test_gold_aggregates_pipeline_events(spark, tmp_path):
    source_path = tmp_path / "silver" / "pipeline_events_clean"
    target_path = tmp_path / "gold" / "pipeline_events_summary"

    source_path.mkdir(parents=True)

    df = spark.createDataFrame(
        [
            ("JOB_STARTED",),
            ("JOB_STARTED",),
            ("JOB_FAILED",),
        ],
        ["event_type"]
    )

    _write_delta(df, source_path)

    transform_gold(
        spark=spark,
        source_path=str(source_path),
        target_path=str(target_path)
    )

    result = _read_delta(spark, target_path)

    counts = {
        row["event_type"]: row["count"]
        for row in result.collect()
    }

    assert counts["JOB_STARTED"] == 2
    assert counts["JOB_FAILED"] == 1


def test_gold_uses_fallback_for_unknown_dataset(
    spark, tmp_path
):
    source_path = tmp_path / "silver" / "unknown_dataset_clean"
    target_path = tmp_path / "gold" / "unknown_dataset_summary"

    source_path.mkdir(parents=True)

    df = spark.createDataFrame(
        [
            ("record_1",),
            ("record_2",),
            ("record_3",)
        ],
        ["record_id"]
    )

    _write_delta(df, source_path)

    transform_gold(
        spark=spark,
        source_path=str(source_path),
        target_path=str(target_path)
    )

    result = _read_delta(spark, target_path)

    assert result.first()["total_records"] == 3


def test_gold_missing_source_directory(
    spark, tmp_path
):
    source_path = tmp_path / "missing"
    target_path = tmp_path / "gold" / "missing_summary"

    with pytest.raises(FileNotFoundError):
        transform_gold(
            spark=spark,
            source_path=str(source_path),
            target_path=str(target_path)
        )
