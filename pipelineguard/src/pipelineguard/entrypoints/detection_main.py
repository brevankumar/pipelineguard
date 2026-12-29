import argparse
from pathlib import Path

from pipelineguard.detection.incident_manager import (
    create_cost_spike_incidents_from_path,
    create_failure_incidents_from_path,
    create_slow_run_incidents_from_path,
)
from pipelineguard.lakehouse.runtime import create_spark_session


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Detect failed jobs from a Silver Delta path."
    )
    parser.add_argument(
        "--source",
        default="data/lakehouse/silver/job_runs",
    )
    parser.add_argument(
        "--target",
        default="data/lakehouse/gold/failed_jobs",
    )
    parser.add_argument(
        "--billing-source",
        default="data/lakehouse/silver/billing_usage",
    )
    parser.add_argument(
        "--slow-target",
        default="data/lakehouse/gold/slow_runs",
    )
    parser.add_argument(
        "--cost-target",
        default="data/lakehouse/gold/cost_spikes",
    )
    parser.add_argument(
        "--slow-run-threshold-seconds",
        type=float,
    )
    parser.add_argument(
        "--slow-run-baseline-multiplier",
        type=float,
        default=2.0,
    )
    parser.add_argument(
        "--cost-spike-threshold",
        type=float,
    )
    parser.add_argument(
        "--cost-spike-baseline-multiplier",
        type=float,
        default=2.0,
    )
    parser.add_argument(
        "--minimum-baseline-observations",
        type=int,
        default=3,
    )
    args = parser.parse_args()

    source_path = Path(args.source)
    if not source_path.is_dir():
        raise FileNotFoundError(
            f"Silver Delta path not found: {source_path}"
        )
    billing_source_path = Path(args.billing_source)
    if not billing_source_path.is_dir():
        raise FileNotFoundError(
            f"Silver billing Delta path not found: {billing_source_path}"
        )

    for target_path in (args.target, args.slow_target, args.cost_target):
        Path(target_path).parent.mkdir(parents=True, exist_ok=True)

    spark = create_spark_session("PipelineGuard-Incident-Detection")
    try:
        create_failure_incidents_from_path(
            spark=spark,
            source_path=str(source_path),
            target_path=args.target,
        )
        create_slow_run_incidents_from_path(
            spark=spark,
            source_path=str(source_path),
            target_path=args.slow_target,
            threshold_seconds=args.slow_run_threshold_seconds,
            baseline_multiplier=args.slow_run_baseline_multiplier,
            minimum_baseline_runs=args.minimum_baseline_observations,
        )
        create_cost_spike_incidents_from_path(
            spark=spark,
            source_path=str(billing_source_path),
            target_path=args.cost_target,
            threshold_amount=args.cost_spike_threshold,
            baseline_multiplier=args.cost_spike_baseline_multiplier,
            minimum_baseline_observations=args.minimum_baseline_observations,
        )
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
