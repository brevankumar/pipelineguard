from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def detect_failed_jobs(df: DataFrame) -> DataFrame:
    return df.filter(
        F.col("status") == "FAILED"
    )