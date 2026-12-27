
from pyspark.sql import SparkSession

from pipelineguard.detection.incident_manager import (
    create_failure_incidents
)


def main():

    spark = SparkSession.builder.getOrCreate()

    source_schema = "pipelineguard.silver"
    target_schema = "pipelineguard.gold"

    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {target_schema}")

    # Job failure detection
    job_runs_table = f"{source_schema}.job_runs_clean"

    if spark.catalog.tableExists(job_runs_table):

        print("Detecting job failures...")

        create_failure_incidents(
            spark=spark,
            source_table=job_runs_table,
            target_table=f"{target_schema}.failed_jobs"
        )

    else:
        print("Job runs Silver table not found.")

    print("PipelineGuard incident detection completed!")


if __name__ == "__main__":
    main()
