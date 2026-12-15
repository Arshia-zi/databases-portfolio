# Evidence – Normalization - Denormalization

## 1. Index

**Query** (order report, normalized): `orders` joined to `customers`, `products`, `categories` and `employees` (LEFT JOIN on employees).



**EXPLAIN QUERY PLAN – before** (normalized, 4 joins, 5 tables):

```text
QUERY PLAN
|--SCAN o
|--SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
|--SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
|--SEARCH cat USING INTEGER PRIMARY KEY (rowid=?)
`--SEARCH e USING INTEGER PRIMARY KEY (rowid=?) LEFT-JOIN
```

**EXPLAIN QUERY PLAN – after** (denormalized `orders_report`, 0 joins, 1 table):

```text
QUERY PLAN
`--SCAN orders_report
```

**Timing** (`.timer ON`, warm-up run excluded from the normalized average):

| Variant | Runs | Average |
|---|---|---:|
| Normalized | 0.327412, 0.338546, 0.305595, 0.384434, 0.389838 s | 349.165 ms |
| Denormalized | 0.311567, 0.315510, 0.310189, 0.314726, 0.311252 s | 312.649 ms |

Improvement: (349.165 − 312.649) / 349.165 × 100 = **10.46 %** faster.

**Row count:** `orders` = 50, `orders_report` = 50 (verified equal after the `INSERT INTO ... SELECT`).

**Decision:** keep the normalized schema for daily operations (consistency, one-row updates). `orders_report` is a candidate for dashboards only.

## 2. Injection

Not applicable for my task. 

## 3. Integrity

- PKs on all six tables, FKs for the 1:N relationships, unique `sku`, `email` and `category_name`.


## 4. AI log

| # | What the AI produced | What was wrong | What I changed | How I verified |
|---|---|---|---|---|
| 1 | Pre-structured starting dataset/schema (generated with AI) | N/A | N/A

## 5. Size

| Table | Rows |
|---|---:|
| categories | 6 |
| locations | 60 |
| products | 30 |
| employees | 5 |
| customers | 20 |
| orders | 50 |
| **Total (original schema)** | **171** |
| orders_report (experiment) | 50 |
