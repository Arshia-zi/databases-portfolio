-- Create the denormalized reporting table

CREATE TABLE orders_report (
    order_id INTEGER PRIMARY KEY,
    order_date TEXT,
    customer_id INTEGER,
    customer_name TEXT,
    customer_email TEXT,
    product_id INTEGER,
    sku TEXT,
    product_name TEXT,
    category_name TEXT,
    employee_id INTEGER,
    employee_name TEXT,
    quantity INTEGER,
    unit_price_cents INTEGER,
    status TEXT
);

-- Populate the denormalized reporting table
-- by combining data from the five original tables

INSERT INTO orders_report (
    order_id,
    order_date,
    customer_id,
    customer_name,
    customer_email,
    product_id,
    sku,
    product_name,
    category_name,
    employee_id,
    employee_name,
    quantity,
    unit_price_cents,
    status
)
SELECT
    o.order_id,
    o.order_date,
    c.customer_id,
    c.customer_name,
    c.email,
    p.product_id,
    p.sku,
    p.product_name,
    cat.category_name,
    e.employee_id,
    e.first_name || ' ' || e.last_name,
    o.quantity,
    o.unit_price_cents,
    o.status
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN products p ON o.product_id = p.product_id
JOIN categories cat ON p.category_id = cat.category_id
LEFT JOIN employees e ON o.assigned_employee_id = e.employee_id;