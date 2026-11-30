
-- "How many orders? What is the total revenue?"
-- ------------------------------------------------------------
SELECT
    COUNT(*)                       AS total_orders,
    SUM(total_amount)              AS total_revenue,
    ROUND(AVG(total_amount), 2)    AS avg_order_value,
    MIN(total_amount)              AS min_order,
    MAX(total_amount)              AS max_order
FROM warehouse.fact_orders
WHERE order_status = 'Delivered';

-- "Revenue per city"
-- ------------------------------------------------------------
SELECT
    c.city,
    COUNT(*)                        AS total_orders,
    SUM(f.total_amount)             AS revenue
FROM warehouse.fact_orders f
JOIN warehouse.dim_customer c ON f.customer_key = c.customer_key
WHERE f.order_status = 'Delivered'
GROUP BY c.city
ORDER BY revenue DESC;


-- WHERE: only include Delivered rows
-- ------------------------------------------------------------
SELECT
    p.category,
    SUM(f.total_amount) AS category_revenue
FROM warehouse.fact_orders f
JOIN warehouse.dim_product p ON f.product_key = p.product_key
WHERE f.order_status = 'Delivered'
GROUP BY p.category
ORDER BY category_revenue DESC;

-- HAVING: only show categories above a revenue threshold
SELECT
    p.category,
    SUM(f.total_amount) AS category_revenue
FROM warehouse.fact_orders f
JOIN warehouse.dim_product p ON f.product_key = p.product_key
WHERE f.order_status = 'Delivered'
GROUP BY p.category
HAVING SUM(f.total_amount) > 100000
ORDER BY category_revenue DESC;

-- WHERE + HAVING together
-- ------------------------------------------------------------
SELECT
    p.category,
    COUNT(*)              AS order_count,
    SUM(f.total_amount)   AS category_revenue
FROM warehouse.fact_orders f
JOIN warehouse.dim_product p ON f.product_key = p.product_key
WHERE f.order_status = 'Delivered'      -- row-level filter
GROUP BY p.category
HAVING COUNT(*) >= 50                    -- group-level filter
ORDER BY category_revenue DESC;

-- Revenue by month (uses dim_date pre-computed attributes)
-- ------------------------------------------------------------
SELECT
    dd.year,
    dd.month,
    COUNT(*)             AS orders,
    SUM(f.total_amount)  AS revenue
FROM warehouse.fact_orders f
JOIN warehouse.dim_date dd ON f.date_key = dd.date_key
WHERE f.order_status = 'Delivered'
GROUP BY dd.year, dd.month
ORDER BY dd.year, dd.month;

-- Payment method breakdown
-- ------------------------------------------------------------
SELECT
    pm.payment_method,
    COUNT(*)             AS orders,
    SUM(f.total_amount)  AS revenue,
    ROUND(AVG(f.rating)::numeric, 2) AS avg_rating
FROM warehouse.fact_orders f
JOIN warehouse.dim_payment pm ON f.payment_key = pm.payment_key
WHERE f.order_status = 'Delivered'
GROUP BY pm.payment_method
ORDER BY revenue DESC;

-- Return rate per category (negative quantity = return)
-- ------------------------------------------------------------
SELECT
    p.category,
    COUNT(*) FILTER (WHERE f.quantity < 0)  AS return_count,
    COUNT(*)                                 AS total_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE f.quantity < 0) / COUNT(*),
        2
    ) AS return_rate_pct
FROM warehouse.fact_orders f
JOIN warehouse.dim_product p ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY return_rate_pct DESC;