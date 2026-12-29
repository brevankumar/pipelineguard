
import os

import pytest
from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession


@pytest.fixture(scope="session")
def spark():
    """Create one Spark session for all Lakehouse tests."""

    if os.name == "nt":
        hadoop_home = os.environ.get("HADOOP_HOME")
        winutils = (
            os.path.join(hadoop_home, "bin", "winutils.exe")
            if hadoop_home
            else None
        )
        if not winutils or not os.path.isfile(winutils):
            pytest.skip(
                "PySpark on Windows requires "
                "HADOOP_HOME with bin/winutils.exe"
            )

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
