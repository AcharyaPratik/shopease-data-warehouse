# ShopEase Data Warehouse

Built an end-to-end data warehouse using Python, PostgreSQL, Airflow, Docker, and Metabase. The pipeline processes 10,000+ messy e-commerce records into an analytics-ready star schema with automated orchestration and dashboard reporting.

This project was built as part of the **Data Engineering Course (Weeks 1–6)** and applies concepts ranging from data types and constraints to Airflow orchestration on a single, real-world dirty dataset.

---

## Table of Contents

- [The Problem](#the-problem)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [How to Run](#how-to-run)
- [Key Design Decisions](#key-design-decisions)
- [Results](#results)
- [Dashboard](#dashboard)
- [License](#license)

---

## The Problem

An e-commerce company exports its daily orders as a CSV. The export is dirty:

- Mixed date formats (`01/02/2026 23:39`, `24/02/2026`, `2026-03-15`)
- Inconsistent payment methods (`VISA`, ` Visa `, `visa`, `CASH`, `cash`)
- 523 rows with unparseable dates
- 6,000+ rows missing ratings
- Negative quantities representing returns
- Negative unit prices
- Ratings outside the 1–5 range
- Null `customer_id` or `product`
- Duplicate order IDs across runs

Excel silently ignores many of these problems. Databases do not. This project builds the pipeline that makes the data trustworthy.

---

## Dataset

The raw data comes from a Kaggle dataset used to simulate a messy e-commerce order export.

**Download:** [ShopEase Raw Orders Dataset](https://www.kaggle.com/datasets/mernahabib/shopease-raw-orders-dataset)

After downloading, place the CSV here:

```text
data/raw/orders.csv
```

---

## Tech Stack

- Python
- PostgreSQL
- SQLAlchemy
- Pandas
- Apache Airflow
- Docker
- Metabase
- Git/GitHub

---

## Architecture

```text
┌─────────────────────┐
│ Raw CSV             │ data/raw/orders.csv
│ (dirty source)      │ Never modified
└──────────┬──────────┘
           │ load_oltp.py (one-time)
           ▼
┌─────────────────────┐
│ public.oltp_orders  │ Raw VARCHAR layer 
│ (OLTP, dirty)       │
└──────────┬──────────┘
           │
           │ extract.py → dimension candidates
           │ transform.py → cleaned fact rows
           │ quality.py → quality checks
           │ load.py → UPSERT
           ▼
┌─────────────────────┐
│ warehouse schema    │ Star schema
│ dim_customer        │
│ dim_product         │
│ dim_date            │
│ dim_payment         │
│ fact_orders         │
└──────────┬──────────┘
           │
           ▼
┌───────────────────────┐
│ Airflow DAG           │
│ extract_and_load_dims │
│ transform             │
│ quality_gate          │
│ load_facts            │
│ verify_counts         │
└─────────┬─────────────┘
          │
          ▼
┌───────────────────────┐
│ ANALYTICS             │
│ SQL + Metabase        │ 
└───────────────────────┘
```

---

## Project Structure

```text
.
.
.
├── dags/
│   └── shopease_pipeline.py
├── data/
│   └── raw/
│       └── orders.csv
├── docs/
│   ├── architecture.md
│   ├── dashboard.md
│   ├── data_dictionary.md
│   └── screenshots/
│       ├── dashboard1.png
│       └── dashboard2.png
├── logs/
│   └── .gitkeep
├── sql/
│   ├── oltp_schema.sql
│   ├── dimensions.sql
│   ├── fact_orders.sql
│   ├── etl_watermark.sql
│   ├── aggregation.sql
│   ├── indexes.sql
│   └── views.sql
├── config.py
├── extract.py
├── transform.py
├── quality.py
├── load.py
├── pipeline.py
├── load_oltp.py
├── check.py
├── check_quality.py
├── docker-compose.yaml
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## How to Run

### 1. Prerequisites

- Python 3.10+
- PostgreSQL 15+
- Docker Desktop

### 2. Setup

```bash
python -m venv venv

# Linux/Mac
source venv/bin/activate

# Windows
venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Create Database

psql -U postgres -c "CREATE DATABASE Shopease;"

Run the SQL files in this order:

| Step | File | Purpose |
| :--- | :--- | :--- |
| 1 | [`sql/oltp_schema.sql`](sql/oltp_schema.sql) | Create the raw OLTP layer |
| 2 | [`sql/dimensions.sql`](sql/dimensions.sql) | Create dimension tables |
| 3 | [`sql/fact_orders.sql`](sql/fact_orders.sql) | Create fact table and foreign keys |
| 4 | [`sql/etl_watermark.sql`](sql/etl_watermark.sql) | Create watermark tracking table |

Then execute them:

```bash
psql -U postgres -d Shopease -f sql/oltp_schema.sql
psql -U postgres -d Shopease -f sql/dimensions.sql
psql -U postgres -d Shopease -f sql/fact_orders.sql
psql -U postgres -d Shopease -f sql/etl_watermark.sql
```
### Analytical SQL

| File | What it Shows |
| :--- | :--- |
| [`sql/aggregation.sql`](sql/aggregation.sql) | GROUP BY, HAVING, joins, aggregations  |
| [`sql/indexes.sql`](sql/indexes.sql) | CREATE INDEX and performance tuning examples |
| [`sql/views.sql`](sql/views.sql) | Analyst-facing views and reporting layer |


### 4. Add Dataset

Download the dataset from Kaggle (see the Dataset section above) and place it at:

```text
data/raw/orders.csv
```
---

### 5. Load Raw CSV

```bash
python load_oltp.py
```

Expected output:

```text
Loading 10020 rows into oltp_orders...
WARNING: 523 rows have unparseable order_date (will be NULL)
Done. 10020 rows loaded.
```

### 6. Run Pipeline

```bash
python pipeline.py
```

Expected logs:

```text
INFO [pipeline] STEP 1: Extracting dimension candidates...
INFO [extract] Extracted 9913 rows from the table.
INFO [load] 1988 inserted to dim_customer
INFO [transform] Transformed 9392 rows, skipped 105
INFO [quality] All 5 quality checks passed.
INFO [load] 9379 inserted to fact_orders
INFO [pipeline] Pipeline finished successfully.
```

### 7. Run Airflow

```bash
cp .env.example .env

docker compose up -d
```

Generate a Fernet key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Open:

```text
http://localhost:8080
```

Login:

```text
Username: airflow
Password: airflow
```

Trigger:

```text
shopease_warehouse_pipeline
```

DAG:

```text
extract_and_load_dims
        ↓
transform
        ↓
quality_gate
        ↓
load_facts
        ↓
verify_counts
```

---

## Key Design Decisions

### 1. ETL over ELT

Transformation happens in Python before loading into the warehouse. Business logic remains testable and independent of database implementations.

### 2. Quality Gate Before Load

Bad data is rejected before reaching fact tables.

| Layer | Responsibility |
|---------|---------------|
| transform.py | Row-level validation |
| quality.py | Batch validation |
| Database constraints | Final protection |

### 3. Idempotent Loads

All loads use:

```sql
ON CONFLICT DO NOTHING
```

This ensures safe reruns.

### 4. Incremental Processing

An `etl_watermark` table tracks the last successfully loaded timestamp.

### 5. Immutable Raw Data

The raw CSV is never modified.

### 6. Thin DAG Design

Airflow orchestration contains minimal logic and calls reusable pipeline functions.

### 7. NUMERIC Instead of FLOAT

Financial columns use:

```sql
NUMERIC(10,2)
```

to avoid floating-point precision issues.

---

## Results

| Table | Approx Rows | Description |
|---------|------------|-------------|
| dim_customer | 1,988 | Unique customers |
| dim_product | 163 | Unique products |
| dim_date | 180 | Distinct dates |
| dim_payment | 5 | Payment methods |
| fact_orders | 9,379 | Valid orders |

### Skipped Rows

- Missing payment method
- Missing customer/product
- Invalid ratings
- Negative prices
- Null order dates

Every skipped row is logged with the reason.

---

## Dashboard

![ShopEase Executive Dashboard](docs/screenshots/dashboard1.png)

![ShopEase Executive Dashboard](docs/screenshots/dashboard2.png)

A Metabase dashboard connected to the `warehouse` schema, with 8 cards organized into four themes:

### Revenue
- Total Delivered Revenue (KPI number)
- Revenue by City (bar)
- Monthly Revenue Trend (line)

### Operations
- Order Status Distribution (pie)
- Returns by Category (bar)

### Pricing
- Revenue by Discount Tier (bar)

### Customer & Product
- Top 10 Products by Revenue (row)
- Avg Rating by Category (bar)

A global **Category** filter lets a viewer drill into Electronics, Fashion, Home, etc. with one click.

The dashboard also serves as a **data-quality detector**: building it exposed four source bugs (city casing, category casing, discount format, status variants) that were then fixed in the pipeline.

See [`docs/dashboard.md`](docs/dashboard.md) for full implementation details.


## License

MIT