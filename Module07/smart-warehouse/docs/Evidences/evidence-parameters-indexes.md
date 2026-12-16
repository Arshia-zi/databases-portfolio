# Evidence — Bound Parameters and Indexes

**Project:** Smart Warehouse (Module 07)  
**Database:** SQLite — `database/warehouse_v2.db`  
**Test dataset:** 30 products  
**Scope:** Warehouse operation tests, parameter binding, SQL injection demonstration, query plans and index performance.

## 1. Summary

All five warehouse operations in the end-to-end test completed successfully: one INBOUND, three MOVE operations and one OUTBOUND. The exported movement history contains all five records, including the order reference for packing and shipping. The SQL injection demonstration returned 30 rows with an unsafe query and zero rows with a parameterized query. The index benchmark showed that `idx_products_location` changed the query plan from a table scan to an indexed search and reduced the measured median query time by 40%, without changing the result.

The measurements and screenshots below are from the actual local test runs, not simulated results.

## 2. Functional test: warehouse operations

The test used employee ID `5`, product ID `22` (SKU `EL-0022`) and order ID `2` (three units). The product initially had six units in storage location `D-01-02-02` (ID `32`).

| Step | Operation | Source location | Destination location | Movement quantity | Stock after | Result |
| --- | --- | --- | --- | ---: | ---: | --- |
| 1 | INBOUND | External / NULL | D-01-02-02 (32) | 20 | 26 | PASS |
| 2 | MOVE | D-01-02-02 (32) | D-01-02-03 (33) | 26 | 26 | PASS |
| 3 | MOVE | D-01-02-03 (33) | PACK-02 (56) | 26 | 26 | PASS |
| 4 | OUTBOUND | PACK-02 (56) | External / NULL | 3 | 23 | PASS |
| 5 | MOVE | PACK-02 (56) | D-01-02-02 (32) | 23 | 23 | PASS |

### 2.1 INBOUND — Receiving stock

`python scripts/inbound.py`

The destination had capacity for 400 units, with six occupied and 394 available. The program accepted 20 additional units and recorded an INBOUND movement into location 32. The subsequent MOVE confirms the resulting stock of 26 units.

### 2.2 MOVE — Storage to storage

`python scripts/move.py`

All 26 units were moved from location 32 to location 33. The destination was empty and had capacity for 400 units. The quantity remained unchanged because a MOVE changes the location, not the total stock.

### 2.3 MOVE — Storage to packing

`python scripts/move.py`

All 26 units were moved from location 33 to PACK-02 (location 56). The packing area had capacity for 500 units and was empty before the operation. Order ID 2 was entered and physical packing was confirmed. Three units were packed for the order, and its status changed to `PACKED`. The movement quantity is 26 because the current database model stores each SKU at one location, while the order quantity is only three.

### 2.4 OUTBOUND — Shipping the order

`python scripts/outbound.py`

The program found order 2, validated that it was ready for shipment and successfully shipped it using employee ID 5. The outbound movement removed three units from location 56. The next MOVE confirms that 23 units remained. The implemented outbound transaction updates the order to `SHIPPED`; the screenshot reports successful completion, although it does not display a separate SELECT of the final order status.

### 2.5 MOVE — Returning the remaining stock

`python scripts/move.py`

The remaining 23 units were moved from location 56 back to location 32. The original storage location was empty before this operation and had capacity for 400 units. This completed the workflow with 23 units in the original storage location (6 + 20 − 3).

### 2.6 Movement history and CSV export

`python scripts/export_movements.py`

The exported `data_v2/movements.csv` contains the following five records. Empty CSV fields represent SQL `NULL` values. Timestamps are reproduced as displayed in the export; no timezone conversion has been applied.

