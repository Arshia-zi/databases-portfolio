import sqlite3
from pathlib import Path


DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "database"
    / "warehouse_v2.db"
)

con = sqlite3.connect(
    DB_PATH.as_uri() + "?mode=ro",
    uri=True
)

# Injection attempt

sku = "' OR 1=1 --"

# Naive query

naive_query = f"""
    SELECT product_id, sku
    FROM products
    WHERE sku = '{sku}'
"""

naive_result = con.execute(naive_query).fetchall()

print("=== NAIVE QUERY ===")
print(naive_query)
print("Rows returned:", len(naive_result))

# Bound parameters

safe_query = """
    SELECT product_id, sku
    FROM products
    WHERE sku = ?
"""

safe_result = con.execute(
    safe_query, (sku,)
).fetchall()

print("=== BOUND PARAMETERS ===")
print(safe_query)
print("Rows returned:", len(safe_result))

con.close()