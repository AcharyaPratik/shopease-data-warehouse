# check_2.py
import logging
logging.basicConfig(level=logging.WARNING, format="%(levelname)s [%(name)s] %(message)s")

from transform import transform_order

raw = [
    # GOOD row
    {"order_id": "A1", "customer_id": "C1", "product": "iPhone",
     "order_date": __import__("datetime").datetime(2026,2,1),
     "order_status": "Done", "unit_price": 450.0, "total_amount": 450.0,
     "quantity": 1, "delivery_date": None, "discount": None,
     "rating": 4.5, "payment_method": "Visa"},

    # BAD row: unknown customer (should be skipped with a warning)
    {"order_id": "A2", "customer_id": "GHOST", "product": "iPhone",
     "order_date": __import__("datetime").datetime(2026,2,1),
     "order_status": "Delivered", "unit_price": 100.0, "total_amount": 100.0,
     "quantity": 1, "delivery_date": __import__("datetime").datetime(2026,2,2),
     "discount": None, "rating": 5.0, "payment_method": "Visa"},

    # BAD row: negative price (should be skipped)
    {"order_id": "A3", "customer_id": "C1", "product": "iPhone",
     "order_date": __import__("datetime").datetime(2026,2,1),
     "order_status": "Delivered", "unit_price": -50.0, "total_amount": -50.0,
     "quantity": 1, "delivery_date": __import__("datetime").datetime(2026,2,2),
     "discount": None, "rating": 5.0, "payment_method": "Visa"},
]

lookups = {"customer": {"C1": 42}, "product": {"iPhone": 7},
           "payment_method": {"Visa": 3}, "date": {20260201: True}}

rows = transform_order(raw, lookups)
print(f"\nKept {len(rows)} rows. Fact rows:")
for r in rows:
    print(r)