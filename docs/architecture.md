# Architecture

## Overview

ShopEase is a two-layer data warehouse built on a single PostgreSQL instance:

- **OLTP layer (`public` schema)** — raw, operational data. Dirty, unnormalized.
- **OLAP layer (`warehouse` schema)** — clean star schema. Modeled for analysis.

Data moves from OLTP to OLAP through a modular ETL pipeline orchestrated by Airflow.

---

## Layer Diagram

```text
┌──────────────────────────────────────────────────────────────┐
│ SOURCE SYSTEM                                                │
│ data/raw/shopease_raw_orders.csv                             │
│ (10,020 rows, mixed dates, inconsistent casing)              │
└────────────────────────────┬─────────────────────────────────┘
                             │ load_oltp.py (one-time)
                             ▼
┌──────────────────────────────────────────────────────────────┐
│ OLTP LAYER — public schema                                   │
│                                                              │
│ oltp_orders       Raw orders, all columns nullable           │
│ etl_watermark     Last successfully loaded order_date        │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             │ Airflow DAG @daily
                             │
                             │ ┌────────────────────────────┐
                             │ │ extract.py (read OLTP)    │
                             │ │ transform.py (pure Python)│
                             │ │ quality.py (5 checks)     │
                             │ │ load.py (UPSERT)          │
                             │ └────────────────────────────┘
                             ▼
┌──────────────────────────────────────────────────────────────┐
│ OLAP LAYER — warehouse schema                                │
│                                                              │
│ dim_customer (surrogate PK)    dim_date (pre-computed)       │
│ dim_product  (surrogate PK)    dim_payment (enumerated)      │
│                                                              │
│ fact_orders (order_id PK, FKs to all dims, measures)         │
└────────────────────────────┬─────────────────────────────────┘
                             │
                             ▼
┌──────────────────────────────────────────────────────────────┐
│ ANALYTICS                                                    │
│                                                              │
│ sql/week2_aggregation.sql      sql/week3_views.sql           │
│ sql/week3_indexes.sql          Metabase dashboard (8 cards)  │
└──────────────────────────────────────────────────────────────┘
```

---

## Analytics Layer

The warehouse is queried by two consumers:

1. **Saved SQL** – `sql/aggregation.sql` and `sql/views.sql` document the analytical queries the warehouse is designed to answer.
2. **Metabase dashboard** – 8 cards in `docs/dashboard.md` provide an executive view of revenue, operations, pricing, and customer behavior.

Both consumers read from the `warehouse` schema only. The `public` schema (OLTP + watermark) is never queried by analysts.

---

## Pipeline Flow (Inside the DAG)

The Airflow DAG `shopease_warehouse_pipeline` runs five tasks nightly:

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

| Task | Reads | Writes | Fails If |
|--------|--------|--------|--------|
| `extract_and_load_dims` | `oltp_orders` | `warehouse.dim_*` | DB connection lost |
| `transform` | `oltp_orders`, `warehouse.dim_*` | Nothing (returns fact rows) | Invalid data (row skipped, logged) |
| `quality_gate` | In-memory fact rows | Nothing | Any quality check fails |
| `load_facts` | In-memory fact rows | `warehouse.fact_orders`, `etl_watermark` | DB constraint violation |
| `verify_counts` | `warehouse.fact_orders` | Nothing | Warehouse is empty |

Each task has:

```python
retries=2
retry_delay=timedelta(minutes=5)
```

If any task fails after retries, the DAG run is marked failed and downstream tasks do not run.

---

## Why Two Layers? 

The course teaches that **OLTP and OLAP are different systems with different purposes**.

| | OLTP (`public`) | OLAP (`warehouse`) |
|---|---|---|
| Purpose | Fast individual writes | Fast analytical reads |
| Schema | Normalized | Star schema |
| Data | Raw, dirty | Clean, constrained |
| Consumer | ShopEase application | Analysts and dashboards |
| Load Pattern | Real-time | Nightly batch |

Separating them in the same PostgreSQL instance via schemas is the smallest realistic version of OLTP/OLAP separation. In production they would usually live on separate servers.

---

## Why ETL (Not ELT)?

Data is transformed **in Python** before entering `warehouse.fact_orders`.

Transformation logic lives in `transform.py` and contains **no database calls**, making it:

- **Unit-testable**
- **Debuggable**
- **Portable**

Benefits:

- `check.py` can test transformation logic without a database.
- Every skipped row is logged with the exact reason.
- The same code runs locally and inside Airflow.

Dimensions are loaded first and reused through lookup dictionaries. This is a small practical ELT pattern inside a primarily ETL architecture.

---

## Data Quality Strategy (Defense in Depth)

Quality is enforced at three layers.

| Layer | What It Catches | Location |
|---------|---------|---------|
| Row-level validation | NULL keys, negative prices, bad ratings, unknown payment methods | `transform.py` |
| Batch-level validation | Empty batches, missing required fields, consistency issues | `quality.py` |
| Database constraints | FK violations, invalid types, business rule violations | Warehouse DDL |

The database remains the last line of defense.

If bad data slips through transformation and quality checks, database constraints still reject it.

---

## Incremental Load via Watermark

`etl_watermark` stores one row:

```text
(id = 1, last_processed TIMESTAMP)
```

Workflow:

1. First run starts at:

```text
1900-01-01
```

2. Pipeline loads all available records.

3. After successful completion:

```sql
MAX(order_date)
```

is written back to the watermark.

4. Future runs only load:

```sql
WHERE order_date > watermark
```

Combined with:

```sql
ON CONFLICT DO NOTHING
```

the pipeline becomes both:

- **Incremental**
- **Idempotent**

---

Documenting omissions helps reviewers understand the project's intended scope.