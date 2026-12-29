import argparse
import json
from pathlib import Path

from pipelineguard.ingestion.jobs_api import fetch_job_runs


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch Databricks Jobs API runs into local JSON source files."
    )
    parser.add_argument("--job-id", type=int)
    parser.add_argument("--start-time-from-ms", type=int)
    parser.add_argument("--start-time-to-ms", type=int)
    parser.add_argument("--workspace-id")
    parser.add_argument("--environment")
    parser.add_argument("--max-runs", type=int, default=1000)
    parser.add_argument("--output-dir", type=Path, default=Path("data/live"))
    args = parser.parse_args()

    records = fetch_job_runs(
        job_id=args.job_id,
        start_time_from=args.start_time_from_ms,
        start_time_to=args.start_time_to_ms,
        workspace_id=args.workspace_id,
        environment=args.environment,
        max_runs=args.max_runs,
    )
    if not records["job_runs"]:
        raise SystemExit("Databricks returned no job runs; no files were written.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    task_runs_path = args.output_dir / "task_runs.json"
    if not records["task_runs"] and task_runs_path.exists():
        raise FileExistsError(
            f"{task_runs_path} already exists but this response has no task runs. "
            "Choose a fresh output directory to avoid ingesting stale task data."
        )
    for record_type, rows in records.items():
        if not rows:
            continue
        path = args.output_dir / f"{record_type}.json"
        with path.open("w", encoding="utf-8") as output_file:
            json.dump(rows, output_file, indent=2)
            output_file.write("\n")

    print(
        f"Wrote {len(records['job_runs'])} job runs and "
        f"{len(records['task_runs'])} task runs to {args.output_dir}."
    )


if __name__ == "__main__":
    main()
