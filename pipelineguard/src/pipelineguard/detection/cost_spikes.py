from pyspark.sql import DataFrame

from pipelineguard.detection.anomaly_rules import detect_metric_anomalies


def detect_cost_spikes(
    df: DataFrame,
    threshold_amount: float | None = None,
    baseline_multiplier: float | None = 2.0,
    minimum_baseline_observations: int = 3,
) -> DataFrame:
    """Detect usage costs above a threshold or prior job-cost baseline."""
    group_columns = ["job_id"]
    if "workspace_id" in df.columns:
        group_columns.insert(0, "workspace_id")
    if "currency" in df.columns:
        group_columns.append("currency")

    ordering_columns = ["usage_date"]
    if "usage_id" in df.columns:
        ordering_columns.append("usage_id")

    return detect_metric_anomalies(
        df=df,
        metric_column="estimated_cost",
        group_columns=group_columns,
        ordering_columns=ordering_columns,
        incident_type="COST_SPIKE",
        baseline_column="baseline_estimated_cost",
        baseline_count_column="baseline_cost_observation_count",
        absolute_threshold=threshold_amount,
        baseline_multiplier=baseline_multiplier,
        minimum_baseline_observations=minimum_baseline_observations,
    )
