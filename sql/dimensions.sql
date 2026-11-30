-- ============================================================
-- Warehouse Star Schema — Dimensions (Weeks 1–2)
-- ============================================================

CREATE SCHEMA IF NOT EXISTS warehouse;

CREATE TABLE IF NOT EXISTS warehouse.dim_customer (
    customer_key  SERIAL PRIMARY KEY,
    customer_id   VARCHAR(50) NOT NULL,
    customer_age  INTEGER CHECK (customer_age BETWEEN 18 AND 100),
    gender        VARCHAR(10) NOT NULL
                    CHECK (gender IN ('Male', 'Female', 'Other')),
    city          VARCHAR(100) NOT NULL,
    CONSTRAINT uq_customer UNIQUE (customer_id)
);

CREATE TABLE IF NOT EXISTS warehouse.dim_product (
    product_key   SERIAL PRIMARY KEY,
    product_name  VARCHAR(255) NOT NULL,
    category      VARCHAR(50) NOT NULL,
    catalog_price NUMERIC(10,2) NOT NULL CHECK (catalog_price >= 0),
    CONSTRAINT uq_product UNIQUE (product_name, category)
);

CREATE TABLE IF NOT EXISTS warehouse.dim_date (
    date_key  INTEGER PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year      INTEGER NOT NULL,
    month     INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    day       INTEGER NOT NULL CHECK (day BETWEEN 1 AND 31),
    quarter   INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4)
);

CREATE TABLE IF NOT EXISTS warehouse.dim_payment (
    payment_key    SERIAL PRIMARY KEY,
    payment_method VARCHAR(50) NOT NULL UNIQUE
                     CHECK (payment_method IN
                       ('Bank Transfer','Cash','Mastercard','Visa','Wallet','Others'))
);