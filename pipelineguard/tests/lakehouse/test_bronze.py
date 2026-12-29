
import json

import pytest

from pipelineguard.lakehouse.bronze import ingest_bronze


def _write_json(path, records):
    path.write_text(
        json.dumps(records),
        encoding="utf-8"
    )


def test_bronze_ingests_multiple_json_files(
    spark, tmp_path
):
    source_dir = tmp_path / "input"
    target_dir = tmp_path / "bronze"

    source_dir.mkdir()

    _write_json(
        source_dir / "job_runs.json",
        [
            {"job_id": "101", "status": "SUCCESS"},
            {"job_id": "102", "status": "FAILED"}
        ]
    )

    _write_json(
        source_dir / "task_runs.json",
        [
            {"task_key": "task_1", "status": "SUCCESS"}
        ]
    )

    ingest_bronze(
        spark=spark,
        source_dir=str(source_dir),
        target_dir=str(target_dir)
    )

    job_runs = (
        spark.read.format("delta")
        .load(str(target_dir / "job_runs"))
    )

    task_runs = (
        spark.read.format("delta")
        .load(str(target_dir / "task_runs"))
    )

    assert job_runs.count() == 2
    assert task_runs.count() == 1

    assert "_source_file" in job_runs.columns
    assert "_ingested_at" in job_runs.columns

    assert (
        job_runs
        .filter(job_runs["_source_file"] == "job_runs.json")
        .count()
        == 2
    )


def test_bronze_excludes_agent_evaluation(
    spark, tmp_path
):
    source_dir = tmp_path / "input"
    target_dir = tmp_path / "bronze"

    source_dir.mkdir()

    _write_json(
        source_dir / "job_runs.json",
        [{"job_id": "101", "status": "SUCCESS"}]
    )

    _write_json(
        source_dir / "agent_evaluation.json",
        [{"question": "test", "answer": "test"}]
    )

    ingest_bronze(
        spark=spark,
        source_dir=str(source_dir),
        target_dir=str(target_dir)
    )

    assert (target_dir / "job_runs").exists()
    assert not (target_dir / "agent_evaluation").exists()


def test_bronze_missing_source_directory(
    spark, tmp_path
):
    source_dir = tmp_path / "missing"
    target_dir = tmp_path / "bronze"

    with pytest.raises(FileNotFoundError):
        ingest_bronze(
            spark=spark,
            source_dir=str(source_dir),
            target_dir=str(target_dir)
        )


def test_bronze_ignores_non_json_files(
    spark, tmp_path
):
    source_dir = tmp_path / "input"
    target_dir = tmp_path / "bronze"

    source_dir.mkdir()

    _write_json(
        source_dir / "job_runs.json",
        [{"job_id": "101", "status": "SUCCESS"}]
    )

    (source_dir / "notes.txt").write_text(
        "This file should not be ingested.",
        encoding="utf-8"
    )

    ingest_bronze(
        spark=spark,
        source_dir=str(source_dir),
        target_dir=str(target_dir)
    )

    assert (target_dir / "job_runs").exists()
    assert not (target_dir / "notes").exists()
