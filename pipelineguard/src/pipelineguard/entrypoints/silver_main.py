
from pathlib import Path

from pyspark.sql import SparkSession

from pipelineguard.transformations.silver import transform_silver


def main():

    project_root = Path(__file__).resolve().parents[1]

    spark = (
        SparkSession.builder
        .appName("PipelineGuard-Silver")
        .master("local[*]")
        .getOrCreate()
    )

    source_dir = project_root / "data" / "bronze"
    target_dir = project_root / "data" / "silver"

    if not source_dir.exists():
        raise FileNotFoundError(
            f"Bronze directory not found: {source_dir}"
        )

    target_dir.mkdir(parents=True, exist_ok=True)

    # Get all Bronze dataset directories
    bronze_datasets = sorted(
        path for path in source_dir.iterdir()
        if path.is_dir()
    )

    if not bronze_datasets:
        print("No Bronze datasets found.")
        return

    try:
        # Process every Bronze dataset
        for dataset_path in bronze_datasets:

            dataset_name = dataset_path.name

            silver_dataset_name = f"{dataset_name}_clean"

            target_path = target_dir / silver_dataset_name

            print(
                f"Starting transformation: {dataset_name}"
            )

            transform_silver(
                spark=spark,
                source_path=str(dataset_path),
                target_path=str(target_path)
            )

        print("All Silver datasets processed successfully!")

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
