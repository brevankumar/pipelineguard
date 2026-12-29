
import argparse
import logging
from pathlib import Path

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession

from pipelineguard.lakehouse.bronze import ingest_bronze
from pipelineguard.lakehouse.silver import transform_silver
from pipelineguard.lakehouse.gold import transform_gold

from pipelineguard.retrieval.gold_ingestion import ingest_gold_tables
from pipelineguard.retrieval.silver_ingestion import ingest_silver_tables
from pipelineguard.retrieval.local_vector_store import count_chunks


# =========================================================
# LOGGING CONFIGURATION
# =========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("pipelineguard")


# =========================================================
# SPARK SESSION
# =========================================================

def create_spark_session() -> SparkSession:
    """Create a Spark session configured for Delta Lake."""

    builder = (
        SparkSession.builder
        .appName("PipelineGuard-Lakehouse")
        .master("local[*]")
        .config("spark.ui.enabled", "false")
        .config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension"
        )
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
    )

    return configure_spark_with_delta_pip(
        builder
    ).getOrCreate()


# =========================================================
# COMMAND-LINE ARGUMENTS
# =========================================================

def parse_arguments() -> argparse.Namespace:
    """Parse lakehouse pipeline execution arguments."""

    parser = argparse.ArgumentParser(
        description="Execute PipelineGuard Lakehouse pipeline"
    )

    # Source and lakehouse directories
    parser.add_argument(
        "--source",
        default="data/source",
        help="Source data directory"
    )

    parser.add_argument(
        "--bronze",
        default="data/lakehouse/bronze",
        help="Bronze Delta directory"
    )

    parser.add_argument(
        "--silver",
        default="data/lakehouse/silver",
        help="Silver Delta directory"
    )

    parser.add_argument(
        "--gold",
        default="data/lakehouse/gold",
        help="Gold Delta directory"
    )

    # Layer execution options
    parser.add_argument(
        "--skip-bronze",
        action="store_true",
        help="Reuse existing Bronze Delta tables"
    )

    # Vector ingestion options
    parser.add_argument(
        "--ingest-gold-vectors",
        action="store_true",
        help="Ingest Gold aggregates into the local SQLite vector store"
    )

    parser.add_argument(
        "--ingest-silver-vectors",
        action="store_true",
        help="Ingest Silver records into the local SQLite vector store"
    )

    # Shared vector database configuration
    parser.add_argument(
        "--vector-db",
        default="resources/pipelineguard_vectors.db",
        help="Existing SQLite vector database path"
    )

    parser.add_argument(
        "--embedding-model",
        default="nomic-embed-text",
        help="Ollama embedding model"
    )

    return parser.parse_args()


# =========================================================
# DELTA TABLE DISCOVERY
# =========================================================

def get_delta_tables(parent_dir: Path) -> list[Path]:
    """Discover individual Delta tables inside a directory."""

    if not parent_dir.exists():
        raise FileNotFoundError(
            f"Directory not found: {parent_dir}"
        )

    tables = sorted(
        path
        for path in parent_dir.iterdir()
        if path.is_dir()
        and (path / "_delta_log").is_dir()
    )

    if not tables:
        raise RuntimeError(
            f"No Delta tables found in: {parent_dir}"
        )

    return tables


# =========================================================
# BRONZE LAYER
# =========================================================

def execute_bronze(
    spark: SparkSession,
    source_dir: str,
    bronze_dir: str,
    skip_bronze: bool,
) -> None:
    """Ingest source data into Bronze or reuse existing Bronze data."""

    if skip_bronze:
        logger.info("Skipping Bronze layer; reusing existing tables")
        return

    logger.info("Starting Bronze ingestion")

    ingest_bronze(
        spark=spark,
        source_dir=source_dir,
        target_dir=bronze_dir,
    )

    logger.info("Bronze ingestion completed")


# =========================================================
# SILVER LAYER
# =========================================================

def execute_silver(
    spark: SparkSession,
    bronze_dir: str,
    silver_dir: str,
) -> None:
    """Transform all Bronze Delta tables into Silver."""

    logger.info("Starting Silver transformation")

    bronze_path = Path(bronze_dir)
    silver_path = Path(silver_dir)

    silver_path.mkdir(
        parents=True,
        exist_ok=True
    )

    bronze_tables = get_delta_tables(bronze_path)

    for bronze_table in bronze_tables:

        table_name = bronze_table.name
        silver_target = silver_path / table_name

        logger.info(
            "Processing Silver dataset: %s",
            table_name
        )

        transform_silver(
            spark=spark,
            source_path=str(bronze_table),
            target_path=str(silver_target),
        )

    logger.info("Silver transformation completed")


# =========================================================
# GOLD LAYER
# =========================================================

def execute_gold(
    spark: SparkSession,
    silver_dir: str,
    gold_dir: str,
) -> None:
    """Transform all Silver Delta tables into Gold."""

    logger.info("Starting Gold transformation")

    silver_path = Path(silver_dir)
    gold_path = Path(gold_dir)

    gold_path.mkdir(
        parents=True,
        exist_ok=True
    )

    silver_tables = get_delta_tables(silver_path)

    for silver_table in silver_tables:

        table_name = silver_table.name
        gold_target = gold_path / table_name

        logger.info(
            "Processing Gold dataset: %s",
            table_name
        )

        transform_gold(
            spark=spark,
            source_path=str(silver_table),
            target_path=str(gold_target),
        )

    logger.info("Gold transformation completed")


