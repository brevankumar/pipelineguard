from pyspark.sql import SparkSession

from pipelineguard.lakehouse.gold import transform_gold


def main():

    spark = SparkSession.builder.getOrCreate()

    source_schema = "pipelineguard.silver"
    target_schema = "pipelineguard.gold"

    # Create Gold schema
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {target_schema}")

    # Get all Silver tables
    tables = spark.catalog.listTables(source_schema)

    # Process all Silver datasets
    for table in tables:

        source_table = f"{source_schema}.{table.name}"

        target_table = (
            f"{target_schema}.{table.name.replace('_clean', '_summary')}"
        )

        print(f"Processing: {source_table}")

        transform_gold(
            spark=spark,
            source_table=source_table,
            target_table=target_table
        )

    print("All Gold datasets processed successfully!")


if __name__ == "__main__":
    main()