import logging

logger = logging.getLogger(__name__)


class DataQualityError(Exception):
    """Raised when a quality check fails. Halts the pipeline before load."""
    pass


def check_no_null_order_ids(rows):
    """Fail if any row is missing an order_id."""
    bad = [r for r in rows if r.get("order_id") is None]
    return {
        "check": "no_null_order_ids",
        "passed": len(bad) == 0,
        "detail": f"{len(bad)} rows with NULL order_id",
    }


def check_negative_prices(rows):
    """Fail if any row has a negative unit_price or total_amount."""
    bad = [
        r for r in rows
        if (r.get("unit_price") or 0) < 0
        or (r.get("total_amount") or 0) < 0
    ]
    return {
        "check": "no_negative_prices",
        "passed": len(bad) == 0,
        "detail": f"{len(bad)} rows with negative price",
    }


def check_ratings_in_range(rows):
    """Fail if any non-NULL rating is outside 1.0 - 5.0."""
    bad = [
        r for r in rows
        if r.get("rating") is not None
        and (r["rating"] < 1.0 or r["rating"] > 5.0)
    ]
    return {
        "check": "ratings_in_range",
        "passed": len(bad) == 0,
        "detail": f"{len(bad)} rows with rating outside 1.0-5.0",
    }


def check_delivery_date_consistency(rows):
    """Fail if any Delivered order is missing a delivery_date."""
    bad = [
        r for r in rows
        if r.get("order_status") == "Delivered"
        and r.get("delivery_date") is None
    ]
    return {
        "check": "delivery_date_consistency",
        "passed": len(bad) == 0,
        "detail": f"{len(bad)} delivered orders with NULL delivery_date",
    }


def check_row_count(rows):
    """Fail if the batch is empty."""
    count = len(rows)
    return {
        "check": "row_count",
        "passed": count > 0,
        "detail": f"{count} rows in batch",
    }


def run_quality_check(rows):
    """
    Run all checks. Log every result as a table, then raise
    DataQualityError on the first failure.
    """
    checks = [
        check_row_count(rows),
        check_no_null_order_ids(rows),
        check_negative_prices(rows),
        check_ratings_in_range(rows),
        check_delivery_date_consistency(rows),
    ]

    # ---- Log every check (the "To do log every failed data" comment) ----
    logger.info("-" * 55)
    logger.info(f"{'check':<30} | {'status':<8} | detail")
    logger.info("-" * 55)
    for c in checks:
        status = "passed" if c["passed"] else "FAILED"
        log_fn = logger.info if c["passed"] else logger.error
        log_fn(f"{c['check']:<30} | {status:<8} | {c['detail']}")
    logger.info("-" * 55)

    # ---- Raise on first failure (same as class code) ----
    failed = [c for c in checks if not c["passed"]]
    if failed:
        first = failed[0]
        raise DataQualityError(
            f"Quality check failed: {first['check']} - {first['detail']}"
        )

    return True