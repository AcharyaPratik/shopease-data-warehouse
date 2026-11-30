import logging

logger = logging.getLogger(__name__)


def load_dim_customer(conn, customer_data):
    insert_dim_customer_sql = """
        INSERT INTO warehouse.dim_customer
            (customer_id, customer_age, gender, city)
        VALUES (%(customer_id)s,
                %(customer_age)s,
                %(gender)s,
                %(city)s)
        ON CONFLICT (customer_id) DO NOTHING
    """
    try:
        with conn.cursor() as curr:
            curr.executemany(insert_dim_customer_sql, customer_data)
            logger.info(f"{curr.rowcount} inserted to dim_customer")
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(str(e))
        raise


def load_dim_product(conn, product_data):
    insert_dim_product_sql = """
        INSERT INTO warehouse.dim_product
            (product_name, category, catalog_price)
        VALUES (%(product_name)s,
                %(category)s,
                %(catalog_price)s)
        ON CONFLICT (product_name, category) DO NOTHING
    """
    try:
        with conn.cursor() as curr:
            curr.executemany(insert_dim_product_sql, product_data)
            logger.info(f"{curr.rowcount} inserted to dim_product")
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(str(e))
        raise


def load_dim_payment(conn, payment_data):
    insert_dim_payment_sql = """
        INSERT INTO warehouse.dim_payment
            (payment_method)
        VALUES (%(payment_method)s)
        ON CONFLICT (payment_method) DO NOTHING
    """
    try:
        with conn.cursor() as curr:
            curr.executemany(insert_dim_payment_sql, payment_data)
            logger.info(f"{curr.rowcount} inserted to dim_payment")
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(str(e))
        raise


def load_dim_date(conn, date_data):
    insert_dim_date_sql = """
        INSERT INTO warehouse.dim_date
            (date_key, full_date, year, month, day, quarter)
        VALUES (%(date_key)s,
                %(full_date)s,
                %(year)s,
                %(month)s,
                %(day)s,
                %(quarter)s)
        ON CONFLICT (date_key) DO NOTHING
    """
    try:
        with conn.cursor() as curr:
            curr.executemany(insert_dim_date_sql, date_data)
            logger.info(f"{curr.rowcount} inserted to dim_date")
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(str(e))
        raise


def load_fact_orders(conn, fact_data):
    insert_fact_orders_sql = """
        INSERT INTO warehouse.fact_orders
            (order_id, customer_key, product_key, date_key, payment_key,
             quantity, unit_price, discount, total_amount,
             order_status, rating, delivery_date)
        VALUES (%(order_id)s,
                %(customer_key)s,
                %(product_key)s,
                %(date_key)s,
                %(payment_key)s,
                %(quantity)s,
                %(unit_price)s,
                %(discount)s,
                %(total_amount)s,
                %(order_status)s,
                %(rating)s,
                %(delivery_date)s)
        ON CONFLICT (order_id) DO NOTHING
    """
    if not fact_data:
        logger.info("No fact rows to load — skipping")
        return
    try:
        with conn.cursor() as curr:
            curr.executemany(insert_fact_orders_sql, fact_data)
            logger.info(f"{curr.rowcount} inserted to fact_orders")
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(str(e))
        raise


def update_watermark(conn, watermark):
    try:
        with conn.cursor() as curr:
            curr.execute(
                "UPDATE etl_watermark SET last_processed = %s WHERE id = 1;",
                (watermark,),
            )
            logger.info(f"Watermark updated to {watermark}")
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(str(e))
        raise