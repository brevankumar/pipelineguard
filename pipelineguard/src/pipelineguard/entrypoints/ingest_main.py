from pyspark.sql import SparkSession

from pipelineguard.lakehouse.bronze import ingest_bronze


def main():

    spark = SparkSession.builder.getOrCreate()

    source_dir = "/Volumes/pipelineguard/files/project_files"

    target_schema = "pipelineguard.bronze"

    ingest_bronze(
        spark=spark,
        source_dir=source_dir,
        target_schema=target_schema
    )


if __name__ == "__main__":
    main()