from collections.abc import Callable
from typing import Any

from delta.tables import DeltaTable
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from pipelineguard.detection.cost_spikes import detect_cost_spikes
from pipelineguard.detection.failures import (
    detect_alerts,
    detect_failed_data_quality,
    detect_failed_ingestions,
    detect_failed_jobs,
    detect_failed_tasks,
)
from pipelineguard.detection.slow_runs import detect_slow_runs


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


def create_failure_incidents_from_path(
    spark: SparkSession,
    source_path: str,
    target_path: str,
) -> None:
    """Detect failed jobs from a local Silver Delta path."""
    _write_detection_results(
        spark=spark,
        source_path=source_path,
        target_path=target_path,
        detector=detect_failed_jobs,
    )


def create_slow_run_incidents_from_path(
    spark: SparkSession,
    source_path: str,
    target_path: str,
    threshold_seconds: float | None = None,
    baseline_multiplier: float | None = 2.0,
    minimum_baseline_runs: int = 3,
) -> None:
    """Detect slow runs from a local Silver Delta path."""
    _write_detection_results(
        spark=spark,
        source_path=source_path,
        target_path=target_path,
        detector=detect_slow_runs,
        threshold_seconds=threshold_seconds,
        baseline_multiplier=baseline_multiplier,
        minimum_baseline_runs=minimum_baseline_runs,
    )


def create_cost_spike_incidents_from_path(
    spark: SparkSession,
    source_path: str,
    target_path: str,
    threshold_amount: float | None = None,
    baseline_multiplier: float | None = 2.0,
    minimum_baseline_observations: int = 3,
) -> None:
    """Detect cost spikes from a local Silver Delta path."""
    _write_detection_results(
        spark=spark,
        source_path=source_path,
        target_path=target_path,
        detector=detect_cost_spikes,
        threshold_amount=threshold_amount,
        baseline_multiplier=baseline_multiplier,
        minimum_baseline_observations=minimum_baseline_observations,
    )


def _write_detection_results(
    spark: SparkSession,
    source_path: str,
    target_path: str,
    detector: Callable[..., DataFrame],
    **detector_options: Any,
) -> None:
    """Run a DataFrame detector and overwrite its local Delta output."""
    source = spark.read.format("delta").load(source_path)
    incidents = detector(source, **detector_options)

    (
        incidents.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(target_path)
    )


def create_task_failure_incidents(
    spark: SparkSession,
    source_table: str,
    target_table: str
):

    # Read Silver task records
    df = spark.table(source_table)

    # Detect failed tasks
    incidents = detect_failed_tasks(df)

    # Save task failure records
    (
        incidents.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )

    print(f"Task failure table created: {target_table}")
    print(f"Total failed tasks: {incidents.count()}")

def create_data_quality_incidents(
    spark: SparkSession,
    source_table: str,
    target_table: str
):

    # Read Silver data quality results
    df = spark.table(source_table)

    # Detect failed quality checks
    incidents = detect_failed_data_quality(df)

    # Save detected failures
    (
        incidents.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )

    print(f"Data quality incident table created: {target_table}")
    print(f"Total failed quality checks: {incidents.count()}")


def create_ingestion_failure_incidents(
    spark: SparkSession,
    source_table: str,
    target_table: str
):

    df = spark.table(source_table)

    incidents = detect_failed_ingestions(df)

    (
        incidents.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )

    print(f"Ingestion failure table created: {target_table}")
    print(f"Total failed ingestion batches: {incidents.count()}")


def create_alert_incidents(
    spark: SparkSession,
    source_table: str,
    target_table: str
):

    # Read Silver alert records
    df = spark.table(source_table)

    # Detect active alerts
    incidents = detect_alerts(df)

    # Save active alerts
    (
        incidents.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )

    print(f"Alert detection table created: {target_table}")
    print(f"Total active alerts: {incidents.count()}")


