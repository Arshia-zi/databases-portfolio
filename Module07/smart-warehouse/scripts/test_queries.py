"""Smart Warehouse v2 - read-only SQL query demonstrations."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / 'database' / 'warehouse_v2.db'

# 1. Products and their categories.
QUERIES = [
    ('1. Products and categories', '''
        SELECT p.sku, p.product_name, c.category_name
        FROM products AS p
        JOIN categories AS c ON p.category_id = c.category_id
        ORDER BY p.product_id
        LIMIT 10
    '''),
    # 2. Exact storage locations and positive physical stock.
    ('2. Product locations and quantities', '''
        SELECT p.sku, p.product_name, l.location_code, i.quantity
        FROM inventory AS i
        JOIN products AS p ON i.product_id = p.product_id
        JOIN locations AS l ON i.location_id = l.location_id
        WHERE l.location_type = 'STORAGE' AND i.quantity > 0
        ORDER BY p.product_id, l.location_code
        LIMIT 10
    '''),
    # 3. Current stock, including products with zero stock.
    ('3. Current stock per product', '''
        SELECT sku, product_name, quantity AS current_stock, reorder_level
        FROM products
        ORDER BY product_id
        LIMIT 10
    '''),
    # 4. Count assigned orders, not completed tasks or productivity.
    ('4. Orders assigned to employees', '''
        SELECT e.employee_id, e.first_name, e.last_name,
               COUNT(o.order_id) AS assigned_orders
        FROM employees AS e
        LEFT JOIN orders AS o ON e.employee_id = o.assigned_employee_id
        GROUP BY e.employee_id, e.first_name, e.last_name
        ORDER BY assigned_orders DESC, e.employee_id
        LIMIT 10
    '''),
    # 5. Sum units of all SKUs in each location, including empty locations.
    ('5. Storage capacity and remaining space', '''
        SELECT l.location_code, l.capacity_units,
               COALESCE(SUM(p.quantity), 0) AS occupied_units,
               l.capacity_units - COALESCE(SUM(p.quantity), 0) AS remaining_units
        FROM locations AS l
        LEFT JOIN products AS p ON l.location_id = p.location_id
        WHERE l.location_type = 'STORAGE'
        GROUP BY l.location_id, l.location_code, l.capacity_units
        ORDER BY occupied_units DESC, l.location_code
        LIMIT 10
    '''),
    # 6. Each order now refers directly to one SKU.
    ('6. Customer orders and total prices', '''
        SELECT o.order_id, c.customer_name, o.status, p.product_name,
               o.quantity, o.unit_price_cents * o.quantity AS order_total_cents
        FROM orders AS o
        JOIN customers AS c ON o.customer_id = c.customer_id
        JOIN products AS p ON o.product_id = p.product_id
        ORDER BY o.order_id
        LIMIT 10
    '''),
    # 7. Each product may have one relative documentation path.
    ('7. Product documentation', '''
        SELECT sku, product_name, file_path
        FROM products
        WHERE file_path IS NOT NULL
        ORDER BY product_id
        LIMIT 10
    '''),
]


def main():
    if not DB_PATH.is_file():
        raise SystemExit(f'Database not found: {DB_PATH}')
    # Open read-only, so these tests cannot modify the database.
    con = sqlite3.connect(DB_PATH.as_uri() + '?mode=ro', uri=True)
    try:
        con.execute('PRAGMA foreign_keys = ON')
        for title, sql in QUERIES:
            print('\n' + title)
            cursor = con.execute(sql)
            print(' | '.join(col[0] for col in cursor.description))
            rows = cursor.fetchall()
            for row in rows:
                print(' | '.join('NULL' if value is None else str(value) for value in row))
            if not rows:
                print('(No matching records)')
        print('\nAll seven queries executed successfully. Database unchanged.')
    finally:
        con.close()


if __name__ == '__main__':
    main()
