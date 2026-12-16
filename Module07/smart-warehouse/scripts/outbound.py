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
           target_id, quantity, order_id):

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

    print("=== OUTBOUND PRODUCT ===")

    # User input

    employee_id = int(input("Employee ID: "))
    order_id = int(input("Order ID: "))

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

        # Find order

        query = """
            SELECT product_id, quantity, status
            FROM orders
            WHERE order_id = ?
        """

        params = (order_id,)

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

        order = con.execute(query, params).fetchone()

        end = time.perf_counter()

        print(f"Query time: {(end-start)*1000:.6f} ms")

        # Check order

        if order is None:
            raise ValueError("Order not found.")

        if order["status"] != "PACKED":
            raise ValueError("Order is not ready for shipment.")

        product_id = order["product_id"]
        quantity = order["quantity"]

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
            WHERE product_id = ?
        """, (product_id,)).fetchone()

        if product is None:
            raise ValueError("Product not found.")

        source_id = product["location_id"]
        recent_quantity = product["quantity"]
        target_id = None

        # Check if the product is already in the packing area

        recent_location = con.execute("""
            SELECT location_type
            FROM locations
            WHERE location_id = ?
        """, (source_id,)).fetchone()

        if recent_location is None:
            raise ValueError("Invalid .")

        if recent_location["location_type"] != "PACKING":
            raise ValueError("Product is not in the packing area yet.")

        # Check available items

        if quantity > recent_quantity:
            raise ValueError("Not enough stock available.")

        # Outbound product

        result = con.execute("""
            UPDATE products
            SET quantity = quantity - ?
            WHERE product_id = ?
        """, (quantity, product_id))

        status = con.execute("""
                    UPDATE orders
                    SET status = ?
                    WHERE order_id = ?
                """, ("SHIPPED", order_id))

        if result.rowcount != 1:
            raise ValueError("Outbound failed.")

        if status.rowcount != 1:
            raise ValueError("Outbound failed.")

        # Save movement history

        record(
            con,
            product_id,
            employee_id,
            "OUTBOUND",
            source_id,
            target_id,
            quantity,
            order_id
        )

        # Save changes

        con.commit()

        transaction_end = time.perf_counter()

        print("\nOutbound successful.")
        print("Order:", order_id, "was sent by employee:", employee_id)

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