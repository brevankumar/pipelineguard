from pyspark.sql import SparkSession
from pipelineguard.detection.failures import detect_failed_jobs


def create_failure_incidents(
    spark: SparkSession,
    source_table: str,
    target_table: str
) -> None:

    # Read cleaned job execution data from Silver
    df = spark.table(source_table)

    # Filter failed jobs
    incidents = detect_failed_jobs(df)

    # Write failed jobs to Gold Delta table
    (
        incidents.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )

  