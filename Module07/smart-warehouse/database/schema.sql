PRAGMA foreign_keys = ON;


-- ======================================
--  Table 1: Categories
-- ======================================

CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY,
    category_name TEXT NOT NULL UNIQUE,
    description TEXT
);


-- ======================================
--  Table 2: Products
-- ======================================

CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    product_name TEXT NOT NULL,
    category_id INTEGER NOT NULL,
    brand TEXT NOT NULL,
    price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
    weight_grams INTEGER NOT NULL CHECK (weight_grams > 0),
    reorder_level INTEGER NOT NULL DEFAULT 10
        CHECK (reorder_level >= 0), 

    FOREIGN KEY (category_id) 
        REFERENCES categories(category_id)
);
--(CHECK — prevents incorrect values, such as a negative price.)
--(FOREIGN KEY — connects the product to its category.)


-- ======================================
--  Table 3 — Locations
-- ======================================

CREATE TABLE IF NOT EXISTS locations (
    location_id INTEGER PRIMARY KEY,
    location_code TEXT NOT NULL UNIQUE,
    section TEXT,
    rack INTEGER CHECK (rack > 0),
    level INTEGER CHECK (level > 0),
    bin INTEGER CHECK (bin > 0),
    allowed_category_id INTEGER,
    capacity_units INTEGER NOT NULL CHECK (capacity_units > 0),
    location_type TEXT NOT NULL
        CHECK (location_type IN ('STORAGE', 'PACKING')),

    UNIQUE (section, rack, level, bin),

    CHECK (
        location_type = 'PACKING'
        OR (
            section IS NOT NULL
            AND rack IS NOT NULL
            AND level IS NOT NULL
            AND bin IS NOT NULL
            AND allowed_category_id IS NOT NULL
            AND location_code = printf(
                '%s-%02d-%02d-%02d',
                section, rack, level, bin
            )
        )
    ),

    FOREIGN KEY (allowed_category_id)
        REFERENCES categories(category_id)
);


-- ======================================
--  Table 4 — Employees
-- ======================================

CREATE TABLE IF NOT EXISTS employees (
    employee_id INTEGER PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (
        role IN (
            'Manager',
            'Warehouse Worker',
            'Order Picker',
            'Goods-in Clerk'
        )
    ),
    hire_date TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0, 1))
);


-- ======================================
--  Table 5 — Customers
-- ======================================

CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY,
    customer_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    city TEXT NOT NULL,
    country TEXT NOT NULL
);


-- ======================================
--  Table 6 — Orders
-- ======================================

CREATE TABLE IF NOT EXISTS orders (
    order_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    assigned_employee_id INTEGER,
    order_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING' --(DEFAULT 'PENDING' means that every new order starts as pending unless another valid status is specified.)
        CHECK (status IN (
            'PENDING',
            'PICKING',
            'PACKED',
            'SHIPPED',
            'CANCELLED',
            'RETURNED'
        )),

    FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id),

    FOREIGN KEY (assigned_employee_id)
        REFERENCES employees(employee_id)
);


-- ======================================
--  Table 7 — Order items
-- ======================================

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price_cents INTEGER NOT NULL
        CHECK (unit_price_cents >= 0),

    UNIQUE (order_id, product_id),

    FOREIGN KEY (order_id)
        REFERENCES orders(order_id),

    FOREIGN KEY (product_id)
        REFERENCES products(product_id)
); 
--(Why two separate tables for orders? Because one order can contain multiple products.)


-- ======================================
--  Table 8 — Documents
-- ======================================

CREATE TABLE IF NOT EXISTS documents (
    document_id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    document_name TEXT NOT NULL,
    document_type TEXT NOT NULL,
    file_path TEXT NOT NULL,
    uploaded_by INTEGER NOT NULL,
    uploaded_at TEXT NOT NULL,

    FOREIGN KEY (product_id)
        REFERENCES products(product_id),

    FOREIGN KEY (uploaded_by)
        REFERENCES employees(employee_id)
);
--(This connects product documentation to products and employees.)


-- ======================================
--  Table 9 — Movements
-- ======================================

CREATE TABLE IF NOT EXISTS movements (
    movement_id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    employee_id INTEGER NOT NULL,
    from_location_id INTEGER,
    to_location_id INTEGER,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    movement_type TEXT NOT NULL,
    movement_date TEXT NOT NULL,
    order_item_id INTEGER,
    reference_code TEXT NOT NULL UNIQUE,

    CHECK (from_location_id <> to_location_id),

    CHECK (
        (
            movement_type IN ('RECEIVE', 'RETURN')
            AND from_location_id IS NULL
            AND to_location_id IS NOT NULL
        )
        OR (
            movement_type IN ('TRANSFER', 'PICK')
            AND from_location_id IS NOT NULL
            AND to_location_id IS NOT NULL
        )
        OR (
            movement_type = 'SHIP'
            AND from_location_id IS NOT NULL
            AND to_location_id IS NULL
        )
    ),

    FOREIGN KEY (product_id)
        REFERENCES products(product_id),

    FOREIGN KEY (employee_id)
        REFERENCES employees(employee_id),

    FOREIGN KEY (from_location_id)
        REFERENCES locations(location_id),

    FOREIGN KEY (to_location_id)
        REFERENCES locations(location_id),

    FOREIGN KEY (order_item_id)
        REFERENCES order_items(order_item_id)
);


-- ======================================
-- View 1: Inventory (Current Stock)
-- ======================================

CREATE VIEW IF NOT EXISTS inventory AS

SELECT
    product_id,
    location_id,
    SUM(quantity_change) AS quantity

FROM (
    SELECT
        product_id,
        to_location_id AS location_id,
        quantity AS quantity_change
    FROM movements
    WHERE to_location_id IS NOT NULL

    UNION ALL

    SELECT
        product_id,
        from_location_id AS location_id,
        -quantity AS quantity_change
    FROM movements
    WHERE from_location_id IS NOT NULL
)

GROUP BY product_id, location_id

HAVING SUM(quantity_change) <> 0;

