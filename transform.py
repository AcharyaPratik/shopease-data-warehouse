import logging

logger = logging.getLogger(__name__)

def parse_discount(raw):
    """Handle 0.1, '10%', 0.05, '5%' — return a decimal 0.0-1.0."""
    if raw is None:
        return None
    s = str(raw).strip()
    if s == "":
        return None
    try:
        if s.endswith("%"):
            return round(float(s[:-1]) / 100.0, 4)
        val = float(s)
        # If the value is > 1, it was likely meant as a percent (10 -> 0.10)
        if val > 1:
            return round(val / 100.0, 4)
        return round(val, 4)
    except (ValueError, TypeError):
        return None

def transform_order(order_data, lookups):
    """
    Transform raw OLTP order rows into fact_orders rows.
    Mirrors transform_trip() from class — same structure, same logging.
    """
    fact_rows = []
    skipped = 0

    for row in order_data:
        order_id = row["order_id"]
        order_date = row["order_date"]  # already a datetime from SQL
        if order_date is None:
            logger.warning(f"order {order_id}: order_date is NULL — skipped")
            skipped += 1
            continue

        date_key = int(order_date.strftime("%Y%m%d"))
        if date_key not in lookups["date"]:
            logger.warning(f"order {order_id}: date_key {date_key} outside of dim_date range — skipped")
            skipped += 1
            continue

        customer_key = lookups["customer"].get(row["customer_id"])
        if customer_key is None:
            logger.warning(f"order {order_id}: customer_id {row['customer_id']} not in dim_customer — skipped")
            skipped += 1
            continue

        product_key = lookups["product"].get(row["product"])
        if product_key is None:
            logger.warning(f"order {order_id}: product {row['product']} not in dim_product — skipped")
            skipped += 1
            continue

        # Normalize the incoming payment_method
        payment_raw = row["payment_method"]
        if payment_raw is not None:
            payment_raw = str(payment_raw).strip().upper()

        payment_key = None
        if payment_raw is not None:
            payment_key = lookups["payment"].get(payment_raw)
            if payment_key is None:
                logger.warning(f"order {order_id}: payment_method {payment_raw!r} not in dim_payment — skipped")
                skipped += 1
                continue
        else:
            logger.warning(f"order {order_id}: payment_method is NULL — skipped")
            skipped += 1
            continue

        status = (row["order_status"] or "").strip().title()
        status_map = {"Canceled": "Cancelled", "Done": "Delivered", "Completed": "Delivered"}
        status = status_map.get(status, status)

        delivery_date = row["delivery_date"]
        if status != "Delivered":
            delivery_date = None
        elif delivery_date is None:
            delivery_date = order_date

        quantity     = row["quantity"] or 1
        unit_price   = float(row["unit_price"])     if row["unit_price"]   is not None else 0.0
        discount = parse_discount(row["discount"])
        total_amount = float(row["total_amount"])   if row["total_amount"] is not None else 0.0
        rating       = float(row["rating"])         if row["rating"]       is not None else None

        if unit_price < 0 or total_amount < 0:
            logger.warning(f"order {order_id}: negative price ({unit_price}/{total_amount}) — skipped")
            skipped += 1
            continue
        if rating is not None and (rating < 1.0 or rating > 5.0):
            logger.warning(f"order {order_id}: rating {rating} outside 1.0–5.0 — skipped")
            skipped += 1
            continue

        fact_rows.append({
            "order_id":       order_id,
            "customer_key":   customer_key,
            "product_key":    product_key,
            "date_key":       date_key,
            "payment_key":    payment_key,
            "quantity":       quantity,
            "unit_price":     unit_price,
            "discount":       discount,
            "total_amount":   total_amount,
            "order_status":   status,
            "rating":         rating,
            "delivery_date":  delivery_date,
        })

    logger.info(f"Transformed {len(fact_rows)} rows, skipped {skipped}")
    return fact_rows