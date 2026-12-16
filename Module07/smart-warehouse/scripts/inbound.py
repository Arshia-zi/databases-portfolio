import sqlite3
from pathlib import Path
import time


# 1. Database path

DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "database"
    / "warehouse_v2.db"
)


# 2. Function for movement history

def record(con, product_id, employee_id,
           movement_type, source_id,
           target_id, quantity, order_id=None):

    con.execute("""
        INSERT INTO movements (
            product_id,
            employee_id,
            movement_type,
            from_location_id,
            to_location_id,
            quantity,
            order_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        product_id,
        employee_id,
        movement_type,
        source_id,
        target_id,
        quantity,
        order_id
    ))


# 3. Main program

def main():

    print("=== INBOUND PRODUCT ===")

    # User input

    employee_id = int(input("Employee ID: "))
    sku = input("Product SKU: ").strip()
    quantity = int(input("Quantity: "))
    destination = input("Destination: ").strip()

    # Connect to the database

    con = sqlite3.connect(
        DB_PATH.as_uri() + "?mode=rw",
        uri=True
    )

    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")

    try:

        # Start transaction

        transaction_start = time.perf_counter()
        con.execute("BEGIN IMMEDIATE")

        # Check quantity

        if quantity <= 0:
            raise ValueError("Quantity must be positive.")

        # Check employee

        employee = con.execute("""
            SELECT employee_id
            FROM employees
            WHERE employee_id = ?
            AND is_active = 1
        """, (employee_id,)).fetchone()

        if employee is None:
            raise ValueError("Invalid employee.")

        # Find product

        product = con.execute("""
            SELECT product_id, category_id,
                   location_id, quantity
            FROM products
            WHERE sku = ?
        """, (sku,)).fetchone()

        if product is None:
            raise ValueError("Product not found.")

        product_id = product["product_id"]
        category_id = product["category_id"]
        source_id = None

        # Find destination

        target = con.execute("""
            SELECT location_id, location_type,
                   capacity_units,
                   allowed_category_id
            FROM locations
            WHERE location_code = ?
        """, (destination,)).fetchone()

        if target is None:
            raise ValueError("Location not found.")

        target_id = target["location_id"]
        capacity = target["capacity_units"]
        allowed = target["allowed_category_id"]
        recent_quantity = product["quantity"]
        location_type = target["location_type"]

        # Check target

        if location_type == "PACKING":
            raise ValueError("Cannot inbound to packing area.")

        if target_id!=product["location_id"] and recent_quantity > 0:
                    raise ValueError("The item already exists in the another location.")

        # Check category

        if allowed is not None and allowed != category_id:
            raise ValueError("Wrong category.")

        # SQL query for occupied capacity

        query = """
            SELECT COALESCE(SUM(quantity), 0)
            FROM products
            WHERE location_id = ?
        """

        params = (target_id,)

        # Explain query plan

        plan = con.execute(
            "EXPLAIN QUERY PLAN " + query,
            params
        ).fetchall()

        print("\nQuery plan:")

        for row in plan:
            print(row[3])

        # Measure query execution time

        start = time.perf_counter()

        occupied = con.execute(
            query, params
        ).fetchone()[0]

        end = time.perf_counter()

        print(f"Query time: {(end-start)*1000:.6f} ms")

        # Check available capacity

        free_space = capacity - occupied

        print("Capacity:", capacity)
        print("Occupied:", occupied)
        print("Available:", free_space)

        if quantity > free_space:
            raise ValueError("Not enough space.")

        # Inbound product

        if recent_quantity == 0:
            result = con.execute("""
                UPDATE products
                SET quantity = ?, location_id = ?
                WHERE product_id = ?
            """, (quantity, target_id, product_id))
        else:
            result = con.execute("""
                UPDATE products
                SET quantity = quantity + ?
                WHERE product_id = ?
            """, (quantity, product_id))

        if result.rowcount != 1:
            raise ValueError("Inbound failed.")

        # Save movement history

        record(
            con,
            product_id,
            employee_id,
            "INBOUND",
            source_id,
            target_id,
            quantity
        )

        # Save changes

        con.commit()

        transaction_end = time.perf_counter()

        print("\nInbound successful.")
        print("Product:", sku)
        print("Quantity:", quantity)
        print("To location:", target_id)

        print(
            "Total transaction time:",
            (transaction_end - transaction_start) * 1000,
            "ms"
        )

    except (ValueError, sqlite3.Error) as error:

        con.rollback()
        print("Operation rejected:", error)

    finally:

        con.close()


# 4. Run program

if __name__ == "__main__":
    try:
        main()
    except (ValueError, sqlite3.Error) as error:
        print("Error:", error)