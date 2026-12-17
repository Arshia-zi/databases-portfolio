"""Smart Warehouse v2 - Part 3 demonstration: invalid operation -> readable
error -> corrected operation.  Works on an in-memory COPY, so the real
database is never changed.   Run: python demo_part3.py [path/to/warehouse_v2.db]
"""
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DB_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[0] / "database" / "warehouse_v2.db"
TRIGGERS = HERE.parent / "database" / "triggers.sql"


def open_copy():
    source = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)
    con = sqlite3.connect(":memory:")
    source.backup(con)
    source.close()
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(TRIGGERS.read_text(encoding="utf-8"))
    return con


def attempt(con, label, sql, params=()):
    try:
        con.execute(sql, params)
        print(f"  OK       {label}")
    except sqlite3.Error as exc:
        print(f"  REJECTED {label}\n           -> {exc}")


def show(con, sql, params=()):
    for row in con.execute(sql, params):
        print("           ", row)


def main():
    con = open_copy()
    where = ("SELECT p.sku, p.product_name, l.location_code, p.quantity, l.capacity_units "
             "FROM products p JOIN locations l USING (location_id) WHERE p.product_id = 2")
    print("Start state (product 2, a Peripherals product):")
    show(con, where)

    print("\nDemo 1 - wrong storage section")
    attempt(con, "move the mouse into A-01-01-01 (Computer Components)",
            "UPDATE products SET location_id = 1 WHERE product_id = 2")
    attempt(con, "corrected: move it to B-01-01-02 (Peripherals)",
            "UPDATE products SET location_id = "
            "(SELECT location_id FROM locations WHERE location_code = 'B-01-01-02') "
            "WHERE product_id = 2")
    show(con, where)

    print("\nDemo 2 - over capacity")
    attempt(con, "receive 500 units into a 400-unit bin",
            "UPDATE products SET quantity = 500 WHERE product_id = 2")
    attempt(con, "corrected: receive 250 units",
            "UPDATE products SET quantity = 250 WHERE product_id = 2")
    show(con, where)

    print("\nDemo 3 - a second product filling the same bin")
    attempt(con, "add 200 Peripherals units to the same bin (250 + 200 > 400)",
            "INSERT INTO products (product_id, sku, product_name, category_id, brand, price_cents, "
            "weight_grams, location_id, quantity) VALUES "
            "(900, 'EL-0900', 'Test Keyboard', 2, 'ClickLab', 5900, 800, "
            "(SELECT location_id FROM products WHERE product_id = 2), 200)")
    attempt(con, "corrected: add 100 units (250 + 100 fits)",
            "INSERT INTO products (product_id, sku, product_name, category_id, brand, price_cents, "
            "weight_grams, location_id, quantity) VALUES "
            "(900, 'EL-0900', 'Test Keyboard', 2, 'ClickLab', 5900, 800, "
            "(SELECT location_id FROM products WHERE product_id = 2), 100)")

    print("\nDemo 4 - shrinking a bin below its stock")
    attempt(con, "shrink that bin to 100 units (it holds 350)",
            "UPDATE locations SET capacity_units = 100 WHERE location_id = "
            "(SELECT location_id FROM products WHERE product_id = 2)")
    attempt(con, "corrected: shrink to 350 units",
            "UPDATE locations SET capacity_units = 350 WHERE location_id = "
            "(SELECT location_id FROM products WHERE product_id = 2)")

    print("\nDemo 5 - negative / non-integer stock (CHECK constraints from schema.sql)")
    attempt(con, "set quantity to -5", "UPDATE products SET quantity = -5 WHERE product_id = 2")
    attempt(con, "set quantity to '2.5'", "UPDATE products SET quantity = '2.5' WHERE product_id = 2")
    attempt(con, "corrected: set quantity to 40", "UPDATE products SET quantity = 40 WHERE product_id = 2")

    print("\nDemo 6 - order assigned to an inactive employee")
    con.execute("UPDATE employees SET is_active = 0 WHERE employee_id = 2")
    attempt(con, "assign order 1 to inactive employee 2",
            "UPDATE orders SET assigned_employee_id = 2 WHERE order_id = 1")
    attempt(con, "corrected: assign order 1 to active employee 3",
            "UPDATE orders SET assigned_employee_id = 3 WHERE order_id = 1")

    stock = "SELECT quantity FROM products WHERE product_id = 4"
    print("\nDemo 7 - order workflow (order 8 is PENDING)")
    attempt(con, "ship order 8 straight from PENDING (skips picking/packing)",
            "UPDATE orders SET status = 'SHIPPED' WHERE order_id = 8")
    attempt(con, "corrected: PENDING -> PICKING",
            "UPDATE orders SET status = 'PICKING' WHERE order_id = 8")

    print("\nDemo 8 - picking an order that nobody is assigned to (order 33)")
    attempt(con, "start picking order 33 with no employee",
            "UPDATE orders SET status = 'PICKING' WHERE order_id = 33")
    attempt(con, "corrected: assign active employee 3, then start picking",
            "UPDATE orders SET assigned_employee_id = 3 WHERE order_id = 33")
    attempt(con, "          ... PENDING -> PICKING",
            "UPDATE orders SET status = 'PICKING' WHERE order_id = 33")

    print("\nDemo 9 - shipping more than the stock (order 3 = 2 units of product 4, PACKED)")
    con.execute("UPDATE products SET quantity = 1 WHERE product_id = 4")
    print("  stock of product 4 now:", con.execute(stock).fetchone()[0])
    attempt(con, "ship order 3 (needs 2 units, only 1 in stock)",
            "UPDATE orders SET status = 'SHIPPED' WHERE order_id = 3")
    print("  stock after the rejected shipment (unchanged):", con.execute(stock).fetchone()[0])
    con.execute("UPDATE products SET quantity = 14 WHERE product_id = 4")
    print("  goods received, stock of product 4 now:", con.execute(stock).fetchone()[0])
    attempt(con, "corrected: ship order 3",
            "UPDATE orders SET status = 'SHIPPED' WHERE order_id = 3")
    print("  stock after shipping (deducted once):", con.execute(stock).fetchone()[0])
    attempt(con, "save the shipped order again (no double deduction)",
            "UPDATE orders SET status = 'SHIPPED' WHERE order_id = 3")
    print("  stock still:", con.execute(stock).fetchone()[0])

    print("\nDemo 10 - closed orders and returns")
    attempt(con, "change the quantity of the shipped order 3 to 9",
            "UPDATE orders SET quantity = 9 WHERE order_id = 3")
    attempt(con, "return order 3 (full return restores the stock once)",
            "UPDATE orders SET status = 'RETURNED' WHERE order_id = 3")
    print("  stock after the return:", con.execute(stock).fetchone()[0])
    attempt(con, "re-ship the returned order 3",
            "UPDATE orders SET status = 'SHIPPED' WHERE order_id = 3")

    print("\nIntegrity check after the demo:",
          con.execute("PRAGMA foreign_key_check").fetchall() or "no foreign-key violations")
    con.close()
    print("Real database unchanged (demo ran on an in-memory copy).")


if __name__ == "__main__":
    main()
