# Smart Warehouse - Data Contract (Version 3)

## 1. General Information

- Database: SQLite (`database/warehouse_v2.db`); schema: `database/schema.sql`.
- Language: Python; user interface: Streamlit (`app.py`).
- Data source: reproducibly generated, fictional CSV files (UTF-8).
- Currency: EUR.
- Source of truth for current stock and location: `products.quantity` and `products.location_id`.
- One SKU has one current location; one order contains one SKU; each product may have one documentation file path.
- `movements` records warehouse operations after the initial stock snapshot.

## 2. Data Formats

| Data | Format | Example |
|---|---|---|
| IDs | Positive integer | 101 |
| Prices | Nonnegative integer in euro cents | 59900 |
| Weight | Positive integer in grams | 1500 |
| Current stock | Nonnegative integer in units | 50 |
| Order / movement quantity | Positive integer in units | 3 |
| Capacity | Positive integer in units | 100 |
| Reorder level | Nonnegative integer | 10 |
| Date | YYYY-MM-DD | 2026-12-01 |
| Movement timestamp | YYYY-MM-DD HH:MM:SS (UTC, SQLite default) | 2026-12-16 00:00:06 |
| Movement type | INBOUND, MOVE, OUTBOUND | MOVE |
| Boolean | 0 or 1 | 1 |
| SKU | Unique nonempty text | EL-0001 |
| Storage address | Section-Rack-Level-Bin | A-02-03-02 |
| Documentation | Relative project file path | documents/generated_v2/EL-0001.txt |
| Missing optional value | Empty CSV field, SQL NULL | NULL in SQLite |

Dates, positive IDs, integer types (where not explicitly checked in SQL) and nonempty text are data-validation requirements, not all enforced by the SQLite schema.

## 3. Product Categories

- Computer Components
- Peripherals
- Mobile Devices
- Networking
- Accessories
- Displays

## 4. Employee Roles

- Manager
- Warehouse Worker
- Order Picker
- Goods-in Clerk

## 5. Locations and Products

- Location types: STORAGE, PACKING.
- STORAGE requires section, rack, level, bin and allowed_category_id; its code must match the address fields.
- PACKING may have a NULL allowed_category_id, meaning any category is accepted.
- Each product has one required location_id, even when its quantity is zero.
- Products may share a location. Capacity is measured as the sum of all units in that location, not the number of SKUs.
- Category matching and capacity are checked during receipts and transfers; database triggers may enforce additional rules.

## 6. Warehouse Operations

| Operation | Stock and location changes | Main requirements |
|---|---|---|
| INBOUND | Increase quantity; set a new location only if the existing stock is zero | Positive quantity, STORAGE, matching category, sufficient capacity |
| MOVE | Transfer the entire SKU; quantity unchanged | Positive stock, matching category, sufficient capacity |
| OUTBOUND | Deduct the full order quantity; location unchanged | PACKED order, stock in PACKING, sufficient stock |

All operations require an active employee. Successful physical movements are recorded in `movements`. A failed operation must not change stock, order status or movement history.

## 7. Orders

- Each order references one customer and one product; assigned_employee_id may be NULL.
- An order may contain multiple units of one SKU. unit_price_cents is the price at the time of ordering.
- Statuses: PENDING, PICKING, PACKED, SHIPPED, CANCELLED, RETURNED.
- For a new packing operation, MOVE to PACKING requires a matching PENDING or PICKING order and physical packing confirmation. The order becomes PACKED (via PICKING if necessary).
- OUTBOUND ships a PACKED order once, deducts its quantity and sets its status to SHIPPED.
- PENDING, PICKING and PACKED do not deduct or formally reserve stock. Automatic cancellation and returns are outside the implemented workflow.
- Ordinary relocation is blocked when the SKU has existing PACKED orders. The application provides an explicit recovery operation for inconsistent opening data (see Section 14).

## 8. Movement History

`movements` is a runtime table, not a source of initial stock.

| Column | Meaning |
|---|---|
| movement_id | Primary key |
| product_id | Product foreign key |
| employee_id | Responsible employee foreign key |
| movement_type | INBOUND, MOVE or OUTBOUND |
| from_location_id | Source location foreign key, nullable |
| to_location_id | Destination location foreign key, nullable |
| quantity | Positive integer in units |
| order_id | Related order foreign key, nullable |
| movement_date | Operation timestamp; defaults to CURRENT_TIMESTAMP |