| movement_id | product_id | employee_id | movement_type | from_location_id | to_location_id | quantity | order_id | movement_date |
| ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| 1 | 22 | 5 | INBOUND | NULL | 32 | 20 | NULL | 2026-12-15 23:59:17 |
| 2 | 22 | 5 | MOVE | 32 | 33 | 26 | NULL | 2026-12-15 23:59:36 |
| 3 | 22 | 5 | MOVE | 33 | 56 | 26 | 2 | 2026-12-16 00:00:06 |
| 4 | 22 | 5 | OUTBOUND | 56 | NULL | 3 | 2 | 2026-12-16 00:00:19 |
| 5 | 22 | 5 | MOVE | 56 | 32 | 23 | NULL | 2026-12-16 00:00:39 |

The records demonstrate that all five operations were persisted, in the expected order, with the correct quantities and source/destination locations. The two order-related movements reference order 2. The CSV is an export of the SQLite history, not a second independent source of stock data.

## 3. Bound parameters and SQL injection test

### 3.1 How bound parameters are used

The warehouse scripts use SQLite placeholders (`?`) and pass values separately to `con.execute()`. User-provided values are not concatenated into the SQL statement. SQLite binds the supplied values as data rather than interpreting them as SQL syntax.

Examples from the implementation:

| Operation | Parameterized SQL (abbreviated where necessary) | Example bound values |
| --- | --- | --- |
| INBOUND / MOVE: find product | `SELECT ... FROM products WHERE sku = ?` | `('EL-0022',)` |
| Check employee | `SELECT employee_id FROM employees WHERE employee_id = ? AND is_active = 1` | `(5,)` |
| INBOUND / MOVE: find destination | `SELECT ... FROM locations WHERE location_code = ?` | `('D-01-02-02',)` |
| INBOUND / MOVE: calculate occupied capacity | `SELECT COALESCE(SUM(quantity), 0) FROM products WHERE location_id = ?` | `(32,)` |
| INBOUND: increase stock | `UPDATE products SET quantity = quantity + ? WHERE product_id = ?` | `(20, 22)` |
| MOVE: change location | `UPDATE products SET location_id = ? WHERE product_id = ?` | `(33, 22)` |
| OUTBOUND: find order | `SELECT product_id, quantity, status FROM orders WHERE order_id = ?` | `(2,)` |
| OUTBOUND: decrease stock | `UPDATE products SET quantity = quantity - ? WHERE product_id = ?` | `(3, 22)` |
| OUTBOUND: update order status | `UPDATE orders SET status = ? WHERE order_id = ?` | `('SHIPPED', 2)` |
| Record OUTBOUND | `INSERT INTO movements (...) VALUES (?, ?, ?, ?, ?, ?, ?)` | `(22, 5, 'OUTBOUND', 56, None, 3, 2)` |

For example, the product lookup uses:

```python
product = con.execute("""
    SELECT product_id, category_id, location_id, quantity
    FROM products
    WHERE sku = ?
""", (sku,)).fetchone()
```

When `sku` is `EL-0022`, the placeholder receives that string. The trailing comma creates a one-element Python tuple. The same binding mechanism is used for integer IDs, quantities and status values. Python `None` is bound as SQL `NULL`.

### 3.2 SQL injection demonstration

**Script:** `scripts/test_injection.py`

The test intentionally compares an unsafe f-string query with a parameterized query using the same input. It runs in read-only mode against the project's own database (`mode=ro`); the intentionally unsafe query is confined to this demonstration.

Test input:

```text
' OR 1=1 --
```

**Unsafe version (naive string interpolation):**

```python
naive_query = f"""
    SELECT product_id, sku
    FROM products
    WHERE sku = '{sku}'
"""
naive_result = con.execute(naive_query).fetchall()
```

The resulting SQL is:

```sql
SELECT product_id, sku
FROM products
WHERE sku = '' OR 1=1 --'
```

The injected `OR 1=1` makes the condition true for every row, and `--` comments out the trailing quote.

**Safe version (bound parameter):**

```python
safe_query = """
    SELECT product_id, sku
    FROM products
    WHERE sku = ?
"""
safe_result = con.execute(safe_query, (sku,)).fetchall()
```

Here the input is treated as one literal SKU value. No product matches it, so no rows are returned.

