import argparse
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

from pipelineguard.ingestion.billing import fetch_billing_usage


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch Databricks Jobs billing usage from system tables."
    )
    parser.add_argument("--warehouse-id", default=os.environ.get("DATABRICKS_WAREHOUSE_ID"))
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--max-rows", type=int, default=10_000)
    parser.add_argument("--output-dir", type=Path, default=Path("data/live-billing"))
    args = parser.parse_args()

    if not args.warehouse_id:
        parser.error("--warehouse-id or DATABRICKS_WAREHOUSE_ID is required.")
    if args.days <= 0:
        parser.error("--days must be a positive integer.")

    end_date = datetime.now(UTC).date() + timedelta(days=1)
    start_date = end_date - timedelta(days=args.days)
    records = fetch_billing_usage(
        warehouse_id=args.warehouse_id,
        start_date=start_date,
        end_date=end_date,
        max_rows=args.max_rows,
    )

    output_path = args.output_dir / "billing_usage.json"
    if not records:
        if output_path.exists():
            raise FileExistsError(
                f"{output_path} already exists but no billing rows were returned. "
                "Choose a fresh output directory to avoid ingesting stale data."
            )
        raise SystemExit("Databricks returned no billing usage; no files were written.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as output_file:
        json.dump(records, output_file, indent=2)
        output_file.write("\n")

    print(f"Wrote {len(records)} billing usage records to {output_path}.")


if __name__ == "__main__":
    main()
