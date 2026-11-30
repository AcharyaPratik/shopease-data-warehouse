# load_oltp.py
import pandas as pd
from sqlalchemy import create_engine

DB_URL = "postgresql://postgres:admin@localhost:5432/Shopease"
engine = create_engine(DB_URL)

df = pd.read_csv("data/raw/orders.csv")

df.columns = [
    'order_id', 'customer_id', 'order_date', 'customer_age',
    'gender', 'city', 'category', 'product', 'quantity',
    'unit_price', 'discount', 'payment_method', 'order_status',
    'delivery_date', 'rating', 'total_amount'
]

# Parse dirty dates
df['order_date']    = pd.to_datetime(df['order_date'],    errors='coerce', dayfirst=True)
df['delivery_date'] = pd.to_datetime(df['delivery_date'], errors='coerce', dayfirst=True)

# Coerce numerics
for col in ['quantity', 'unit_price', 'discount', 'rating', 'total_amount']:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# Warn about bad dates
bad_dates = df['order_date'].isna().sum()
if bad_dates > 0:
    print(f"WARNING: {bad_dates} rows have unparseable order_date (will be NULL)")

print(f"Loading {len(df)} rows into oltp_orders...")
df.to_sql('oltp_orders', engine, if_exists='replace', index=False)
print(f"Done. {len(df)} rows loaded.")