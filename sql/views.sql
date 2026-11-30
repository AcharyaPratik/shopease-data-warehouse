
-- Simple view: only Delivered orders
-- Analysts who need "real revenue" query this, not fact_orders.
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW warehouse.v_delivered_orders AS
SELECT
    f.order_id,
    f.quantity,
    f.unit_price,
    f.total_amount,
    f.rating,
    f.delivery_date,
    c.customer_id,
    c.city,
    c.gender,
    p.product_name,
    p.category,
    pm.payment_method,
    dd.full_date
FROM warehouse.fact_orders f
JOIN warehouse.dim_customer c ON f.customer_key = c.customer_key
JOIN warehouse.dim_product  p ON f.product_key  = p.product_key
JOIN warehouse.dim_payment pm ON f.payment_key  = pm.payment_key
JOIN warehouse.dim_date    dd ON f.date_key     = dd.date_key
WHERE f.order_status = 'Delivered';

-- Analysts can now do:
SELECT city, SUM(total_amount) AS revenue
FROM warehouse.v_delivered_orders
GROUP BY city
ORDER BY revenue DESC;

-- View: daily revenue summary
-- Pre-aggregates the most common analyst question.
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW warehouse.v_daily_revenue AS
SELECT
    dd.full_date,
    COUNT(*)             AS order_count,
    SUM(f.total_amount)  AS revenue
FROM warehouse.fact_orders f
JOIN warehouse.dim_date dd ON f.date_key = dd.date_key
WHERE f.order_status = 'Delivered'
GROUP BY dd.full_date
ORDER BY dd.full_date;

SELECT * FROM warehouse.v_daily_revenue LIMIT 10;

-- View: customer LTV (lifetime value)
-- One row per customer with their total spend and order count.
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW warehouse.v_customer_ltv AS
SELECT
    c.customer_id,
    c.city,
    c.gender,
    COUNT(*)              AS total_orders,
    SUM(f.total_amount)   AS lifetime_value,
    MAX(dd.full_date)     AS last_order_date
FROM warehouse.fact_orders f
JOIN warehouse.dim_customer c ON f.customer_key = c.customer_key
JOIN warehouse.dim_date     dd ON f.date_key    = dd.date_key
WHERE f.order_status = 'Delivered'
GROUP BY c.customer_id, c.city, c.gender
ORDER BY lifetime_value DESC;

-- Top 10 customers by LTV:
SELECT * FROM warehouse.v_customer_ltv LIMIT 10;

-- View: product performance
-- One row per product with revenue, units sold, and avg rating.
-- ------------------------------------------------------------
CREATE OR REPLACE VIEW warehouse.v_product_performance AS
SELECT
    p.product_name,
    p.category,
    SUM(f.quantity)         AS units_sold,
    SUM(f.total_amount)     AS revenue,
    ROUND(AVG(f.rating)::numeric, 2) AS avg_rating,
    COUNT(*)                AS order_count
FROM warehouse.fact_orders f
JOIN warehouse.dim_product p ON f.product_key = p.product_key
WHERE f.order_status = 'Delivered'
GROUP BY p.product_name, p.category
ORDER BY revenue DESC;

SELECT * FROM warehouse.v_product_performance LIMIT 10;

-- List all views in the warehouse schema
-- ------------------------------------------------------------
SELECT
    table_name,
    view_definition
FROM information_schema.views
WHERE table_schema = 'warehouse'
ORDER BY table_name;