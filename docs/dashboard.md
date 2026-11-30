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

Eight cards organized into four themes: revenue, operations, pricing, and customer.

## Revenue

| Card | Visualization | SQL Equivalent |
|--------|--------|--------|
| **Total Delivered Revenue** | Number | `SELECT SUM(total_amount) FROM warehouse.fact_orders WHERE order_status = 'Delivered';` |
| **Revenue by City** | Bar | `SELECT c.city, SUM(f.total_amount) FROM warehouse.fact_orders f JOIN warehouse.dim_customer c USING (customer_key) WHERE f.order_status = 'Delivered' GROUP BY 1 ORDER BY 2 DESC;` |
| **Monthly Revenue Trend** | Line | `SELECT TO_CHAR(dd.full_date, 'YYYY-MM') AS month, SUM(f.total_amount) FROM warehouse.fact_orders f JOIN warehouse.dim_date dd USING (date_key) WHERE f.order_status = 'Delivered' GROUP BY 1 ORDER BY 1;` |

## Operations

| Card | Visualization | SQL Equivalent |
|--------|--------|--------|
| **Order Status Distribution** | Pie | `SELECT order_status, COUNT(*) FROM warehouse.fact_orders GROUP BY 1;` |
| **Returns by Category** | Bar | `SELECT p.category, COUNT(*) FROM warehouse.fact_orders f JOIN warehouse.dim_product p USING (product_key) WHERE f.quantity < 0 GROUP BY 1 ORDER BY 2 DESC;` |

## Pricing

| Card | Visualization | SQL Equivalent |
|--------|--------|--------|
| **Revenue by Discount Tier** | Bar | `SELECT discount, SUM(total_amount) FROM warehouse.fact_orders WHERE order_status = 'Delivered' GROUP BY 1 ORDER BY 1 NULLS LAST;` |

## Customer & Product

| Card | Visualization | SQL Equivalent |
|--------|--------|--------|
| **Top 10 Products by Revenue** | Row | `SELECT p.product_name, SUM(f.total_amount) FROM warehouse.fact_orders f JOIN warehouse.dim_product p USING (product_key) WHERE f.order_status = 'Delivered' GROUP BY 1 ORDER BY 2 DESC LIMIT 10;` |
| **Avg Rating by Category** | Bar | `SELECT p.category, AVG(f.rating) FROM warehouse.fact_orders f JOIN warehouse.dim_product p USING (product_key) WHERE f.rating IS NOT NULL GROUP BY 1 ORDER BY 2 DESC;` |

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

If any card fails to render, the schema likely contains a broken relationship, missing key, or constraint issue.