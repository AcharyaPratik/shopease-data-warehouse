import logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")

from quality import run_quality_check, DataQualityError

# ---------- Good batch ----------
good = [
    {"order_id": "A1", "unit_price": 100.0, "total_amount": 100.0,
     "rating": 4.5, "order_status": "Delivered", "delivery_date": "2026-02-01"},
    {"order_id": "A2", "unit_price": 200.0, "total_amount": 200.0,
     "rating": None, "order_status": "Pending", "delivery_date": None},
]

# ---------- Bad batch ----------
bad = [
    {"order_id": "A3", "unit_price": -50.0, "total_amount": -50.0,
     "rating": 5.0, "order_status": "Delivered", "delivery_date": "2026-02-01"},
    {"order_id": "A4", "unit_price": 100.0, "total_amount": 100.0,
     "rating": 4.0, "order_status": "Delivered", "delivery_date": None},
]

print("\n========== GOOD BATCH ==========")
try:
    run_quality_check(good)
    print("RESULT: PASSED")
except DataQualityError as e:
    print(f"RESULT: FAILED → {e}")

print("\n========== BAD BATCH ==========")
try:
    run_quality_check(bad)
    print("RESULT: PASSED (unexpected!)")
except DataQualityError as e:
    print(f"RESULT: FAILED as expected → {e}")