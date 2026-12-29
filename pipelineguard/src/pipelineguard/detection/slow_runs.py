from pyspark.sql import DataFrame

from pipelineguard.detection.anomaly_rules import detect_metric_anomalies


def detect_slow_runs(
    df: DataFrame,
    threshold_seconds: float | None = None,
    baseline_multiplier: float | None = 2.0,
    minimum_baseline_runs: int = 3,
) -> DataFrame:
    """Detect job runs slower than a threshold or prior job baseline."""
    ordering_columns = ["start_time"]
    if "run_id" in df.columns:
        ordering_columns.append("run_id")

    return detect_metric_anomalies(
        df=df,
        metric_column="duration_seconds",
        group_columns=["job_id"],
        ordering_columns=ordering_columns,
        incident_type="SLOW_RUN",
        baseline_column="baseline_duration_seconds",
        baseline_count_column="baseline_run_count",
        absolute_threshold=threshold_seconds,
        baseline_multiplier=baseline_multiplier,
        minimum_baseline_observations=minimum_baseline_runs,
    )