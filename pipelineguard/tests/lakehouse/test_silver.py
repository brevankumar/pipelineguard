
import pytest

from pyspark.sql import functions as F

from pipelineguard.lakehouse.silver import transform_silver


def test_silver_cleans_job_runs(spark, tmp_path):
    source_path = tmp_path / "bronze" / "job_runs"
    target_path = tmp_path / "silver" / "job_runs_clean"

    source_path.mkdir(parents=True)

    source_df = spark.createDataFrame(
        [
            (
                " 101 ",
                " success ",
                " 2026-12-28 10:00:00 ",
                " 2026-12-28 10:05:00 "
            ),
            (
                " 101 ",
                " success ",
                " 2026-12-28 10:00:00 ",
                " 2026-12-28 10:05:00 "
            ),
            (
                " 102 ",
                " failed ",
                " 2026-12-28 11:00:00 ",
                " 2026-12-28 11:10:00 "
            )
        ],
        [
            "job_id",
            "status",
            "start_time",
            "end_time"
        ]
    )

    (
        source_df.write
        .format("delta")
        .mode("overwrite")
        .save(str(source_path))
    )

    transform_silver(
        spark=spark,
        source_path=str(source_path),
        target_path=str(target_path)
    )

    result = (
        spark.read.format("delta")
        .load(str(target_path))
    )

    rows = result.orderBy("job_id").collect()

    # Exact duplicate rows should be removed.
    assert result.count() == 2

    # String values should be trimmed.
    assert rows[0]["job_id"] == "101"

    # Status should be standardized.
    assert rows[0]["status"] == "SUCCESS"
    assert rows[1]["status"] == "FAILED"

    # Timestamp columns should be converted.
    assert dict(result.dtypes)["start_time"] == "timestamp"
    assert dict(result.dtypes)["end_time"] == "timestamp"

    # Job duration should be calculated in seconds.
    assert rows[0]["duration_seconds"] == 300
    assert rows[1]["duration_seconds"] == 600


def test_silver_removes_exact_duplicates(
    spark, tmp_path
):
    source_path = tmp_path / "bronze" / "other_dataset"
    target_path = tmp_path / "silver" / "other_dataset_clean"

    source_path.mkdir(parents=True)

    source_df = spark.createDataFrame(
        [
            ("101", "SUCCESS"),
            ("101", "SUCCESS"),
            ("102", "FAILED")
        ],
        ["job_id", "status"]
    )

    (
        source_df.write
        .format("delta")
        .mode("overwrite")
        .save(str(source_path))
    )

    transform_silver(
        spark=spark,
        source_path=str(source_path),
        target_path=str(target_path)
    )

    result = (
        spark.read.format("delta")
        .load(str(target_path))
    )

    assert result.count() == 2


def test_silver_missing_source_directory(
    spark, tmp_path
):
    source_path = tmp_path / "missing"
    target_path = tmp_path / "silver" / "missing_clean"

    with pytest.raises(FileNotFoundError):
        transform_silver(
            spark=spark,
            source_path=str(source_path),
            target_path=str(target_path)
        )


def test_silver_converts_available_timestamp_columns(
    spark, tmp_path
):
    source_path = tmp_path / "bronze" / "events"
    target_path = tmp_path / "silver" / "events_clean"

    source_path.mkdir(parents=True)

    source_df = spark.createDataFrame(
        [
            ("event_1", "2026-12-28 12:30:00")
        ],
        ["event_id", "event_time"]
    )

    (
        source_df.write
        .format("delta")
        .mode("overwrite")
        .save(str(source_path))
    )

    transform_silver(
        spark=spark,
        source_path=str(source_path),
        target_path=str(target_path)
    )

    result = (
        spark.read.format("delta")
        .load(str(target_path))
    )

    assert dict(result.dtypes)["event_time"] == "timestamp"
