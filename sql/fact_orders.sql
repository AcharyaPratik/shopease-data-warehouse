-- ============================================================
-- Warehouse Star Schema — Fact Table (Weeks 1–2)
-- ============================================================

CREATE TABLE IF NOT EXISTS warehouse.fact_orders (
    order_id        VARCHAR(50) PRIMARY KEY,

    customer_key    INTEGER NOT NULL REFERENCES warehouse.dim_customer(customer_key),
    product_key     INTEGER NOT NULL REFERENCES warehouse.dim_product(product_key),
    date_key        INTEGER NOT NULL REFERENCES warehouse.dim_date(date_key),
    payment_key     INTEGER NOT NULL REFERENCES warehouse.dim_payment(payment_key),

    quantity        INTEGER NOT NULL,
    unit_price      NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0),
    discount        NUMERIC(5,2)  CHECK (discount BETWEEN 0 AND 100),
    total_amount    NUMERIC(10,2) NOT NULL CHECK (total_amount >= 0),

    order_status    VARCHAR(20) NOT NULL
                      CHECK (order_status IN
                        ('Delivered','Shipped','Pending','Cancelled','Returned')),
    rating          NUMERIC(2,1) CHECK (rating BETWEEN 1.0 AND 5.0),
    delivery_date   TIMESTAMP
);