# =========================================================
# VECTOR INGESTION - SHARED LOGGING
# =========================================================

def log_vector_ingestion_results(
    layer: str,
    result: dict,
    chunks_before: int,
    chunks_after: int,
) -> None:
    """Log common vector ingestion statistics."""

    logger.info("%s vector ingestion completed", layer)

    logger.info(
        "Datasets processed: %s",
        result["datasets_processed"]
    )

    logger.info(
        "Documents created: %s",
        result["documents_created"]
    )

    logger.info(
        "Chunks created: %s",
        result["chunks_created"]
    )

    logger.info(
        "Chunks embedded: %s",
        result["chunks_embedded"]
    )

    logger.info(
        "Chunks upserted: %s",
        result["chunks_upserted"]
    )

    logger.info(
        "Vector chunks before ingestion: %s",
        chunks_before
    )

    logger.info(
        "Vector chunks after ingestion: %s",
        chunks_after
    )

    logger.info(
        "Net vector chunks added: %s",
        chunks_after - chunks_before
    )


# =========================================================
# GOLD VECTOR INGESTION
# =========================================================

def execute_gold_vector_ingestion(
    spark: SparkSession,
    gold_dir: str,
    vector_db_path: str,
    embedding_model: str,
) -> None:
    """Embed Gold aggregates into the existing SQLite vector store."""

    logger.info("Starting Gold vector ingestion")

    chunks_before = count_chunks(
        db_path=vector_db_path
    )

    result = ingest_gold_tables(
        spark=spark,
        gold_root=gold_dir,
        vector_db_path=vector_db_path,
        embedding_model=embedding_model,
    )

    chunks_after = count_chunks(
        db_path=vector_db_path
    )

    log_vector_ingestion_results(
        layer="Gold",
        result=result,
        chunks_before=chunks_before,
        chunks_after=chunks_after,
    )


# =========================================================
# SILVER VECTOR INGESTION
# =========================================================

def execute_silver_vector_ingestion(
    spark: SparkSession,
    silver_dir: str,
    vector_db_path: str,
    embedding_model: str,
) -> None:
    """Embed Silver records into the existing SQLite vector store."""

    logger.info("Starting Silver vector ingestion")

    chunks_before = count_chunks(
        db_path=vector_db_path
    )

    result = ingest_silver_tables(
        spark=spark,
        silver_root=silver_dir,
        vector_db_path=vector_db_path,
        embedding_model=embedding_model,
    )

    chunks_after = count_chunks(
        db_path=vector_db_path
    )

    log_vector_ingestion_results(
        layer="Silver",
        result=result,
        chunks_before=chunks_before,
        chunks_after=chunks_after,
    )


# =========================================================
# MAIN ORCHESTRATION
# =========================================================

def main() -> None:
    """Execute the PipelineGuard lakehouse and vector pipeline."""

    args = parse_arguments()

    spark = None

    try:

        logger.info("=" * 60)
        logger.info("Starting PipelineGuard Lakehouse")
        logger.info("=" * 60)

        spark = create_spark_session()

        # -------------------------------------------------
        # 1. BRONZE
        # -------------------------------------------------

        execute_bronze(
            spark=spark,
            source_dir=args.source,
            bronze_dir=args.bronze,
            skip_bronze=args.skip_bronze,
        )

        # -------------------------------------------------
        # 2. SILVER
        # -------------------------------------------------

        execute_silver(
            spark=spark,
            bronze_dir=args.bronze,
            silver_dir=args.silver,
        )

        # -------------------------------------------------
        # 3. GOLD
        # -------------------------------------------------

        execute_gold(
            spark=spark,
            silver_dir=args.silver,
            gold_dir=args.gold,
        )

        # -------------------------------------------------
        # 4. GOLD VECTOR INGESTION (OPTIONAL)
        # -------------------------------------------------

        if args.ingest_gold_vectors:

            execute_gold_vector_ingestion(
                spark=spark,
                gold_dir=args.gold,
                vector_db_path=args.vector_db,
                embedding_model=args.embedding_model,
            )

        # -------------------------------------------------
        # 5. SILVER VECTOR INGESTION (OPTIONAL)
        # -------------------------------------------------

        if args.ingest_silver_vectors:

            execute_silver_vector_ingestion(
                spark=spark,
                silver_dir=args.silver,
                vector_db_path=args.vector_db,
                embedding_model=args.embedding_model,
            )

        logger.info("=" * 60)
        logger.info(
            "PipelineGuard Lakehouse execution completed successfully"
        )
        logger.info("=" * 60)

    except Exception:

        logger.exception(
            "PipelineGuard Lakehouse execution failed"
        )

        raise

    finally:

        if spark is not None:
            spark.stop()

            logger.info("Spark session stopped")


# =========================================================
# ENTRY POINT
# =========================================================

if __name__ == "__main__":
    main()
