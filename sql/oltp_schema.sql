
DROP TABLE IF EXISTS oltp_orders;

CREATE TABLE oltp_orders (
    order_id        VARCHAR(50) PRIMARY KEY,
    customer_id     VARCHAR(50),
    order_date      TIMESTAMP,
    customer_age    INTEGER,
    gender          VARCHAR(20),
    city            VARCHAR(100),
    category        VARCHAR(50),
    product         VARCHAR(255),
    quantity        INTEGER,
    unit_price      NUMERIC(10,2),
    discount        NUMERIC(10,2),
    payment_method  VARCHAR(50),
    order_status    VARCHAR(50),
    delivery_date   TIMESTAMP,
    rating          NUMERIC(3,1),
    total_amount    NUMERIC(10,2)
);