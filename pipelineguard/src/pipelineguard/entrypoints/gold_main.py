import argparse
from pathlib import Path

from pipelineguard.lakehouse.gold import transform_gold
from pipelineguard.lakehouse.runtime import (
    create_spark_session,
    get_delta_tables,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Aggregate Silver Delta tables into Gold."
    )
    parser.add_argument("--silver", default="data/lakehouse/silver")
    parser.add_argument("--gold", default="data/lakehouse/gold")
    args = parser.parse_args()

    source_tables = get_delta_tables(args.silver)
    target_dir = Path(args.gold)
    target_dir.mkdir(parents=True, exist_ok=True)

    spark = create_spark_session("PipelineGuard-Gold")
    try:
        for source_path in source_tables:
            transform_gold(
                spark=spark,
                source_path=str(source_path),
                target_path=str(target_dir / source_path.name),
            )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
