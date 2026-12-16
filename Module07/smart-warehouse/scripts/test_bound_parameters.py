
import sqlite3
from pathlib import Path

# Locate the original warehouse database
ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "database" / "warehouse_v2.db"

# Open the original database in read-only mode
source = sqlite3.connect(
    DB_PATH.as_uri() + "?mode=ro",
    uri=True
)

# Create a temporary database in memory
con = sqlite3.connect(":memory:")
source.backup(con)
source.close()

# Test customer information
name = "O'Connor"
email = "bound-parameters-test@example.com"
city = "Bielefeld"
country = "Germany"

# Ensure the test customer does not already exist
assert con.execute(
    "SELECT COUNT(*) FROM customers WHERE email = ?",
    (email,)
).fetchone()[0] == 0


# ==========================================
# TEST 1: WITHOUT BOUND PARAMETERS
# ==========================================

print("TEST 1 - WITHOUT bound parameters")

unsafe_sql = f"""
INSERT INTO customers (
    customer_name, email, city, country
)
VALUES ('{name}', '{email}', '{city}', '{country}')
"""

try:
    con.execute(unsafe_sql)

except sqlite3.OperationalError as exc:
    print(f"Failed as expected: {exc}")

else:
    raise AssertionError(
        "Unsafe query unexpectedly succeeded"
    )

assert con.execute(
    "SELECT COUNT(*) FROM customers WHERE email = ?",
    (email,)
).fetchone()[0] == 0

print("Rows inserted: 0")


# ==========================================
# TEST 2: WITH BOUND PARAMETERS
# ==========================================

print("\nTEST 2 - WITH bound parameters")

safe_sql = """
INSERT INTO customers (
    customer_name, email, city, country
)
VALUES (?, ?, ?, ?)
"""

con.execute(safe_sql, (name, email, city, country))

# Verify that the customer was stored correctly
row = con.execute(
    "SELECT customer_name FROM customers WHERE email = ?",
    (email,)
).fetchone()

assert row == (name,)

print("Insertion successful.")
print(f"Stored name: {row[0]}")
print("Rows inserted: 1")

# Close and discard the temporary database
con.close()

print("\nPASS: Bound parameters handled the apostrophe correctly.")
print("Original database was not modified.")