### 3.3 Actual results

| Metric | Naive query | Bound parameters |
| --- | --- | --- |
| Input | `' OR 1=1 --` | `' OR 1=1 --` |
| Rows returned | 30 | 0 |
| SQL structure changed by input | Yes | No |
| Injection successful | Yes | No |

**Conclusion — PASS:** The unsafe query returned all 30 product records, whereas the parameterized query returned zero. This demonstrates that bound parameters prevent this attempted SQL injection in the tested query. The application uses the same parameter-binding approach in its operational statements. This is a targeted demonstration, not a comprehensive security audit.

## 4. Index usage and operation performance

### 4.1 Index definition and query

A secondary index was created on the foreign-key column `products.location_id`:

```sql
CREATE INDEX IF NOT EXISTS idx_products_location
ON products(location_id);
```

INBOUND and MOVE use the following query to calculate how many units are already stored at the destination:

```sql
SELECT COALESCE(SUM(quantity), 0)
FROM products
WHERE location_id = ?;
```

`SUM(quantity)` adds the quantities of all matching products. `COALESCE(..., 0)` returns zero when no products match. The index allows SQLite to find the products for a specific location without scanning the entire products table. Because `quantity` is not part of this index, SQLite still retrieves the matching rows to compute the sum.

OUTBOUND instead looks up a single order:

```sql
SELECT product_id, quantity, status
FROM orders
WHERE order_id = ?;
```

`order_id` is an `INTEGER PRIMARY KEY`, so SQLite can search by the rowid directly. This lookup does not use `idx_products_location` and does not require an additional secondary index on the primary key.

### 4.2 EXPLAIN QUERY PLAN and timing implementation

The scripts first request the execution plan using the same SQL statement and parameters as the actual query:

```python
plan = con.execute("EXPLAIN QUERY PLAN " + query, params).fetchall()
for row in plan:
    print(row[3])
```

`EXPLAIN QUERY PLAN` reports the access strategy chosen by SQLite. It is not a measurement of execution time. `row[3]` contains the human-readable plan detail.

The scripts then measure the actual query separately using `time.perf_counter()`:

```python
start = time.perf_counter()
result = con.execute(query, params).fetchone()
end = time.perf_counter()
print(f"Query time: {(end - start) * 1000:.6f} ms")
```

The measured interval includes execution and fetching the result through Python, but excludes the separate EXPLAIN call. Multiplying by 1,000 converts seconds to milliseconds.

A second timer starts immediately before `BEGIN IMMEDIATE` and ends after `con.commit()`. The total transaction time therefore includes acquiring the write transaction, database checks, queries, updates, movement history insertion, diagnostic output inside the transaction and the commit. It excludes user input collected before the timer starts. A failed operation is rolled back rather than committed.

### 4.3 Actual operation measurements

All five measurements below were transcribed from the successful operation screenshots in Section 2. Transaction durations are rounded to six decimal places.

| Operation | Query time (ms) | Total transaction time (ms) | Observed query plan |
| --- | ---: | ---: | --- |
| INBOUND | 0.062200 | 10.374300 | SEARCH products USING INDEX idx_products_location (location_id=?) |
| MOVE 1 — storage to storage | 0.035500 | 15.920000 | SEARCH products USING INDEX idx_products_location (location_id=?) |
| MOVE 2 — storage to packing | 0.072200 | 14.695500 | SEARCH products USING INDEX idx_products_location (location_id=?) |
| OUTBOUND | 0.062000 | 18.684000 | SEARCH orders USING INTEGER PRIMARY KEY (rowid=?) |
| MOVE 3 — packing to storage | 0.017200 | 19.818900 | SEARCH products USING INDEX idx_products_location (location_id=?) |

The INBOUND and all three MOVE plans confirm that the secondary index was actually used in the warehouse workflow. OUTBOUND confirms efficient primary-key lookup instead. All five measured SELECT operations completed in less than 0.1 ms in this run. Total transaction times ranged from approximately 10.37 to 19.82 ms.

