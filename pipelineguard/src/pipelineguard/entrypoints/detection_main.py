
from pathlib import Path

from pyspark.sql import SparkSession

from pipelineguard.detection.incident_manager import (
    create_failure_incidents
)


def main():

    project_root = Path(__file__).resolve().parents[1]

    spark = (
        SparkSession.builder
        .appName("PipelineGuard-Incident-Detection")
        .master("local[*]")
        .getOrCreate()
    )

    source_path = (
        project_root / "data" / "silver" / "job_runs_clean"
    )

    target_path = (
        project_root / "data" / "gold" / "failed_jobs"
    )

    try:

        # Check whether the Silver Delta dataset exists
        if source_path.exists():

            print("Detecting job failures...")

            create_failure_incidents(
                spark=spark,
                source_path=str(source_path),
                target_path=str(target_path)
            )

        else:
            print("Job runs Silver dataset not found.")

        print(
            "PipelineGuard incident detection completed!"
        )

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
