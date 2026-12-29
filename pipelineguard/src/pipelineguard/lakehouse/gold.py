
import os

from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def transform_gold(
    spark: SparkSession,
    source_path: str,
    target_path: str
) -> None:
    """
    Transform local Silver Delta data into Gold Delta data.
    """

    # Validate Silver source
    if not os.path.exists(source_path):
        raise FileNotFoundError(
            f"Silver Delta path not found: {source_path}"
        )

    # Identify dataset from source directory
    dataset = os.path.basename(
        os.path.normpath(source_path)
    )

    # Remove _clean suffix if present
    if dataset.endswith("_clean"):
        dataset = dataset[:-6]

    print(f"Creating local Gold dataset for: {dataset}")

    # Read Silver Delta data
    df = (
        spark.read
        .format("delta")
        .load(source_path)
    )

    columns = df.columns

    # 1. Job runs
    if dataset == "job_runs":

        group_columns = [
            c for c in ["workspace_id", "job_id", "job_name"]
            if c in columns
        ]

        aggregations = [
            F.count("*").alias("total_runs")
        ]

        if "status" in columns:
            aggregations.extend([
                F.sum(
                    F.when(F.col("status") == "FAILED", 1)
                    .otherwise(0)
                ).alias("failed_runs"),

                F.sum(
                    F.when(F.col("status") == "SUCCESS", 1)
                    .otherwise(0)
                ).alias("successful_runs")
            ])
        else:
            aggregations.extend([
                F.lit(0).alias("failed_runs"),
                F.lit(0).alias("successful_runs")
            ])

        if "duration_seconds" in columns:
            aggregations.append(
                F.avg("duration_seconds")
                .alias("avg_duration_seconds")
            )
        else:
            aggregations.append(
                F.lit(None).cast("double")
                .alias("avg_duration_seconds")
            )

        result = df.groupBy(*group_columns).agg(
            *aggregations
        )

    # 2. Task runs
    elif dataset == "task_runs":

        group_columns = [
            c for c in ["job_id", "task_key"]
            if c in columns
        ]

        aggregations = [
            F.count("*").alias("total_tasks")
        ]

        if "status" in columns:
            aggregations.append(
                F.sum(
                    F.when(F.col("status") == "FAILED", 1)
                    .otherwise(0)
                ).alias("failed_tasks")
            )
        else:
            aggregations.append(
                F.lit(0).alias("failed_tasks")
            )

        result = df.groupBy(*group_columns).agg(
            *aggregations
        )

    # 3. Pipeline events
    elif dataset == "pipeline_events":

        group_column = next(
            (
                c for c in [
                    "event_type",
                    "event_name",
                    "event_category"
                ]
                if c in columns
            ),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(
                F.count("*").alias("total_events")
            )
        )

    # 4. Billing usage
    elif dataset == "billing_usage":

        group_columns = [
            c for c in [
                "workspace_id",
                "job_id",
                "resource_name"
            ]
            if c in columns
        ]

        numeric_columns = [
            c for c in [
                "cost",
                "usage",
                "usage_quantity",
                "dbu"
            ]
            if c in columns
        ]

        if group_columns and numeric_columns:
            result = df.groupBy(*group_columns).agg(
                *[
                    F.sum(c).alias(f"total_{c}")
                    for c in numeric_columns
                ]
            )
        else:
            result = df.agg(
                F.count("*").alias("total_records")
            )

    # 5. Incident history
    elif dataset == "incident_history":

        group_column = next(
            (
                c for c in [
                    "severity",
                    "incident_severity",
                    "status"
                ]
                if c in columns
            ),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(
                F.count("*").alias("total_incidents")
            )
        )

    # 6. Error logs
    elif dataset == "error_logs":

        group_column = next(
            (
                c for c in [
                    "error_type",
                    "error_category",
                    "severity"
                ]
                if c in columns
            ),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(
                F.count("*").alias("total_errors")
            )
        )

    # 7. Data quality results
    elif dataset == "data_quality_results":

        group_column = next(
            (
                c for c in [
                    "status",
                    "result",
                    "test_status"
                ]
                if c in columns
            ),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(
                F.count("*").alias("total_checks")
            )
        )

    # 8. Job dependencies
    elif dataset == "job_dependencies":

        result = df.agg(
            F.count("*").alias("total_dependencies")
        )

    # 9. Alerts
    elif dataset == "alerts":

        group_column = next(
            (
                c for c in [
                    "severity",
                    "status",
                    "alert_status"
                ]
                if c in columns
            ),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(
                F.count("*").alias("total_alerts")
            )
        )

    # 10. Compute events
    elif dataset == "compute_events":

        group_column = next(
            (
                c for c in [
                    "cluster_id",
                    "cluster_name",
                    "resource_name"
                ]
                if c in columns
            ),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(
                F.count("*").alias("total_compute_events")
            )
        )

    # 11. Ingestion audit
    elif dataset == "ingestion_audit":

        group_column = next(
            (
                c for c in [
                    "status",
                    "ingestion_status"
                ]
                if c in columns
            ),
            None
        )

        result = (
            df.groupBy(group_column).count()
            if group_column
            else df.agg(
                F.count("*").alias("total_ingestions")
            )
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

    # Fallback for new datasets
    else:

        result = df.agg(
            F.count("*").alias("total_records")
        )

    # Create target directory's parent
    os.makedirs(
        os.path.dirname(os.path.abspath(target_path)),
        exist_ok=True
    )

    # Write local Gold Delta data
    (
        result.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(target_path)
    )

    print(f"Gold dataset created: {target_path}")
