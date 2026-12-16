import sqlite3
from pathlib import Path
import time


# 1. Database path

DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "database"
    / "warehouse_v2.db"
)


# 2. Movement history

def record(con, product_id, employee_id,
           movement_type, source_id,
           target_id, quantity, order_id=None):

    con.execute("""
        INSERT INTO movements (
            product_id, employee_id, movement_type,
            from_location_id, to_location_id, quantity, order_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (product_id, employee_id, movement_type,
          source_id, target_id, quantity, order_id))


# 3. Main program

def main():

    print("=== MOVE PRODUCT ===")

    employee_id = int(input("Employee ID: "))
    sku = input("Product SKU: ").strip()
    destination = input("Destination: ").strip()

    con = sqlite3.connect(DB_PATH.as_uri() + "?mode=rw", uri=True)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")

    try:

        # Ask for packing details before acquiring a write lock.
        target = con.execute("""
            SELECT location_type
            FROM locations
            WHERE location_code = ?
        """, (destination,)).fetchone()

        if target is None:
            raise ValueError("Location not found.")

        order_id = None

        if target["location_type"] == "PACKING":
            order_id = int(input("Order ID: "))
            if input("Confirm physical packing (y/n): ").strip().lower() != "y":
                print("Operation cancelled. No changes.")
                return

        # Start transaction
        transaction_start = time.perf_counter()
        con.execute("BEGIN IMMEDIATE")

        # Check employee
        employee = con.execute("""
            SELECT employee_id
            FROM employees
            WHERE employee_id = ? AND is_active = 1
        """, (employee_id,)).fetchone()

        if employee is None:
            raise ValueError("Invalid employee.")

        # Find product
        product = con.execute("""
            SELECT product_id, category_id, location_id, quantity
            FROM products
            WHERE sku = ?
        """, (sku,)).fetchone()

        if product is None:
            raise ValueError("Product not found.")

        product_id = product["product_id"]
        source_id = product["location_id"]
        quantity = product["quantity"]

        if quantity <= 0:
            raise ValueError("No stock to move.")

        # Find destination again inside the transaction
        target = con.execute("""
            SELECT location_id, location_type, capacity_units,
                   allowed_category_id
            FROM locations
            WHERE location_code = ?
        """, (destination,)).fetchone()

        if target is None:
            raise ValueError("Location not found.")

        target_id = target["location_id"]
        same_location = source_id == target_id
        packing = target["location_type"] == "PACKING"

        if packing != (order_id is not None):
            raise ValueError("Destination changed. Run the operation again.")

        if same_location and not packing:
            raise ValueError("Product is already at this location.")

        # Check category
        allowed = target["allowed_category_id"]
        if allowed is not None and allowed != product["category_id"]:
            raise ValueError("Wrong category.")

        # Validate the order if moving to PACKING
        if packing:
            order = con.execute("""
                SELECT product_id, quantity, status
                FROM orders
                WHERE order_id = ?
            """, (order_id,)).fetchone()

            if order is None:
                raise ValueError("Order not found.")
            if order["product_id"] != product_id:
                raise ValueError("Order does not match the product.")
            if order["status"] not in ("PENDING", "PICKING"):
                raise ValueError("Order is not awaiting packing.")
            if order["quantity"] > quantity:
                raise ValueError("Not enough stock for this order.")

        # Do not move stock away from a packing area with packed orders.
        if not same_location:
            packed_order = con.execute("""
                SELECT order_id FROM orders
                WHERE product_id = ? AND status = 'PACKED'
                LIMIT 1
            """, (product_id,)).fetchone()
            if packed_order is not None:
                raise ValueError("Ship the packed order before moving stock.")

        # Capacity query and query plan
        query = """
            SELECT COALESCE(SUM(quantity), 0)
            FROM products
            WHERE location_id = ?
        """
        params = (target_id,)

        print("\nQuery plan:")
        for row in con.execute("EXPLAIN QUERY PLAN " + query, params):
            print(row[3])

        start = time.perf_counter()
        occupied = con.execute(query, params).fetchone()[0]
        end = time.perf_counter()
        print(f"Query time: {(end-start)*1000:.6f} ms")

        capacity = target["capacity_units"]
        free_space = capacity - occupied
        incoming = 0 if same_location else quantity

        print("Capacity:", capacity)
        print("Occupied:", occupied)
        print("Available:", free_space)

        if incoming > free_space:
            raise ValueError("Not enough space.")

        # Move the whole SKU only if the location actually changes.
        if not same_location:
            result = con.execute("""
                UPDATE products
                SET location_id = ?
                WHERE product_id = ?
            """, (target_id, product_id))

            if result.rowcount != 1:
                raise ValueError("Movement failed.")

            record(con, product_id, employee_id, "MOVE",
                   source_id, target_id, quantity, order_id)

        # Confirm packing in the same transaction.
        if packing:
            if order["status"] == "PENDING":
                result = con.execute("""
                    UPDATE orders SET status = ?
                    WHERE order_id = ? AND status = ?
                """, ("PICKING", order_id, "PENDING"))
                if result.rowcount != 1:
                    raise ValueError("Could not start picking.")

            result = con.execute("""
                UPDATE orders SET status = ?
                WHERE order_id = ? AND status = ?
            """, ("PACKED", order_id, "PICKING"))
            if result.rowcount != 1:
                raise ValueError("Packing failed.")

        con.commit()
        transaction_end = time.perf_counter()

        if same_location:
            print("\nPacking successful. No duplicate movement recorded.")
        else:
            print("\nMovement successful.")
        print("Product:", sku)
        print("Stock quantity:", quantity)
        print("From location:", source_id)
        print("To location:", target_id)
        if packing:
            print("Order:", order_id)
            print("Packed quantity:", order["quantity"])
            print("Order status: PACKED")
        print("Total transaction time:",
              (transaction_end - transaction_start) * 1000, "ms")

    except (ValueError, sqlite3.Error) as error:
        con.rollback()
        print("Operation rejected:", error)

    finally:
        con.close()


if __name__ == "__main__":
    try:
        main()
    except (ValueError, sqlite3.Error) as error:
        print("Error:", error)
