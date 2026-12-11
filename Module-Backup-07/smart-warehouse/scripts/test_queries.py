"""Smart Warehouse - Step 6: read-only SQL query demonstrations."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parents[1] / 'database' / 'warehouse.db'

# 1. Products and their categories
QUERIES = [
    ('1. Products and categories', '''
        SELECT p.sku, p.product_name, c.category_name
        FROM products AS p
        JOIN categories AS c ON p.category_id = c.category_id
        ORDER BY p.product_id
        LIMIT 10
    '''),
    # 2. First project question: exact storage locations and available stock.
    ('2. Product locations and quantities', '''
        SELECT p.sku, p.product_name, l.location_code, i.quantity
        FROM inventory AS i
        JOIN products AS p ON i.product_id = p.product_id
        JOIN locations AS l ON i.location_id = l.location_id
        WHERE l.location_type = 'STORAGE' AND i.quantity > 0
        ORDER BY p.product_id, l.location_code
        LIMIT 10
    '''),
    # 3. Total stock per product, including products with zero stock.
    ('3. Total stock per product', '''
        SELECT p.sku, p.product_name,
               COALESCE(SUM(i.quantity), 0) AS total_stock
        FROM products AS p
        LEFT JOIN inventory AS i ON p.product_id = i.product_id
        GROUP BY p.product_id, p.sku, p.product_name
        ORDER BY p.product_id
        LIMIT 10
    '''),
    # 4. Count movement records, not hours or productivity ratings.
    ('4. Employee movement activity', '''
        SELECT e.employee_id, e.first_name, e.last_name,
               COUNT(m.movement_id) AS movement_count
        FROM employees AS e
        LEFT JOIN movements AS m ON e.employee_id = m.employee_id
        GROUP BY e.employee_id, e.first_name, e.last_name
        ORDER BY movement_count DESC, e.employee_id
        LIMIT 10
    '''),
    # 5. Show the recent movement history, including external endpoints.
    ('5. Recent movement history', '''
        SELECT m.movement_date, p.sku, m.movement_type,
               COALESCE(src.location_code, 'OUTSIDE') AS source,
               COALESCE(dst.location_code, 'OUTSIDE') AS destination,
               m.quantity
        FROM movements AS m
        JOIN products AS p ON m.product_id = p.product_id
        LEFT JOIN locations AS src ON m.from_location_id = src.location_id
        LEFT JOIN locations AS dst ON m.to_location_id = dst.location_id
        ORDER BY m.movement_date DESC, m.movement_id DESC
        LIMIT 10
    '''),
    # 6. Show individual order lines with customer and product information.
    ('6. Customer order items', '''
        SELECT o.order_id, c.customer_name, o.status,
               p.product_name, oi.quantity,
               oi.unit_price_cents * oi.quantity AS line_total_cents
        FROM orders AS o
        JOIN customers AS c ON o.customer_id = c.customer_id
        JOIN order_items AS oi ON o.order_id = oi.order_id
        JOIN products AS p ON oi.product_id = p.product_id
        ORDER BY o.order_id, oi.order_item_id
        LIMIT 10
    '''),
    # 7. Find document names and relative file paths.
    ('7. Product documentation', '''
        SELECT p.sku, d.document_type, d.document_name, d.file_path
        FROM documents AS d
        JOIN products AS p ON d.product_id = p.product_id
        ORDER BY p.product_id, d.document_id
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
            for row in cursor:
                print(' | '.join(str(value) for value in row))
        print('\nAll seven queries executed successfully. Database unchanged.')
    finally:
        con.close()


if __name__ == '__main__':
    main()
