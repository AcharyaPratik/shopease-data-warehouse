
-- Baseline: query WITHOUT an index on order_status
-- ------------------------------------------------------------
EXPLAIN ANALYZE
SELECT *
FROM warehouse.fact_orders
WHERE order_status = 'Delivered';


-- Create the index
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_fact_orders_status
    ON warehouse.fact_orders(order_status);

-- Re-run the same query — now with the index
-- ------------------------------------------------------------
EXPLAIN ANALYZE
SELECT *
FROM warehouse.fact_orders
WHERE order_status = 'Delivered';


-- Index on date_key — speeds up time-based queries
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_fact_orders_date
    ON warehouse.fact_orders(date_key);

EXPLAIN ANALYZE
SELECT dd.year, dd.month, SUM(f.total_amount)
FROM warehouse.fact_orders f
JOIN warehouse.dim_date dd ON f.date_key = dd.date_key
WHERE dd.year = 2026
GROUP BY dd.year, dd.month;

-- Index on customer_key — speeds up joins
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_fact_orders_customer
    ON warehouse.fact_orders(customer_key);

EXPLAIN ANALYZE
SELECT c.city, SUM(f.total_amount)
FROM warehouse.fact_orders f
JOIN warehouse.dim_customer c ON f.customer_key = c.customer_key
GROUP BY c.city;

-- Composite index for common filter combos
-- (status + date is a common analyst query)
-- ------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_fact_orders_status_date
    ON warehouse.fact_orders(order_status, date_key);

EXPLAIN ANALYZE
SELECT *
FROM warehouse.fact_orders
WHERE order_status = 'Delivered'
  AND date_key BETWEEN 20260101 AND 20260630;

-- List all indexes on fact_orders
-- ------------------------------------------------------------
SELECT
    indexname,
    indexdef
FROM pg_indexes
WHERE schemaname = 'warehouse'
  AND tablename = 'fact_orders';