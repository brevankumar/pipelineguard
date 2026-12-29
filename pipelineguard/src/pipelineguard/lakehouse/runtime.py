from pathlib import Path

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession


def create_spark_session(app_name: str) -> SparkSession:
    """Create a local Spark session configured for Delta Lake."""
    builder = (
        SparkSession.builder
        .appName(app_name)
        .master("local[*]")
        .config("spark.ui.enabled", "false")
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension",
        )
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog",
        )
    )

    return configure_spark_with_delta_pip(builder).getOrCreate()


def get_delta_tables(parent_dir: str | Path) -> list[Path]:
    """Return Delta table directories directly under a parent directory."""
    directory = Path(parent_dir)
    if not directory.is_dir():
        raise FileNotFoundError(f"Directory not found: {directory}")

    tables = sorted(
        path
        for path in directory.iterdir()
        if path.is_dir() and (path / "_delta_log").is_dir()
    )
    if not tables:
        raise RuntimeError(f"No Delta tables found in: {directory}")

    return tables
