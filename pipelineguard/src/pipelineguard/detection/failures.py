from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def detect_failed_jobs(df: DataFrame) -> DataFrame:
    return df.filter(
        F.col("status") == "FAILED"
    )

def detect_failed_tasks(df: DataFrame) -> DataFrame:

    if "task_status" not in df.columns:
        raise ValueError("Required column 'task_status' is missing")

    failed_tasks = df.filter(
        F.upper(F.trim(F.col("task_status"))) == "FAILED"
    )

    failed_tasks = failed_tasks.withColumn(
        "incident_type",
        F.lit("TASK_FAILURE")
    )

    failed_tasks = failed_tasks.withColumn(
        "incident_detected_at",
        F.current_timestamp()
    )

    return failed_tasks


from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def detect_failed_data_quality(df: DataFrame) -> DataFrame:

    if "check_status" not in df.columns:
        raise ValueError("Required column 'check_status' is missing")

    failed_checks = df.filter(
        F.upper(F.trim(F.col("check_status"))).isin(
            "FAIL", "FAILED"
        )
    )

    failed_checks = failed_checks.withColumn(
        "incident_type",
        F.lit("DATA_QUALITY_FAILURE")
    )

    failed_checks = failed_checks.withColumn(
        "incident_detected_at",
        F.current_timestamp()
    )

    return failed_checks



def detect_failed_ingestions(df: DataFrame) -> DataFrame:

    if "batch_status" not in df.columns:
        raise ValueError("Required column 'batch_status' is missing")

    failed_ingestions = df.filter(
        F.upper(F.trim(F.col("batch_status"))).isin(
            "FAIL", "FAILED", "ERROR"
        )
    )

    failed_ingestions = failed_ingestions.withColumn(
        "incident_type",
        F.lit("INGESTION_FAILURE")
    )

    failed_ingestions = failed_ingestions.withColumn(
        "incident_detected_at",
        F.current_timestamp()
    )

    return failed_ingestions



def detect_alerts(df: DataFrame) -> DataFrame:

    required_columns = [
        "alert_id",
        "alert_status",
        "severity"
    ]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Required column '{column}' is missing"
            )

    # Identify active alerts
    active_alerts = df.filter(
        F.upper(F.trim(F.col("alert_status"))).isin(
            "OPEN", "ACKNOWLEDGED"
        )
    )

    # Add incident classification
    active_alerts = active_alerts.withColumn(
        "incident_type",
        F.lit("ALERT")
    )

    # Normalize severity
    active_alerts = active_alerts.withColumn(
        "severity",
        F.upper(F.trim(F.col("severity")))
    )

    # Add detection timestamp
    active_alerts = active_alerts.withColumn(
        "incident_detected_at",
        F.current_timestamp()
    )

    return active_alerts











