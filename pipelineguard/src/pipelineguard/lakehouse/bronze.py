
import os
from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def ingest_bronze(
    spark: SparkSession,
    source_dir: str,
    target_schema: str
) -> None:

    # Create Bronze schema
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {target_schema}")

    # Check source directory
    if not os.path.isdir(source_dir):
        raise FileNotFoundError(
            f"Source directory not found: {source_dir}"
        )

    # List JSON files from Volume
    files = os.listdir(source_dir)

    for file_name in files:

        # Process only JSON files
        if not file_name.endswith(".json"):
            continue

        # Exclude evaluation dataset
        if file_name == "agent_evaluation.json":
            continue

        file_path = os.path.join(source_dir, file_name)

        if not os.path.isfile(file_path):
            continue

        # Create target table name
        table_name = file_name.replace(".json", "")
        target_table = f"{target_schema}.{table_name}"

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

        # Write Bronze Delta table
        (
            df.write
            .format("delta")
            .mode("overwrite")
            .option("overwriteSchema", "true")
            .saveAsTable(target_table)
        )

        print(f"Loaded table: {target_table}")
        print(f"Records loaded: {df.count()}")

    print("Bronze ingestion completed successfully!")
