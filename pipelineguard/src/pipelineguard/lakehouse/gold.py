
from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def transform_gold(
    spark: SparkSession,
    source_table: str,
    target_table: str
) -> None:

    df = spark.table(source_table)
    dataset = source_table.split(".")[-1].replace("_clean", "")

    print(f"Creating Gold table for: {dataset}")

    # 1. Job runs
    if dataset == "job_runs":
        group_columns = [
            c for c in ["workspace_id", "job_id", "job_name"]
            if c in df.columns
        ]

        result = df.groupBy(*group_columns).agg(
            F.count("*").alias("total_runs"),
            F.sum(
                F.when(F.col("status") == "FAILED", 1).otherwise(0)
            ).alias("failed_runs"),
            F.sum(
                F.when(F.col("status") == "SUCCESS", 1).otherwise(0)
            ).alias("successful_runs"),
            F.avg("duration_seconds").alias("avg_duration_seconds")
            if "duration_seconds" in df.columns
            else F.lit(None).alias("avg_duration_seconds")
        )

    # 2. Task runs
    elif dataset == "task_runs":
        group_columns = [
            c for c in ["job_id", "task_key"]
            if c in df.columns
        ]

        if group_columns:
            result = df.groupBy(*group_columns).agg(
                F.count("*").alias("total_tasks"),
                F.sum(
                    F.when(F.col("status") == "FAILED", 1).otherwise(0)
                ).alias("failed_tasks")
                if "status" in df.columns
                else F.lit(0).alias("failed_tasks")
            )
        else:
            result = df.agg(F.count("*").alias("total_tasks"))

    # 3. Pipeline events
    elif dataset == "pipeline_events":
        group_column = next(
            (c for c in ["event_type", "event_name", "event_category"]
             if c in df.columns),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(F.count("*").alias("total_events"))
        )

    # 4. Billing usage
    elif dataset == "billing_usage":
        group_columns = [
            c for c in ["workspace_id", "job_id", "resource_name"]
            if c in df.columns
        ]

        numeric_columns = [
            c for c in ["cost", "usage", "usage_quantity", "dbu"]
            if c in df.columns
        ]

        if group_columns and numeric_columns:
            result = df.groupBy(*group_columns).agg(
                *[
                    F.sum(c).alias(f"total_{c}")
                    for c in numeric_columns
                ]
            )
        else:
            result = df.agg(F.count("*").alias("total_records"))

    # 5. Incident history
    elif dataset == "incident_history":
        group_column = next(
            (c for c in ["severity", "incident_severity", "status"]
             if c in df.columns),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(F.count("*").alias("total_incidents"))
        )

    # 6. Error logs
    elif dataset == "error_logs":
        group_column = next(
            (c for c in ["error_type", "error_category", "severity"]
             if c in df.columns),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(F.count("*").alias("total_errors"))
        )

    # 7. Data quality results
    elif dataset == "data_quality_results":
        group_column = next(
            (c for c in ["status", "result", "test_status"]
             if c in df.columns),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(F.count("*").alias("total_checks"))
        )

    # 8. Job dependencies
    elif dataset == "job_dependencies":
        result = df.agg(
            F.count("*").alias("total_dependencies")
        )

    # 9. Alerts
    elif dataset == "alerts":
        group_column = next(
            (c for c in ["severity", "status", "alert_status"]
             if c in df.columns),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(F.count("*").alias("total_alerts"))
        )

    # 10. Compute events
    elif dataset == "compute_events":
        group_column = next(
            (c for c in ["cluster_id", "cluster_name", "resource_name"]
             if c in df.columns),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(F.count("*").alias("total_compute_events"))
        )

    # 11. Ingestion audit
    elif dataset == "ingestion_audit":
        group_column = next(
            (c for c in ["status", "ingestion_status"]
             if c in df.columns),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(F.count("*").alias("total_ingestions"))
        )

    # 12. Runbook metadata
    elif dataset == "runbook_metadata":
        result = df.agg(
            F.count("*").alias("total_runbooks")
        )

    # 13. Job definitions
    elif dataset == "job_definitions":
        result = df.agg(
            F.count("*").alias("total_job_definitions")
        )

    # 14. Cluster inventory
    elif dataset == "cluster_inventory":
        result = df.agg(
            F.count("*").alias("total_clusters")
        )

    # 15. Data contracts
    elif dataset == "data_contracts":
        result = df.agg(
            F.count("*").alias("total_data_contracts")
        )

    # 16. Incident retrieval-safe dataset
    elif dataset == "incident_history_retrieval_safe":
        result = df.agg(
            F.count("*").alias("total_incidents")
        )

    # Fallback for any new dataset
    else:
        result = df.agg(
            F.count("*").alias("total_records")
        )

    (
        result.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target_table)
    )

    print(f"Gold table created: {target_table}")
