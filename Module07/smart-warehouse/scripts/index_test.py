import sqlite3
from pathlib import Path
import time


DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "database"
    / "warehouse_v2.db"
)


# Open original database

original = sqlite3.connect(
    DB_PATH.as_uri() + "?mode=ro",
    uri=True
)

# Create temporary copy in memory

con = sqlite3.connect(":memory:")
original.backup(con)
original.close()


query = """
    SELECT COALESCE(SUM(quantity), 0)
    FROM products
    WHERE location_id = ?
"""

location_id = int(input("Location ID: "))
params = (location_id,)

repetitions = 10000


def test(label):

    print("\n", label)

    plan = con.execute(
        "EXPLAIN QUERY PLAN " + query,
        params
    ).fetchall()

    for row in plan:
        print(row[3])

    start = time.perf_counter()

    for i in range(repetitions):
        result = con.execute(
            query, params
        ).fetchone()[0]

    end = time.perf_counter()

    average = (
        (end - start) * 1000 / repetitions
    )

    print("Query result:", result)
    print("Average time:", average, "ms")


# Count rows

rows = con.execute(
    "SELECT COUNT(*) FROM products"
).fetchone()[0]

print("Table rows:", rows)


# Test without index

con.execute("""
    DROP INDEX IF EXISTS idx_products_location
""")

test("WITHOUT INDEX")


# Test with index

con.execute("""
    CREATE INDEX idx_products_location
    ON products(location_id)
""")

test("WITH INDEX")


con.close()