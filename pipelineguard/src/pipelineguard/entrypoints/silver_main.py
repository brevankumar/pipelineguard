import argparse
from pathlib import Path

from pipelineguard.lakehouse.runtime import (
    create_spark_session,
    get_delta_tables,
)
from pipelineguard.lakehouse.silver import transform_silver


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Transform Bronze Delta tables into Silver."
    )
    parser.add_argument("--bronze", default="data/lakehouse/bronze")
    parser.add_argument("--silver", default="data/lakehouse/silver")
    args = parser.parse_args()

    source_tables = get_delta_tables(args.bronze)
    target_dir = Path(args.silver)
    target_dir.mkdir(parents=True, exist_ok=True)

    spark = create_spark_session("PipelineGuard-Silver")
    try:
        for source_path in source_tables:
            transform_silver(
                spark=spark,
                source_path=str(source_path),
                target_path=str(target_dir / source_path.name),
            )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