The transaction times are larger because they cover much more work than a single SELECT, including writes and commit. These measurements are individual operation timings, not a controlled comparison of index performance; different operations and parameters should not be treated as equivalent benchmark workloads.

## 5. Index benchmark — without vs. with index

**Script:** `scripts/index_benchmark.py`

### 5.1 Methodology

The benchmark opens the working SQLite database in read-only mode, copies it into an in-memory database using SQLite's backup API, and changes only the temporary copy. It compares the same capacity query, with identical data and parameter `location_id = 32`, in two configurations:

1. Drop `idx_products_location` in the temporary copy and capture the plan.
2. Perform 20 warm-up executions, then measure 1,000 executions and calculate the median.
3. Recreate `idx_products_location` in the temporary copy and repeat the same procedure.
4. Compare the median times and verify that the query result is identical.

```sql
-- Without index (temporary copy only)
DROP INDEX IF EXISTS idx_products_location;

-- With index (temporary copy only)
CREATE INDEX idx_products_location ON products(location_id);
```

Warm-up executions reduce the influence of initial query preparation and caching. The median is less sensitive to occasional timing outliers than an arithmetic mean. Both test configurations use the same in-memory dataset; no working stock or history records are changed by the benchmark.

### 5.2 Actual results

| Metric | Without index | With index |
| --- | --- | --- |
| Products in dataset | 30 | 30 |
| Parameter | `location_id = 32` | `location_id = 32` |
| Measured executions | 1,000 | 1,000 |
| Query plan | `SCAN products` | `SEARCH products USING INDEX idx_products_location (location_id=?)` |
| Query result (occupied units) | 23 | 23 |
| Median query time | 0.002000 ms | 0.001200 ms |
| Result equality | — | `True` |

The dataset size is confirmed by the injection demonstration (30 returned product rows). The benchmark screenshot starts after the row-count header, so the count itself is not visible in that screenshot.

### 5.3 Interpretation

**Without the index:**

```text
SCAN products
```

SQLite scans the products table to identify rows matching the requested location.

**With the index:**

```text
SEARCH products USING INDEX idx_products_location (location_id=?)
```

SQLite uses the location index to find matching records and computes the sum from them. The identical result of 23 units confirms that the optimization did not change the query's meaning.

Measured speedup:

```text
0.002000 / 0.001200 = 1.67x
```

Measured median time reduction:

```text
(0.002000 - 0.001200) / 0.002000 * 100 = 40%
```

**Conclusion — PASS:** The plan changed from a full table scan to an indexed search, the result remained identical, and the median measured execution time decreased by 40% (a 1.67x speedup) in this experiment.

**Limitations:** The test uses a small dataset of 30 products and a warmed-up in-memory database. The absolute difference is only 0.000800 ms (0.8 microseconds); timings can vary between runs and hardware. This demonstrates index usage and a measured improvement under the stated conditions, not a guaranteed speedup for every dataset. The benchmark excludes index creation cost and does not measure the extra storage or write-maintenance cost of the index.

## 6. Final evidence summary

| Evidence item | Observed result | Status |
| --- | --- | --- |
| INBOUND | 20 units received; stock increased from 6 to 26 | PASS |
| MOVE | Three successful location changes | PASS |
| Packing confirmation | Order 2 reported as PACKED | PASS |
| OUTBOUND | Order 2 successfully shipped; remaining stock 23 | PASS |
| Movement history / CSV export | Five matching records | PASS |
| SQL injection comparison | Unsafe: 30 rows; bound: 0 rows | PASS |
| Index usage in operation plans | Four capacity queries used `idx_products_location` | PASS |
| OUTBOUND query plan | Primary-key search | PASS |
| Index benchmark | SCAN → SEARCH; 23 units in both cases; 1.67x measured speedup | PASS |

This report covers the parameter, index and successful warehouse-operation evidence. Separate integrity/trigger rejection tests, ingestion idempotency, and other project-wide evidence requirements are outside its scope and are not claimed as tested here.
