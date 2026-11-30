# extract.py
from psycopg2.extras import RealDictCursor
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def extract(conn, sql, params=None):
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as curr:
            curr.execute(sql, params)
            rows = curr.fetchall()
            logger.info(f"Extracted {len(rows)} rows from the table.")
        return rows
    except Exception as e:
        logger.error(str(e))
        raise


def extract_customer(conn):
    sql = """
        SELECT DISTINCT
            customer_id,
            customer_age,
            CASE
                WHEN UPPER(TRIM(gender)) IN ('M', 'MALE') THEN 'Male'
                WHEN UPPER(TRIM(gender)) IN ('F', 'FEMALE') THEN 'Female'
                ELSE 'Other'
            END AS gender,
            COALESCE(
                INITCAP(TRIM(NULLIF(city, ''))), 'Unknown'
            ) AS city
        FROM oltp_orders
        WHERE customer_id IS NOT NULL
          -- Filter out ages that would violate dim_customer constraints
          AND (customer_age IS NULL OR customer_age BETWEEN 18 AND 100)
    """
    return extract(conn, sql)

def extract_product(conn):
    sql = """
        SELECT DISTINCT
            product AS product_name,
            INITCAP(TRIM(category)) AS category,
            unit_price::NUMERIC(10,2) AS catalog_price
        FROM oltp_orders
        WHERE product IS NOT NULL
          AND category IS NOT NULL
          AND unit_price IS NOT NULL
          AND unit_price >= 0
    """
    return extract(conn, sql)

def extract_payment_method(conn):
    sql = """
        SELECT DISTINCT
            UPPER(TRIM(payment_method)) AS payment_method
        FROM oltp_orders
        WHERE payment_method IS NOT NULL
          AND UPPER(TRIM(payment_method)) IN
              ('BANK TRANSFER','CASH','MASTERCARD','VISA','WALLET','OTHERS')
    """
    return extract(conn, sql)


def extract_orders_incremental(conn, watermark):
    sql = """
        SELECT
            order_id,
            customer_id,
            product,
            category,
            payment_method,
            quantity,
            unit_price,
            discount,
            total_amount,
            order_status,
            rating,
            delivery_date,
            order_date
        FROM oltp_orders
        WHERE order_date > %(watermark)s
        ORDER BY order_date;
    """
    return extract(conn, sql, watermark)

def extract_orders_full(conn):
    """Extract all orders (for initial full load)."""
    sql = """
        SELECT
            order_id,
            customer_id,
            product,
            category,
            payment_method,
            quantity,
            unit_price,
            discount,
            total_amount,
            order_status,
            rating,
            delivery_date,
            order_date
        FROM oltp_orders
        ORDER BY order_date;
    """
    return extract(conn, sql)


def build_dim_date_from_orders(raw_rows):
    """Build unique dim_date dict rows from raw order rows."""
    seen = set()
    rows = []
    for r in raw_rows:
        od = r.get("order_date")
        if od is None:
            continue
        dk = int(od.strftime("%Y%m%d"))
        if dk in seen:
            continue
        seen.add(dk)
        rows.append({
            "date_key": dk,
            "full_date": od.date(),
            "year": od.year,
            "month": od.month,
            "day": od.day,
            "quarter": (od.month - 1) // 3 + 1,
        })
    return rows


def extract_lookup_dim(conn):
    logger.info("Loading lookup tables into memory...")
    lookup = {}
    with conn.cursor() as curr:
        # Customer Map
        curr.execute("SELECT customer_id, customer_key FROM warehouse.dim_customer;")
        lookup["customer"] = {r[0]: r[1] for r in curr.fetchall()}

        # Product Map (using product_name)
        curr.execute("SELECT product_name, product_key FROM warehouse.dim_product;")
        lookup["product"] = {r[0]: r[1] for r in curr.fetchall()}

        # Payment Map
        curr.execute("SELECT payment_method, payment_key FROM warehouse.dim_payment;")
        lookup["payment"] = {r[0]: r[1] for r in curr.fetchall()}

        # Date Map (just checking existence)
        curr.execute("SELECT date_key FROM warehouse.dim_date;")
        lookup["date"] = {r[0]: True for r in curr.fetchall()}
        
    return lookup

def get_watermark(conn):
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            SELECT COALESCE(
                MAX(dd.full_date)::TIMESTAMP,
                '1900-01-01'::TIMESTAMP
            ) AS watermark
            FROM warehouse.fact_orders f
            JOIN warehouse.dim_date dd ON f.date_key = dd.date_key;
        """)
        watermark = cur.fetchone()
    logger.info(f"Watermark: {watermark['watermark']}")
    return watermark