# Smart Warehouse - Data Contract (Version 2)

## 1. General Information

- Database: SQLite (`database/warehouse_v2.db` during the revision).
- Schema: `database/schema.sql`.
- Language: Python.
- Data source: reproducibly generated, fictional CSV files (UTF-8).
- Currency: EUR.
- Source of truth for current stock and location: `products.quantity` and `products.location_id`.
- One SKU has one current location; one order contains one SKU; each product may have one documentation file path.
- No movement history is stored.

## 2. Data Formats

| Data | Format | Example |
|---|---|---|
| IDs | Positive integer | 101 |
| Prices | Nonnegative integer in euro cents | 59900 |
| Weight | Positive integer in grams | 1500 |
| Current stock | Nonnegative integer in units | 50 |
| Order quantity | Positive integer in units | 3 |
| Capacity | Positive integer in units | 100 |
| Reorder level | Nonnegative integer | 10 |
| Date | YYYY-MM-DD | 2026-12-01 |
| Boolean | 0 or 1 | 1 |
| SKU | Unique nonempty text | EL-0001 |
| Storage address | Section-Rack-Level-Bin | A-02-03-02 |
| Documentation | Relative project file path | documents/generated/EL-0001.txt |
| Missing optional value | Empty CSV field, SQL NULL | NULL in SQLite |

Dates, positive IDs, integer types (where not explicitly checked in SQL) and nonempty text are data-validation requirements, not all enforced by the current SQLite schema.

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
- A STORAGE location must have section, rack, level, bin and allowed_category_id; its code must match those address fields.
- A PACKING location may have a NULL allowed_category_id, meaning any category is accepted under our business rules.
- Each product has one required location_id, even when its quantity is zero.
- A product transfer changes location_id for the entire SKU; it does not change quantity.
- A receipt increases quantity; a shipment decreases quantity; a return can increase quantity.
- Products may share a location. Capacity is measured as the sum of all units in that location, not the number of different SKUs.
- Category matching and capacity checks require additional validation or triggers.

## 6. Orders

- Each order references one customer and one product. assigned_employee_id may be NULL.
- An order can contain multiple units of that product, but not multiple different SKUs.
- unit_price_cents stores the price per unit at the time of ordering, which may differ from the current product price.
- Statuses: PENDING, PICKING, PACKED, SHIPPED, CANCELLED, RETURNED.
- Suggested order-processing policy for implementation with the team: pending/picking/packed orders do not deduct or reserve stock; deduct once when shipped; restore once for a full return. Cancelling an unshipped order does not change stock. Partial returns are outside scope.
- These workflow and stock adjustment rules are not implemented by schema.sql alone.

## 7. Documentation

- products.file_path is nullable and stores a relative path to a documentation file, not its contents.
- A product has at most one path; the file should exist when a path is supplied in generated data.
- Document upload history and multiple document types per product are outside scope.

## 8. Constraints Already Defined in schema.sql

- Every table has an integer primary key.
- Six foreign keys reference existing parent records when foreign keys are enabled.
- Category names, product SKUs, customer emails and location codes are unique and NOT NULL.
- Storage address components are jointly unique; SQLite allows repeated NULL combinations for optional packing addresses.
- Required fields cannot be SQL NULL.
- Product price, reorder level and order unit price cannot be negative; weight and capacity must be positive.
- Non-NULL rack, level and bin values must be positive.
- Product quantity must be an integer >= 0; order quantity must be an integer > 0.
- Employee role, location type and order status must be among their allowed values.
- is_active must be 0 or 1.
- STORAGE address requirements and code formatting are checked by SQLite.
- PRAGMA foreign_keys = ON must be enabled for every database connection.

## 9. Additional Business Rules (Not Yet Enforced by the Schema)

For the revised Python contract and Module 4 triggers / application:

- Validate positive IDs, integer quantities/prices/weights/capacities and date formats, required nonempty text and valid optional fields.
- Product categories must match a location's allowed category when it is not NULL.
- The total quantity of all products in a location must not exceed its capacity, including after transfers or stock updates.
- Only active employees may receive new order assignments.
- A live shipment must not exceed current stock; enforce allowed order status transitions and prevent double stock deductions or double returns if implementing automated stock updates.
- Product, location and order changes must preserve the rules, including changes to location capacity or allowed category.
- Invalid operations must be rejected with a clear error; multi-step updates should use a transaction and roll back on failure.

## 10. Data Ingestion

- CSV headers must match the six table definitions.
- Import order: categories, locations, products, employees, customers, orders.
- Use a fixed seed to regenerate the dataset; use only fictional customer and employee information.
- Convert blank optional fields to SQL NULL and validate records with the Python contract.
- Use bound parameters for data values and external input.
- Validate relationships, stock, category placement and capacity.
- Import within a transaction; reject invalid or conflicting data and roll back on failure.
- Reimporting the same unchanged dataset must not create duplicates.
- Generated product quantities represent current stock in a snapshot. Existing order statuses in that snapshot are not new shipping events; importing them must not deduct stock again. Any future order-processing triggers must account for this.

## 11. Inventory View

`inventory` displays product_id, location_id and quantity directly from products where quantity > 0. Zero-stock products remain in products but are excluded from the view. No independent inventory records or movement ledger are maintained.

## 12. Known Scope Limitations

No historical movement records, split stock across locations, multi-product orders, document upload history or movement-specific employee attribution. The simplified scope is deliberate; normalization and denormalization can still be compared through normalized order joins versus a denormalized reporting structure.
