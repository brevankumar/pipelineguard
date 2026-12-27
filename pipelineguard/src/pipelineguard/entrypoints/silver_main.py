from pyspark.sql import SparkSession

from pipelineguard.lakehouse.silver import transform_silver


def main():

    spark = SparkSession.builder.getOrCreate()

    source_schema = "pipelineguard.bronze"
    target_schema = "pipelineguard.silver"

    # Create Silver schema
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {target_schema}")

    # Get all Bronze tables
    tables = spark.catalog.listTables(source_schema)

    # Process every Bronze table
    for table in tables:

        source_table = f"{source_schema}.{table.name}"

        target_table = f"{target_schema}.{table.name}_clean"

        print(f"Starting transformation: {source_table}")

        transform_silver(
            spark=spark,
            source_table=source_table,
            target_table=target_table
        )

    print("All Silver datasets processed successfully!")


if __name__ == "__main__":
    main()