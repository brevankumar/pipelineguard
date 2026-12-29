
import pytest

from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip


@pytest.fixture(scope="session")
def spark():
    """Create one Spark session for all Lakehouse tests."""

    builder = (
        SparkSession.builder
        .appName("PipelineGuard-Lakehouse-Tests")
        .master("local[2]")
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

    spark_session = (
        configure_spark_with_delta_pip(builder)
        .getOrCreate()
    )

    yield spark_session

    spark_session.stop()
