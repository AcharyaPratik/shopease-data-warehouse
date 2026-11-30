# Data Dictionary

Every column in the warehouse and OLTP layers, with its type, nullability, constraints, and business purpose.

---

## OLTP Layer — `public.oltp_orders`

The raw landing layer.

Every column is nullable and only loosely constrained because this table mirrors the source CSV.

| Column | Type | Nullable | Notes |
|----------|----------|----------|----------|
| order_id | VARCHAR(50) | No | Natural key from source |
| customer_id | VARCHAR(50) | Yes | May be NULL |
| order_date | TIMESTAMP | Yes | Unparseable dates become NULL |
| customer_age | INTEGER | Yes | Source contains invalid ages |
| gender | VARCHAR(20) | Yes | Multiple formats present |
| city | VARCHAR(100) | Yes | Empty values allowed |
| category | VARCHAR(50) | Yes | Product category |
| product | VARCHAR(255) | Yes | May contain whitespace issues |
| quantity | INTEGER | Yes | Negative values indicate returns |
| unit_price | NUMERIC(10,2) | Yes | Negative values exist |
| discount | NUMERIC(10,2) | Yes | NULL means no discount |
| payment_method | VARCHAR(50) | Yes | Inconsistent casing |
| order_status | VARCHAR(50) | Yes | Multiple forms exist |
| delivery_date | TIMESTAMP | Yes | NULL for undelivered orders |
| rating | NUMERIC(3,1) | Yes | Contains invalid values |
| total_amount | NUMERIC(10,2) | Yes | Source-calculated value |

### Why So Loose?

The OLTP table is a staging area. It intentionally mirrors the source system rather than enforcing business rules.

---

## OLAP Layer — `warehouse.dim_customer`

One row per unique customer.

| Column | Type | Nullable | Constraint | Business Reason |
|----------|----------|----------|----------|----------|
| customer_key | SERIAL | No | PRIMARY KEY | Surrogate key |
| customer_id | VARCHAR(50) | No | UNIQUE | Source customer identifier |
| customer_age | INTEGER | Yes | CHECK 18–100 | Reject unrealistic ages |
| gender | VARCHAR(10) | No | CHECK IN (...) | Normalized values only |
| city | VARCHAR(100) | No | | Missing cities become "Unknown" |

---

## OLAP Layer — `warehouse.dim_product`

One row per unique product/category combination.

| Column | Type | Nullable | Constraint | Business Reason |
|----------|----------|----------|----------|----------|
| product_key | SERIAL | No | PRIMARY KEY | Surrogate key |
| product_name | VARCHAR(255) | No | Composite uniqueness | Clean product names |
| category | VARCHAR(50) | No | | Product grouping |
| catalog_price | NUMERIC(10,2) | No | CHECK >= 0 | Exact currency storage |

---

## OLAP Layer — `warehouse.dim_date`

Pre-computed date dimension.

| Column | Type | Nullable | Constraint | Business Reason |
|----------|----------|----------|----------|----------|
| date_key | INTEGER | No | PRIMARY KEY | YYYYMMDD surrogate key |
| full_date | DATE | No | UNIQUE | Real calendar date |
| year | INTEGER | No | | Faster grouping |
| month | INTEGER | No | CHECK 1-12 | Month number |
| day | INTEGER | No | CHECK 1-31 | Day number |
| quarter | INTEGER | No | CHECK 1-4 | Quarter number |

---

## OLAP Layer — `warehouse.dim_payment`

Payment method dimension.

| Column | Type | Nullable | Constraint |
|----------|----------|----------|----------|
| payment_key | SERIAL | No | PRIMARY KEY |
| payment_method | VARCHAR(50) | No | UNIQUE + CHECK |

Allowed values:

- Bank Transfer
- Cash
- Mastercard
- Visa
- Wallet
- Others

---

## OLAP Layer — `warehouse.fact_orders`

Central fact table.

One row per order.

| Column | Type | Nullable | Constraint | Business Reason |
|----------|----------|----------|----------|----------|
| order_id | VARCHAR(50) | No | PRIMARY KEY | Natural source key |
| customer_key | INTEGER | No | FK | Customer reference |
| product_key | INTEGER | No | FK | Product reference |
| date_key | INTEGER | No | FK | Date reference |
| payment_key | INTEGER | No | FK | Payment reference |
| quantity | INTEGER | No | | Negative indicates returns |
| unit_price | NUMERIC(10,2) | No | CHECK >= 0 | Monetary value |
| discount | NUMERIC(5,2) | Yes | CHECK 0–100 | Stored as a decimal (0.10 = 10%). Source mixed 0.1 and '10%'; both normalize to 0.10 via parse_discount(). NULL = no discount recorded. |
| total_amount | NUMERIC(10,2) | No | CHECK >= 0 | Revenue measure |
| order_status | VARCHAR(20) | No | CHECK IN (...) | Controlled status values |
| rating | NUMERIC(2,1) | Yes | CHECK 1–5 | Optional customer feedback |
| delivery_date | TIMESTAMP | Yes | | NULL when not delivered |

---

## ETL Watermark — `public.etl_watermark`

Tracks incremental loads.

| Column | Type | Nullable | Constraint | Business Reason |
|----------|----------|----------|----------|----------|
| id | INT | No | PRIMARY KEY, CHECK(id=1) | Single-row table |
| last_processed | TIMESTAMP | Yes | | Last successfully loaded timestamp |

---

## Six Key Constraints

| Constraint | Table | Column | Prevents |
|------------|--------|---------|-----------|
| CHECK(unit_price >= 0) | fact_orders | unit_price | Negative prices |
| CHECK(rating BETWEEN 1 AND 5) | fact_orders | rating | Invalid ratings |
| CHECK(order_status IN (...)) | fact_orders | order_status | Invalid status values |
| CHECK(customer_age BETWEEN 18 AND 100) | dim_customer | customer_age | Unrealistic ages |
| CHECK(gender IN (...)) | dim_customer | gender | Unnormalized values |
| UNIQUE(customer_id) | dim_customer | customer_id | Duplicate customers |

Each constraint represents a business rule encoded directly in the database.

---

## Design Notes

### Why NUMERIC and Not FLOAT?

`NUMERIC(10,2)` stores exact monetary values.

Example:

```text
450.10 + 300.20 = 750.30
```

Using `FLOAT` can introduce precision errors:

```text
750.299999...
```

For financial reporting, exactness is required.

---

### Why delivery_date Is Nullable?

For:

- Pending orders
- Shipped orders
- Cancelled orders

a delivery date does not yet exist.

NULL means:

```text
Not applicable yet
```

not

```text
Invalid data
```

---

### Why rating Is Nullable but order_status Is Not?

A customer may never submit a rating.

However, every order must always be in a valid status.

Therefore:

```text
rating       → nullable
order_status → NOT NULL
```

Every nullability decision reflects a business requirement.