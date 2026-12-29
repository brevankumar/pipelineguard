import math
from collections.abc import Sequence

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F


def detect_metric_anomalies(
    df: DataFrame,
    metric_column: str,
    group_columns: Sequence[str],
    ordering_columns: Sequence[str],
    incident_type: str,
    baseline_column: str,
    baseline_count_column: str,
    absolute_threshold: float | None = None,
    baseline_multiplier: float | None = 2.0,
    minimum_baseline_observations: int = 3,
) -> DataFrame:
    """Flag metric values above a fixed threshold or prior median baseline."""
    if not isinstance(metric_column, str) or not metric_column.strip():
        raise ValueError("metric_column must be a non-empty string.")
    if not isinstance(group_columns, Sequence) or isinstance(
        group_columns, (str, bytes)
    ) or not group_columns:
        raise ValueError("group_columns must be a non-empty sequence.")
    if not isinstance(ordering_columns, Sequence) or isinstance(
        ordering_columns, (str, bytes)
    ) or not ordering_columns:
        raise ValueError("ordering_columns must be a non-empty sequence.")
    if not isinstance(incident_type, str) or not incident_type.strip():
        raise ValueError("incident_type must be a non-empty string.")
    if (
        not isinstance(baseline_column, str)
        or not baseline_column.strip()
        or not isinstance(baseline_count_column, str)
        or not baseline_count_column.strip()
    ):
        raise ValueError("Baseline output column names must be non-empty.")

    input_columns = [metric_column, *group_columns, *ordering_columns]
    if not all(isinstance(column, str) and column.strip() for column in input_columns):
        raise ValueError("All input column names must be non-empty strings.")
    required_columns = set(input_columns)

    missing_columns = required_columns - set(df.columns)
    if missing_columns:
        raise ValueError(
            "Required columns are missing: "
            + ", ".join(sorted(missing_columns))
        )

    if absolute_threshold is not None and (
        isinstance(absolute_threshold, bool)
        or not isinstance(absolute_threshold, (int, float))
        or not math.isfinite(absolute_threshold)
        or absolute_threshold < 0
    ):
        raise ValueError("absolute_threshold must be a finite non-negative number.")

    if baseline_multiplier is not None and (
        isinstance(baseline_multiplier, bool)
        or not isinstance(baseline_multiplier, (int, float))
        or not math.isfinite(baseline_multiplier)
        or baseline_multiplier <= 1
    ):
        raise ValueError("baseline_multiplier must be a finite number greater than 1.")

    if absolute_threshold is None and baseline_multiplier is None:
        raise ValueError(
            "An absolute threshold or baseline multiplier is required."
        )
    if (
        isinstance(minimum_baseline_observations, bool)
        or not isinstance(minimum_baseline_observations, int)
        or minimum_baseline_observations < 1
    ):
        raise ValueError("minimum_baseline_observations must be a positive integer.")

    metric = F.col(metric_column)
    result = df.filter(metric.isNotNull())
    conditions = []

    if baseline_multiplier is not None:
        baseline_window = (
            Window.partitionBy(*group_columns)
            .orderBy(*ordering_columns)
            .rowsBetween(Window.unboundedPreceding, -1)
        )
        result = (
            result
            .withColumn(
                baseline_column,
                F.percentile_approx(metric, 0.5).over(baseline_window),
            )
            .withColumn(
                baseline_count_column,
                F.count(metric).over(baseline_window),
            )
        )
        conditions.append(
            (F.col(baseline_count_column) >= minimum_baseline_observations)
            & (metric > F.col(baseline_column) * baseline_multiplier)
        )

    if absolute_threshold is not None:
        conditions.append(metric > absolute_threshold)

    anomaly_condition = conditions[0]
    for condition in conditions[1:]:
        anomaly_condition = anomaly_condition | condition

    return (
        result
        .filter(anomaly_condition)
        .withColumn("incident_type", F.lit(incident_type))
        .withColumn("incident_detected_at", F.current_timestamp())
    )
