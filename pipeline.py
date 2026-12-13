# pipeline.py
import logging
import time
import sys
import argparse
import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor

from config import DB_URL, LOG_FORMAT, LOG_FILE

from extract import (
    extract_customer,
    extract_product,
    extract_payment_method,
    extract_lookup_dim,
    extract_orders_incremental,
    get_watermark,
    build_dim_date_from_orders,
)
from transform import transform_order
from quality import run_quality_check, DataQualityError
from load import (
    load_dim_customer,
    load_dim_product,
    load_dim_payment,
    load_dim_date,
    load_fact_orders,
    update_watermark,
)

logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("pipeline")


def run_extract_and_load_dimensions():
    """Phase 1: Extract dimension candidates and upsert into warehouse."""
    conn = psycopg2.connect(DB_URL)
    try:
        customers = extract_customer(conn)
        products  = extract_product(conn)
        payments  = extract_payment_method(conn)
        load_dim_customer(conn, customers)
        load_dim_product(conn, products)
        load_dim_payment(conn, payments)
        logger.info(f"Dims loaded: {len(customers)} customers, "
                    f"{len(products)} products, {len(payments)} payments")
    finally:
        conn.close()


def run_transform():
    """Phase 2: Extract incremental orders, load dim_date, transform to fact rows.
    Returns fact_rows so the DAG can pass them via XCom to load_facts."""
    conn = psycopg2.connect(DB_URL)
    try:
        watermark = get_watermark(conn)
        raw_orders = extract_orders_incremental(conn, watermark)
        if not raw_orders:
            logger.info("No new orders.")
            return []
        new_dates = build_dim_date_from_orders(raw_orders)
        load_dim_date(conn, new_dates)
        lookups = extract_lookup_dim(conn)
        fact_rows = transform_order(raw_orders, lookups)
        new_wm = max(r["order_date"] for r in raw_orders)
        logger.info(f"Transformed {len(fact_rows)} rows. New watermark: {new_wm}")
        return {"fact_rows": fact_rows, "new_watermark": str(new_wm)}
    finally:
        conn.close()


def run_quality(fact_rows):
    """Phase 3: Quality gate."""
    if not fact_rows:
        logger.info("No fact rows — skipping quality gate.")
        return
    run_quality_check(fact_rows)


def run_load_facts(fact_rows, new_watermark):
    """Phase 4: Transactional load + watermark update."""
    if not fact_rows:
        logger.info("No fact rows — skipping load.")
        return
    conn = psycopg2.connect(DB_URL)
    try:
        load_fact_orders(conn, fact_rows)
        if new_watermark:
            update_watermark(conn, new_watermark)
    finally:
        conn.close()


def verify_counts():
    """Post-load sanity check: fail if warehouse is empty."""
    conn = psycopg2.connect(DB_URL)
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM warehouse.fact_orders;")
        total = cur.fetchone()[0]
        logger.info(f"fact_orders total: {total} rows")
        if total == 0:
            raise ValueError("Warehouse is empty after load — failing loudly.")
    finally:
        conn.close()


def reset_warehouse_for_full_reload():
    """Reset watermark and truncate fact_orders for a clean full reload."""
    conn = psycopg2.connect(DB_URL)
    try:
        with conn.cursor() as cur:
            logger.info("FULL MODE: Resetting etl_watermark to 1900-01-01...")
            cur.execute(
                "UPDATE etl_watermark SET last_processed = '1900-01-01' WHERE id = 1;"
            )
            logger.info("FULL MODE: Truncating warehouse.fact_orders...")
            cur.execute("TRUNCATE warehouse.fact_orders;")
        conn.commit()
        logger.info("FULL MODE: Warehouse reset complete.")
    except Exception as e:
        conn.rollback()
        logger.error(f"Failed to reset warehouse: {e}")
        raise
    finally:
        conn.close()


def run_pipeline(mode="incremental"):
    """
    Run the full ETL pipeline.
    - mode='incremental' (default): only new orders since last watermark
    - mode='full': truncate fact_orders, reset watermark, reload everything
    """
    logger.info("=" * 60)
    logger.info(f"ShopEase Pipeline starting — MODE: {mode.upper()}")
    logger.info("=" * 60)
    t0 = time.time()

    try:
        if mode == "full":
            reset_warehouse_for_full_reload()

        run_extract_and_load_dimensions()

        result = run_transform()

        if result:
            run_quality(result["fact_rows"])
            run_load_facts(result["fact_rows"], result["new_watermark"])
        else:
            logger.info("No new data to process.")

        verify_counts()

        logger.info("=" * 60)
        logger.info(f"Pipeline finished successfully in {time.time() - t0:.2f}s.")
        logger.info("=" * 60)
        return 0

    except DataQualityError as e:
        logger.error(f"PIPELINE HALTED BY QUALITY GATE: {e}")
        return 1
    except Exception as e:
        logger.critical(f"PIPELINE FAILED: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ShopEase ETL Pipeline")
    parser.add_argument(
        "--mode",
        choices=["incremental", "full"],
        default="incremental",
        help="Run mode: 'incremental' (default) or 'full' (truncate + reload all data)",
    )
    args = parser.parse_args()
    sys.exit(run_pipeline(mode=args.mode))