| Type | Source | Destination | Order |
|---|---|---|---|
| INBOUND | NULL | Required | NULL |
| MOVE | Required | Required, different from source | Optional |
| OUTBOUND | Required | NULL | Required |

Initial quantities are an opening snapshot, not reconstructed historical movements. Packing at the current location does not create a duplicate movement record.

## 9. Documentation

- products.file_path is nullable and stores a relative path, not the contents of a file.
- A product has at most one path; the file should exist when supplied in generated data.
- Document upload history and multiple document types per product are outside scope.

## 10. Database Constraints

- Seven tables with integer primary keys and eleven foreign-key relationships; one inventory view.
- Category names, product SKUs, customer emails and location codes are unique and NOT NULL.
- Storage address components are jointly unique; SQLite permits repeated NULL combinations for packing addresses.
- Required fields cannot be SQL NULL. Prices and reorder levels cannot be negative; weight and capacity must be positive.
- Non-NULL rack, level and bin values must be positive. Product quantity is an integer >= 0; order and movement quantities are positive integers.
- Employee role, location type, order status and movement type have defined allowed values. is_active is 0 or 1.
- STORAGE address requirements and code formatting are checked by SQLite.
- Enable `PRAGMA foreign_keys = ON` on connections used for writes and integrity checks.

## 11. Additional Business Rules and Transactions

- The Python contract validates IDs, data types, dates, required text and optional fields. Ingestion also validates references, active assigned employees, category placement and capacity.
- Application logic validates employee activity, destination eligibility, available stock and order transitions. The UI provides early feedback; it does not replace database constraints.
- Product, location and order changes must preserve category and capacity rules, including changes to location definitions. Additional database triggers must be tested separately.
- Operations use `BEGIN IMMEDIATE`, bound parameters, `COMMIT` and `ROLLBACK`. Stock changes, related order updates and movement records are committed together or rolled back on failure.

## 12. Data Ingestion and Export

- Import the six source CSV files with matching headers in dependency order: categories, locations, products, employees, customers, orders.
- Use a fixed seed and fictional customer and employee information. Convert blank optional fields to SQL NULL and validate with the Python contract.
- Import in a transaction using bound parameters; reject invalid or conflicting data and roll back on failure.
- Reimporting the same unchanged snapshot must not create duplicates. Do not overwrite a live database with the original snapshot.
- Initial order statuses are snapshot records, not new shipping events; importing them must not deduct stock again.
- `contract.py` verifies all seven SQL tables, their columns, primary keys and foreign keys, plus the inventory view. Only the six initial tables belong to the CSV import mapping (`MODELS`).
- `movements.csv` is exported from SQLite and is not imported by the snapshot ingestion script.

## 13. Inventory View

`inventory` displays product_id, location_id and quantity directly from products where quantity > 0. Zero-stock products remain in products. The view does not store a separate copy of stock; `movements` records subsequent operations.

## 14. Application Interface and Consistency

- Streamlit provides Dashboard, Operations, Database Explorer, Movement History and Performance & Security.
- The UI displays current stock, related orders, eligible destinations, validation messages and execution results.
- Opening snapshot data may contain PACKED orders whose products are in STORAGE. After physical verification, `Reconcile packed stock` checks available stock for the packed orders, category and capacity, moves the SKU to PACKING, records a MOVE and preserves existing order statuses.

## 15. Security and Query Performance

- Bind data values and external inputs using `?` placeholders; do not concatenate user input into SQL.
- `idx_products_location` indexes `products(location_id)` for stock and capacity queries. Order lookups use the integer primary key.
- Use `EXPLAIN QUERY PLAN` to inspect query execution and `time.perf_counter()` to measure query and transaction times.
- The index benchmark compares the same query and data before and after indexing on a temporary database copy. The injection demonstration uses a read-only connection.
- Measured results and screenshots are documented in [evidence-parameters-indexes.md](evidence-parameters-indexes.md).

## 16. Known Scope Limitations

No split stock across locations, multi-product orders, partial shipments, formal stock reservation system, automated cancellations or returns, or document upload history. SQLite is local; installations do not automatically share changes. Historical movements before the opening snapshot are not reconstructed. The simplified scope is deliberate; normalization and denormalization can still be compared through normalized order joins versus a denormalized reporting structure.
