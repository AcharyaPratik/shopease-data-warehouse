# ShopEase Data Warehouse

Built an end-to-end data warehouse using Python, PostgreSQL, Airflow, Docker, and Metabase. The pipeline processes 10,000+ messy e-commerce records into an analytics-ready star schema with automated orchestration and dashboard reporting.

This project was built as part of the **Data Engineering Course (Weeks 1–6)** and applies concepts ranging from data types and constraints to Airflow orchestration on a single, real-world dirty dataset.

---

## Table of Contents

- [The Problem](#the-problem)
- [Dataset](#dataset)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Orchestration with Airflow](#orchestration-with-airflow)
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

> **Note:** The raw CSV is intentionally **not committed** to this repository. Kaggle datasets cannot be redistributed, and production pipelines read from a source system rather than from files inside the repo. The `.gitignore` excludes `data/raw/*.csv`, but the `data/raw/` folder is kept (via `.gitkeep`) so the pipeline knows where to read from.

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

## Orchestration with Airflow

The pipeline is scheduled and monitored using Apache Airflow. The DAG `shopease_warehouse_pipeline` runs the five stages in order:

```text
extract_and_load_dims → transform → quality_gate → load_facts → verify_counts
```

### Graph View

DAG structure with all tasks succeeding:

![Airflow Graph View](docs/screenshots/airflow_graph.png)

### Grid View

Task execution history and run status:

![Airflow Grid View](docs/screenshots/airflow_grid.png)

### Key Orchestration Features

| Feature | Implementation |
| :--- | :--- |
| **Schedule** | `@daily` (runs once per day) |
| **Retries** | `retries=2`, `retry_delay=5 minutes` |
| **Idempotency** | `ON CONFLICT DO NOTHING` prevents duplicate loads |
| **Quality Gate** | `quality_gate` fails the DAG if any validation check fails |
| **Post-load Check** | `verify_counts` ensures `fact_orders` contains data after loading |
| **Incremental Processing** | Uses `etl_watermark` to load only new records |
| **Monitoring** | Airflow UI provides task logs, run history, and retry tracking |

### Why Airflow?

Airflow turns a collection of Python scripts into a production-style workflow by providing:

- Scheduling
- Dependency management
- Automatic retries
- Monitoring and logging
- Failure alerts
- Re-runnable, idempotent pipelines

This allows the same ETL process to run reliably on a schedule without manual intervention.

---

## Project Structure

```text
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

By default, the pipeline runs in **incremental** mode (only loading new data):

```bash
python pipeline.py
```

To rebuild the warehouse from scratch (e.g., after fixing a transformation bug or for initial backfilling), run the full mode:

```bash
python pipeline.py --mode full
```

Expected logs:

```text
INFO [pipeline] ShopEase Pipeline starting — MODE: INCREMENTAL
INFO [extract] Extracted 0 rows from the table.
INFO [pipeline] No new orders.
INFO [pipeline] fact_orders total: 9379 rows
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

### 8. Dual-Mode Execution (Full vs. Incremental)

The pipeline supports two execution modes. 

The daily Airflow schedule runs in `incremental` mode (using the `etl_watermark`). 

However, a `--mode full` flag is available for local development and historical backfills. It truncates the fact table, resets the watermark to `1900-01-01`, and reloads the entire history safely.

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

![ShopEase Executive Dashboard1](docs/screenshots/dashboard1.png)

![ShopEase Executive Dashboard2](docs/screenshots/dashboard2.png)

A Metabase dashboard connected to the `warehouse` schema, with 10 cards organized into four themes:

### Executive KPIs
- Total Delivered Revenue: $24.4M
- Average Order Value (AOV): $3,344
- Repeat Customer Rate: 90.68%
- Order Status Distribution: Delivered vs Pending vs Cancelled

### Advanced Time-Series Insights
- 30-Day Running Average: Uses SQL Window Functions (AVG OVER (ROWS BETWEEN...)) to smooth daily volatility and show the true trend.
- Month-over-Month (MoM) Growth: Uses the LAG() function to calculate percentage growth compared to the previous month.

### Product, Pricing & Operations
- Top 10 Products (Pareto Analysis): Proved the 80/20 rule (Laptops drive 42% of revenue, top 11 products drive 78.7%).
- Revenue by Discount Tier: Analyzes the impact of promotions.
- Returns by Category: Tracks quality issues in Fashion, Electronics, etc.
- Revenue by City: Geographic performance.

A global **Category** filter lets a viewer drill into Electronics, Fashion, Home, etc. with one click.

The dashboard also serves as a **data-quality detector**: building it exposed four source bugs (city casing, category casing, discount format, status variants) that were then fixed in the pipeline.

See [`docs/dashboard.md`](docs/dashboard.md) for full implementation details.


## License

MIT