# Smart Warehouse - Data Contract

## 1. General Information

- Database: SQLite
- Programming language: Python
- Data source: Generated CSV files
- Encoding: UTF-8
- Currency: EUR
- Source of truth: movements table for inventory

## 2. Data Formats

| Data | Format | Example |
|---|---|---|
| IDs | Positive integer | 101 |
| Prices | Integer in euro cents | 59900 |
| Weight | Integer in grams | 1500 |
| Quantity | Integer in units | 50 |
| Date | YYYY-MM-DD | 2026-12-01 |
| Timestamp | YYYY-MM-DD HH:MM:SS (UTC) | 2026-12-01 10:30:00 |
| Boolean | 0 or 1 | 1 |
| SKU | Unique text | GPU-001 |
| Location | Section-Rack-Level-Bin | A-02-03-02 |
| Missing optional value | NULL | NULL |

## 3. Product Categories

1. Computer Components
2. Peripherals
3. Mobile Devices
4. Networking
5. Accessories
6. Displays

## 4. Employee Roles

- Manager
- Warehouse Worker
- Order Picker
- Goods-in Clerk

## 5. Location Types

- STORAGE
- PACKING

Storage locations must have a complete address
and an assigned product category.

Packing locations may accept all categories
by setting allowed_category_id to NULL.

## 6. Order Statuses

- PENDING
- PICKING
- PACKED
- SHIPPED
- CANCELLED
- RETURNED

## 7. Movement Rules

| Type | Source | Destination |
|---|---|---|
| RECEIVE | NULL | Storage |
| TRANSFER | Storage | Storage |
| PICK | Storage | Packing |
| SHIP | Packing | NULL |
| RETURN | NULL | Storage |

NULL represents a location outside the warehouse.

PICK, SHIP and RETURN must reference an order item.
RECEIVE and TRANSFER do not require an order item.

## 8. Existing Database Constraints

- Primary keys uniquely identify records.
- Foreign keys reference existing records.
- Product SKUs must be unique.
- Category names must be unique.
- Customer emails must be unique.
- Location codes must be unique.
- Movement reference codes must be unique.
- Prices and reorder levels cannot be negative.
- Movement and order quantities must be positive.
- Source and destination cannot be the same.
- Each product can appear only once per order.
- Movement types determine which location IDs
  must be NULL or non-NULL.
- Foreign keys must be enabled on every connection.

## 9. Additional Business Rules

To be enforced during validation and Module 4:

- Stock must never become negative.
- Location capacity must not be exceeded.
- Products must match the allowed storage category.
- Only active employees may perform new movements.
- Movement types must match actual location types.
- Order-related movements must match the ordered product.
- Shipped quantities must not exceed ordered quantities.
- Returned quantities must not exceed shipped quantities.
- Dates and integer values must be validated.
- Historical movements must not be modified or deleted
  without preserving inventory consistency.

## 10. Data Ingestion

- CSV files must use consistent column names.
- Empty optional CSV fields must become SQL NULL.
- Data must be generated reproducibly using a fixed seed.
- Records must be imported in dependency order.
- Movements must be imported in chronological order,
  with movement_id as a tie-breaker.
- Running ingestion twice must not create duplicates.
- Invalid data must be rejected.
- SQL queries accepting external input must use
  bound parameters.
- Customer and employee data must be fictional.

## 11. Inventory Calculation

Current stock = Incoming quantity - Outgoing quantity

Inventory is calculated using the inventory view.
Zero-stock entries are excluded from the view.
The products table does not store stock quantities.

## 12. Document Types

- Manual
- Technical Specification
- Safety Instruction
- Storage Instruction
- Warranty