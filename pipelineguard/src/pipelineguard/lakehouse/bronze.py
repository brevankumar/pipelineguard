
import os

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def ingest_bronze(
    spark: SparkSession,
    source_dir: str,
    target_dir: str
) -> None:
    """
    Ingest JSON files into local Bronze Delta tables.

    Each JSON file is written to a separate Delta directory.
    """

    # Validate source directory
    if not os.path.isdir(source_dir):
        raise FileNotFoundError(
            f"Source directory not found: {source_dir}"
        )

    # Create local Bronze directory
    os.makedirs(target_dir, exist_ok=True)

    # List JSON files
    files = sorted(os.listdir(source_dir))

    json_files = [
        file_name
        for file_name in files
        if file_name.lower().endswith(".json")
        and file_name.lower() != "agent_evaluation.json"
        and os.path.isfile(os.path.join(source_dir, file_name))
    ]

    if not json_files:
        print("No JSON files found for Bronze ingestion.")
        return

    for file_name in json_files:

        file_path = os.path.join(source_dir, file_name)

        # Derive local Delta table directory
        table_name = os.path.splitext(file_name)[0]
        target_path = os.path.join(target_dir, table_name)

        print(f"Processing: {file_name}")

        # Read JSON file
        df = (
            spark.read
            .option("multiLine", True)
            .option("mode", "PERMISSIVE")
            .json(file_path)
        )

        # Add ingestion metadata
        df = (
            df
            .withColumn("_source_file", F.lit(file_name))
            .withColumn("_ingested_at", F.current_timestamp())
        )

        # Count records before writing
        record_count = df.count()

        # Write local Bronze Delta data
        (
            df.write
            .format("delta")
            .mode("overwrite")
            .option("overwriteSchema", "true")
            .save(target_path)
        )

        print(f"Loaded Delta path: {target_path}")
        print(f"Records loaded: {record_count}")

    print("Local Bronze ingestion completed successfully!")
