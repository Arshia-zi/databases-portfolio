# Smart Warehouse - ER Diagram

## Database Relationships

```mermaid
erDiagram

    categories ||..o{ products : contains
    categories |o..o{ locations : restricts

    products ||..o{ movements : tracks
    products ||..o{ order_items : ordered_in
    products ||..o{ documents : has

    employees ||..o{ movements : performs
    employees |o..o{ orders : assigned_to
    employees ||..o{ documents : uploads

    customers ||..o{ orders : places
    orders ||..o{ order_items : contains

    locations |o..o{ movements : source
    locations |o..o{ movements : destination

    order_items |o..o{ movements : associated_with

    categories {
        INTEGER category_id PK
        TEXT category_name UK
        TEXT description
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
        TEXT order_date
        TEXT status
    }

    order_items {
        INTEGER order_item_id PK
        INTEGER order_id FK
        INTEGER product_id FK
        INTEGER quantity
        INTEGER unit_price_cents
    }

    documents {
        INTEGER document_id PK
        INTEGER product_id FK
        TEXT document_name
        TEXT document_type
        TEXT file_path
        INTEGER uploaded_by FK
        TEXT uploaded_at
    }

    movements {
        INTEGER movement_id PK
        INTEGER product_id FK
        INTEGER employee_id FK
        INTEGER from_location_id FK
        INTEGER to_location_id FK
        INTEGER quantity
        TEXT movement_type
        TEXT movement_date
        INTEGER order_item_id FK
        TEXT reference_code UK
    }
```

## Legend

- PK: Primary Key
- FK: Foreign Key
- UK: Unique Key
- One-to-many: One record can relate to multiple records.
- Optional relationship: A foreign key may be NULL.

## Composite Unique Constraints

- locations: section, rack, level, bin
- order_items: order_id, product_id

## Inventory View

The inventory view calculates the current quantity of
each product at each location using the movements table.

It is a calculated view, not an independent table.

