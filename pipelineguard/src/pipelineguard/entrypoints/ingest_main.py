import argparse

from pipelineguard.lakehouse.bronze import ingest_bronze
from pipelineguard.lakehouse.runtime import create_spark_session


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest local JSON source files into Bronze Delta."
    )
    parser.add_argument("--source", default="data/source")
    parser.add_argument("--bronze", default="data/lakehouse/bronze")
    args = parser.parse_args()

    spark = create_spark_session("PipelineGuard-Bronze")
    try:
        ingest_bronze(
            spark=spark,
            source_dir=args.source,
            target_dir=args.bronze,
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
