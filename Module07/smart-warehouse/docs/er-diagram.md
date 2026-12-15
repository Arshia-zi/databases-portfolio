# Smart Warehouse - ER Diagram (Version 2)

## Database Relationships

```mermaid
erDiagram
    categories ||..o{ products : contains
    categories |o..o{ locations : restricts
    locations ||..o{ products : stores
    customers ||..o{ orders : places
    employees |o..o{ orders : handles
    products ||..o{ orders : ordered_in
    products ||..o{ movements : moved_in
    employees ||..o{ movements : performs
    locations |o..o{ movements : source
    locations |o..o{ movements : destination
    orders |o..o{ movements : relates_to

    categories {
        INTEGER category_id PK
        TEXT category_name UK
        TEXT description
    }

    locations {
        INTEGER location_id PK
        TEXT location_code UK
        TEXT section
        INTEGER rack
        INTEGER level
        INTEGER bin
        INTEGER allowed_category_id FK
        INTEGER capacity_units
        TEXT location_type
    }

    products {
        INTEGER product_id PK
        TEXT sku UK
        TEXT product_name
        INTEGER category_id FK
        TEXT brand
        INTEGER price_cents
        INTEGER weight_grams
        INTEGER reorder_level
        INTEGER location_id FK
        INTEGER quantity
        TEXT file_path
    }

    employees {
        INTEGER employee_id PK
        TEXT first_name
        TEXT last_name
        TEXT role
        TEXT hire_date
        INTEGER is_active
    }

    customers {
        INTEGER customer_id PK
        TEXT customer_name
        TEXT email UK
        TEXT city
        TEXT country
    }

    orders {
        INTEGER order_id PK
        INTEGER customer_id FK
        INTEGER assigned_employee_id FK
        INTEGER product_id FK
        INTEGER quantity
        INTEGER unit_price_cents
        TEXT order_date
        TEXT status
    }

    movements {
        INTEGER movement_id PK
        INTEGER product_id FK
        INTEGER employee_id FK
        TEXT movement_type
        INTEGER from_location_id FK
        INTEGER to_location_id FK
        INTEGER quantity
        INTEGER order_id FK
        TEXT movement_date
    }
```

## Legend

- PK: Primary key.
- FK: Foreign key.
- UK: Unique key.
- Each product belongs to exactly one category and one current location.
- Each order references exactly one customer and one product, and optionally one employee.
- Each location has zero or one allowed category. A storage location must have one; a packing location may have none.
- Each movement references exactly one product and one employee, and optionally one order.
- A movement may reference a source location and a destination location. INBOUND uses no source, OUTBOUND uses no destination, and MOVE uses both.
- All eleven foreign-key relationships are non-identifying; child records have their own primary keys.

## Composite Unique Constraint

- `locations`: (`section`, `rack`, `level`, `bin`).

## Inventory View

The `inventory` view reads `product_id`, `location_id` and `quantity` from `products`, excluding zero-stock records. It is not a separate table and does not store a second copy of stock.

## Scope and Limitations

- Seven tables, eleven foreign keys and one view.
- One location per SKU at a time; partial transfers between locations are not supported.
- One product type per order, with one or more units.
- At most one documentation path per product.
- Movement history stores the product, responsible employee, movement type, quantity, timestamp, source and destination, and optional order. Existing stock is the opening snapshot.
- `idx_products_location` indexes `products(location_id)` for stock and capacity queries.
