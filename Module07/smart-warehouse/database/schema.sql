PRAGMA foreign_keys = ON;

-- ======================================
-- Table 1: Categories
-- ======================================
CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY,
    category_name TEXT NOT NULL UNIQUE,
    description TEXT
);

-- ======================================
-- Table 2: Locations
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
-- Table 3: Products
-- ======================================
-- Each SKU has one current location and one stock quantity.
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
    location_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(quantity) = 'integer' AND quantity >= 0),
    file_path TEXT,

    FOREIGN KEY (category_id)
        REFERENCES categories(category_id),

    FOREIGN KEY (location_id)
        REFERENCES locations(location_id)
);

-- ======================================
-- Table 4: Employees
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
-- Table 5: Customers
-- ======================================
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY,
    customer_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    city TEXT NOT NULL,
    country TEXT NOT NULL
);

-- ======================================
-- Table 6: Orders
-- ======================================
-- Each order contains one SKU, possibly with multiple units.
CREATE TABLE IF NOT EXISTS orders (
    order_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL,
    assigned_employee_id INTEGER,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL
        CHECK (typeof(quantity) = 'integer' AND quantity > 0),
    unit_price_cents INTEGER NOT NULL
        CHECK (unit_price_cents >= 0),
    order_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING'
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
        REFERENCES employees(employee_id),

    FOREIGN KEY (product_id)
        REFERENCES products(product_id)
);

-- ======================================
-- Table 7: Movements
-- ======================================
-- Each movement Unique identifiers for each transaction, product, and employee; 
-- transaction type; origin and destination locations; quantity of items involved in the 
-- transaction; and the number of the associated order

CREATE TABLE IF NOT EXISTS movements (
    movement_id INTEGER PRIMARY KEY,

    product_id INTEGER NOT NULL,
    employee_id INTEGER NOT NULL,

    movement_type TEXT NOT NULL
        CHECK (movement_type IN (
            'INBOUND', 'OUTBOUND', 'MOVE'
        )),

    from_location_id INTEGER,
    to_location_id INTEGER,

    quantity INTEGER NOT NULL
        CHECK (typeof(quantity) = 'integer'
               AND quantity > 0),

    order_id INTEGER,

    movement_date TEXT NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (product_id)
        REFERENCES products(product_id),

    FOREIGN KEY (employee_id)
        REFERENCES employees(employee_id),

    FOREIGN KEY (from_location_id)
        REFERENCES locations(location_id),

    FOREIGN KEY (to_location_id)
        REFERENCES locations(location_id),

    FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
);

-- ======================================
-- View 1: Inventory (Current Stock)
-- ======================================
CREATE VIEW IF NOT EXISTS inventory AS
SELECT product_id, location_id, quantity
FROM products
WHERE quantity > 0;

-- ======================================
-- Index 1: Inventory (Location of Product)
-- ======================================
CREATE INDEX IF NOT EXISTS idx_products_location
ON products(location_id);