def create_centralized_incidents(
    spark,
    target_table: str = "pipelineguard.gold.incidents"
):
    # Read existing detection outputs
    jobs = spark.table("pipelineguard.gold.failed_jobs")
    tasks = spark.table("pipelineguard.gold.failed_tasks")
    quality = spark.table("pipelineguard.gold.failed_data_quality")
    ingestions = spark.table("pipelineguard.gold.failed_ingestions")
    alerts = spark.table("pipelineguard.gold.detected_alerts")

    def build_incident(
        df,
        incident_type,
        source_id,
        job_id,
        run_id,
        status,
        severity,
        message,
        detected_at,
        source_table
    ):
        result = df.select(
            F.lit(incident_type).alias("incident_type"),
            source_id.cast("string").alias("source_id"),
            job_id.cast("string").alias("job_id"),
            run_id.cast("string").alias("run_id"),
            status.alias("incident_status"),
            severity.alias("severity"),
            message.alias("message"),
            F.lit(source_table).alias("source_table"),
            detected_at.cast("timestamp").alias("incident_detected_at")
        )

        result = result.withColumn(
            "incident_id",
            F.sha2(
                F.concat_ws(
                    "||",
                    F.col("incident_type"),
                    F.col("source_id")
                ),
                256
            )
        )

        return result

    # 1. Job failures
    job_incidents = build_incident(
        df=jobs.filter(F.upper(F.trim("status")) == "FAILED"),
        incident_type="JOB_FAILURE",
        source_id=F.coalesce(F.col("run_id"), F.col("job_id")),
        job_id=F.col("job_id"),
        run_id=F.col("run_id"),
        status=F.lit("OPEN"),
        severity=F.lit("UNKNOWN"),
        message=F.coalesce(
            F.col("error_message"),
            F.col("error_code"),
            F.concat(F.lit("Job failed: "), F.col("job_name"))
        ),
        detected_at=F.coalesce(
            F.col("end_time"),
            F.col("start_time"),
            F.current_timestamp()
        ),
        source_table="failed_jobs"
    )

    # 2. Task failures
    task_incidents = build_incident(
        df=tasks.filter(F.upper(F.trim("task_status")) == "FAILED"),
        incident_type="TASK_FAILURE",
        source_id=F.col("task_run_id"),
        job_id=F.col("job_id"),
        run_id=F.col("run_id"),
        status=F.lit("OPEN"),
        severity=F.lit("UNKNOWN"),
        message=F.coalesce(
            F.col("error_message"),
            F.col("error_code"),
            F.concat(F.lit("Task failed: "), F.col("task_key"))
        ),
        detected_at=F.coalesce(
            F.col("incident_detected_at"),
            F.col("end_time"),
            F.current_timestamp()
        ),
        source_table="failed_tasks"
    )

    # 3. Data quality failures
    quality_incidents = build_incident(
        df=quality.filter(
            F.upper(F.trim("check_status")).isin("FAIL", "FAILED")
        ),
        incident_type="DATA_QUALITY_FAILURE",
        source_id=F.concat_ws(
            ":",
            F.col("check_id"),
            F.col("run_id")
        ),
        job_id=F.col("job_id"),
        run_id=F.col("run_id"),
        status=F.lit("OPEN"),
        severity=F.lit("UNKNOWN"),
        message=F.concat_ws(
            " | ",
            F.lit("Data quality check failed"),
            F.col("rule_name"),
            F.col("table_name"),
            F.col("threshold_description")
        ),
        detected_at=F.coalesce(
            F.col("incident_detected_at"),
            F.to_timestamp("checked_at"),
            F.current_timestamp()
        ),
        source_table="failed_data_quality"
    )

    # 4. Ingestion failures
    ingestion_incidents = build_incident(
        df=ingestions.filter(
            F.upper(F.trim("batch_status")).isin("FAIL", "FAILED", "ERROR")
        ),
        incident_type="INGESTION_FAILURE",
        source_id=F.col("batch_id"),
        job_id=F.lit(None).cast("string"),
        run_id=F.col("watermark_run_id"),
        status=F.lit("OPEN"),
        severity=F.lit("UNKNOWN"),
        message=F.concat_ws(
            " | ",
            F.lit("Ingestion failed"),
            F.col("source_name"),
            F.col("source_mode"),
            F.concat(
                F.lit("Rejected records: "),
                F.col("records_rejected").cast("string")
            )
        ),
        detected_at=F.coalesce(
            F.col("incident_detected_at"),
            F.to_timestamp("completed_at"),
            F.to_timestamp("started_at"),
            F.current_timestamp()
        ),
        source_table="failed_ingestions"
    )

    # 5. Alert incidents
    alert_incidents = build_incident(
        df=alerts.filter(
            F.upper(F.trim("alert_status")).isin("OPEN", "ACKNOWLEDGED")
        ),
        incident_type="ALERT",
        source_id=F.col("alert_id"),
        job_id=F.col("job_id"),
        run_id=F.col("run_id"),
        status=F.upper(F.trim(F.col("alert_status"))),
        severity=F.upper(F.trim(F.col("severity"))),
        message=F.col("message"),
        detected_at=F.coalesce(
            F.col("incident_detected_at"),
            F.to_timestamp("triggered_at"),
            F.current_timestamp()
        ),
        source_table="detected_alerts"
    )

    # Combine all incident types
    combined = (
        job_incidents
        .unionByName(task_incidents)
        .unionByName(quality_incidents)
        .unionByName(ingestion_incidents)
        .unionByName(alert_incidents)
    )

    combined = (
        combined
        .withColumn("created_at", F.current_timestamp())
        .withColumn("updated_at", F.current_timestamp())
    )

    # Create table on first run; merge on subsequent runs
    if not spark.catalog.tableExists(target_table):
        (
            combined.write
            .format("delta")
            .mode("overwrite")
            .saveAsTable(target_table)
        )
    else:
        delta_table = DeltaTable.forName(spark, target_table)

        (
            delta_table.alias("target")
            .merge(
                combined.alias("source"),
                "target.incident_id = source.incident_id"
            )
            .whenMatchedUpdate(set={
                "incident_status": """
                    CASE
                        WHEN target.incident_status = 'OPEN'
                         AND source.incident_status = 'ACKNOWLEDGED'
                        THEN 'ACKNOWLEDGED'
                        ELSE target.incident_status
                    END
                """,
                "severity": "source.severity",
                "message": "source.message",
                "source_table": "source.source_table",
                "incident_detected_at": "source.incident_detected_at",
                "updated_at": "current_timestamp()"
            })
            .whenNotMatchedInsertAll()
            .execute()
        )

    print(f"Centralized incident table updated: {target_table}")
    print(f"Current detected incident count: {combined.count()}")


    