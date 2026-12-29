
import os

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def transform_silver(
    spark: SparkSession,
    source_path: str,
    target_path: str
) -> None:
    """
    Transform local Bronze Delta data into Silver Delta data.
    """

    # Validate Bronze source
    if not os.path.exists(source_path):
        raise FileNotFoundError(
            f"Bronze Delta path not found: {source_path}"
        )

    # Identify source table from directory name
    source_name = os.path.basename(
        os.path.normpath(source_path)
    )

    # Read Bronze Delta data
    df = (
        spark.read
        .format("delta")
        .load(source_path)
    )

    # Remove exact duplicate records
    df = df.dropDuplicates()

    # Clean string columns
    for column, data_type in df.dtypes:

        if data_type == "string":
            df = df.withColumn(
                column,
                F.trim(F.col(column))
            )

    # Standardize status columns
    for column in ["status", "run_status", "task_status"]:

        if column in df.columns:
            df = df.withColumn(
                column,
                F.upper(F.col(column))
            )

    # Convert timestamp columns
    timestamp_columns = [
        "start_time",
        "end_time",
        "created_at",
        "updated_at",
        "event_time",
        "event_timestamp",
        "timestamp"
    ]

    for column in timestamp_columns:

        if column in df.columns:
            df = df.withColumn(
                column,
                F.to_timestamp(F.col(column))
            )

    # Calculate duration for job_runs only
    if source_name == "job_runs":

        if (
            "start_time" in df.columns
            and "end_time" in df.columns
        ):
            df = df.withColumn(
                "duration_seconds",
                F.unix_timestamp("end_time")
                - F.unix_timestamp("start_time")
            )

    # Create target directory
    os.makedirs(
        os.path.dirname(os.path.abspath(target_path)),
        exist_ok=True
    )

    # Write Silver Delta data
    (
        df.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(target_path)
    )

    print(
        f"Silver transformation completed: {target_path}"
    )
