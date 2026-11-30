# pipeline.py
import logging
import time
import sys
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

# Configure logging ONLY here (Week 5 Slide 10)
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


def run_pipeline():
    """Kept for local use: `python pipeline.py` still works."""
    run_extract_and_load_dimensions()
    result = run_transform()
    if result:
        run_quality(result["fact_rows"])
        run_load_facts(result["fact_rows"], result["new_watermark"])


if __name__ == "__main__":
    sys.exit(run_pipeline())