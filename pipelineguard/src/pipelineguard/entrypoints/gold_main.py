
from pathlib import Path

from pyspark.sql import SparkSession

from pipelineguard.transformations.gold import transform_gold


def main():

    project_root = Path(__file__).resolve().parents[1]

    spark = (
        SparkSession.builder
        .appName("PipelineGuard-Gold")
        .master("local[*]")
        .getOrCreate()
    )

    source_dir = project_root / "data" / "silver"
    target_dir = project_root / "data" / "gold"

    if not source_dir.exists():
        raise FileNotFoundError(
            f"Silver directory not found: {source_dir}"
        )

    target_dir.mkdir(parents=True, exist_ok=True)

    # Get all Silver dataset directories
    silver_datasets = sorted(
        path for path in source_dir.iterdir()
        if path.is_dir() and path.name.endswith("_clean")
    )

    if not silver_datasets:
        print("No Silver datasets found.")
        return

    try:
        # Process every Silver dataset
        for dataset_path in silver_datasets:

            dataset_name = dataset_path.name

            # Convert job_runs_clean -> job_runs_summary
            gold_dataset_name = dataset_name.replace(
                "_clean", "_summary"
            )

            target_path = target_dir / gold_dataset_name

            print(
                f"Processing: {dataset_name}"
            )

            transform_gold(
                spark=spark,
                source_path=str(dataset_path),
                target_path=str(target_path)
            )

        print("All Gold datasets processed successfully!")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
