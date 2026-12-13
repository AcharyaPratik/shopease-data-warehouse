# Dashboard

## Stack

- **BI tool:** Metabase (self-hosted via Docker)
- **Metadata DB:** `metabase` database inside the Airflow Postgres container (persists across restarts)
- **Data source:** PostgreSQL `warehouse` schema (ShopEase DB on the host)
- **URL:** http://localhost:3000

## Setup

### 1. Create the Metabase metadata database

```bash
docker compose exec postgres psql -U airflow -c "CREATE DATABASE metabase;"
```

### 2. Configure the metabase service

In `docker-compose.yaml`, the `metabase` service uses:

```yaml
environment:
  MB_DB_TYPE: postgres
  MB_DB_DBNAME: metabase
  MB_DB_PORT: 5432
  MB_DB_USER: airflow
  MB_DB_PASS: airflow
  MB_DB_HOST: postgres
```

### 3. Start Metabase

```bash
docker compose up -d metabase
```

Open:

```text
http://localhost:3000
```

Create an admin account. Because the metadata is stored in Postgres, your account persists across restarts.

### 4. Connect to the ShopEase warehouse

**Admin Settings → Databases → Add a database**

| Field | Value |
|---------|---------|
| Database type | PostgreSQL |
| Display name | ShopEase Warehouse |
| Host | `host.docker.internal` |
| Port | `5432` |
| Database name | `Shopease` |
| Username | `postgres` |
| Password | `admin` |
| Schemas | `warehouse` only |

---

# Dashboard: ShopEase Executive Overview

Ten cards organized into four themes: Executive KPIs, Advanced Time-Series (Window Functions), Product & Pricing, and Operations.

## Executive KPIs

| Card | Visualization | Description |
|--------|--------|--------|
| **Total Delivered Revenue** | Number | Overall revenue ($24.4M) |
| **Average Order Value (AOV)** | Number | Average spend per order ($3,344) |
| **Repeat Customer Rate (%)** | Number | Loyalty metric (90.68% repeat rate) |
| **Order Status Distribution** | Pie | Ratio of Delivered vs. Pending vs. Cancelled |

**SQL Equivalent for Repeat Rate:**
```sql
WITH customer_orders AS (
    SELECT customer_key, COUNT(order_id) AS order_count
    FROM warehouse.fact_orders
    WHERE order_status = 'Delivered'
    GROUP BY customer_key
)
SELECT COUNT(CASE WHEN order_count > 1 THEN 1 END)::numeric / COUNT(*)::numeric * 100
FROM customer_orders;
```


## Advanced Time-Series Insights

| Card | Visualization | SQL Equivalent |
|--------|--------|--------|
| **30-Day Running Average** | Line | Smooths out daily volatility to show the true growth trend |
| **Month-over-Month (MoM) Growth** | Bar | Percentage revenue growth compared to the previous month |

**SQL Equivalent for 30-Day Moving Average:**
```sql
WITH daily_revenue AS (
    SELECT dd.full_date, SUM(f.total_amount) AS daily_revenue
    FROM warehouse.fact_orders f
    JOIN warehouse.dim_date dd ON f.date_key = dd.date_key
    WHERE f.order_status = 'Delivered'
    GROUP BY dd.full_date
)
SELECT 
    full_date,
    daily_revenue,
    AVG(daily_revenue) OVER (ORDER BY full_date ROWS BETWEEN 29 PRECEDING AND CURRENT ROW) AS thirty_day_moving_avg
FROM daily_revenue;
```

**SQL Equivalent for MoM Growth:**
```sql
WITH monthly_revenue AS (
    SELECT DATE_TRUNC('month', dd.full_date) AS month, SUM(f.total_amount) AS revenue
    FROM warehouse.fact_orders f
    JOIN warehouse.dim_date dd ON f.date_key = dd.date_key
    WHERE f.order_status = 'Delivered'
    GROUP BY 1
)
SELECT month, revenue,
    ((revenue - LAG(revenue) OVER (ORDER BY month)) / LAG(revenue) OVER (ORDER BY month)) * 100 AS mom_growth_pct
FROM monthly_revenue;
```

## Product & Pricing Strategy

| Card | Visualization | SQL Equivalent |
|--------|--------|--------|
| **Top 10 Products (Pareto)** | Bar | Proves the 80/20 rule (Laptops = 42% of revenue) |
| **Revenue by Discount Tier** | Bar | Impact of promotions on revenue |

## Operations

| Card | Visualization | SQL Equivalent |
|--------|--------|--------|
| **Returns by Category** | Bar | Highlights which products have quality issues (quantity < 0) |
| **Revenue by City** | Bar | Geographical performance (Cairo, Alexandria, etc.) |

---

# Data Quality Notes

The dashboard is also a **bug-hunting tool**. Several pipeline improvements came directly from dashboard observations.

## 1. City Casing — `Alexandria` vs `alexandria`

**Symptom:** Revenue by City displayed duplicate bars.

**Fix:**

```sql
COALESCE(INITCAP(TRIM(NULLIF(city, ''))), 'Unknown')
```

**Result:** One bar per real city.

---

## 2. Category Casing — `HOME` vs `Home`

**Symptom:** Category charts split identical categories into separate bars.

**Fix:**

```sql
INITCAP(TRIM(category))
```

**Result:** One bar per category.

---

## 3. Discount Format — `0.1` vs `'10%'`

**Symptom:** Some discounts became NULL during loading.

**Fix:** `transform.py` uses `parse_discount()` to support both formats.

**Result:** Exactly five discount tiers.

| Tier | Orders | Revenue |
|--------|--------|--------|
| 0% | 3,111 | 11,633,712.00 |
| 5% | 1,749 | 5,382,443.00 |
| 10% | 2,265 | 7,477,175.50 |
| 15% | 1,378 | 4,135,174.00 |
| 20% | 448 | 1,151,146.00 |
| No Discount (NULL) | 428 | 1,304,736.00 |

---

## 4. Status Variants — `Done`, `Canceled`

**Symptom:** Order Status Distribution displayed more than five slices.

**Fix:**

- Normalize status values during extraction.
- Reject invalid statuses in `quality.py`.

**Result:** Exactly five valid statuses:

- Delivered
- Shipped
- Pending
- Cancelled
- Returned

---

## Global Filter

The dashboard includes a **Category** filter connected to:

```text
warehouse.dim_product.category
```

A reviewer can filter Electronics, Fashion, Home, and other categories with a single click.

---

# Why a Dashboard Is the Final Piece

```text
Source → Pipeline → Warehouse → Analytics
```

The pipeline is not complete until someone uses the data.

The dashboard proves:

- The star schema is queryable by a real BI tool.
- Every foreign key works.
- Data quality fixes are visible and measurable.
- Advanced SQL (Window Functions) generates actionable business insights.
