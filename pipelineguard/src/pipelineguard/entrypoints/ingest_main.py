
from pathlib import Path

from pyspark.sql import SparkSession

from pipelineguard.ingestion.bronze import ingest_bronze


def main():

    project_root = Path(__file__).resolve().parents[1]

    spark = (
        SparkSession.builder
        .appName("PipelineGuard-Bronze")
        .master("local[*]")
        .getOrCreate()
    )

    source_dir = project_root / "resources" / "errors"

    target_dir = project_root / "data" / "bronze"

    try:
        ingest_bronze(
            spark=spark,
            source_dir=str(source_dir),
            target_dir=str(target_dir)
        )

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
