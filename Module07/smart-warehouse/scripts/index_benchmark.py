import sqlite3
from pathlib import Path
import time
from statistics import median


DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "database"
    / "warehouse_v2.db"
)

# Create a temporary database copy

source = sqlite3.connect(
    DB_PATH.as_uri() + "?mode=ro",
    uri=True
)

con = sqlite3.connect(":memory:")

source.backup(con)
source.close()

# Query

query = """
    SELECT COALESCE(SUM(quantity), 0)
    FROM products
    WHERE location_id = ?
"""

params = (32,)

REPEATS = 1000


# Benchmark function

def benchmark(label):

    print("\n===", label, "===")

    # Explain query plan

    plan = con.execute(
        "EXPLAIN QUERY PLAN " + query,
        params
    ).fetchall()

    for row in plan:
        print(row[3])

    # Warm up

    for _ in range(20):
        con.execute(query, params).fetchone()

    # Measure execution time

    timings = []

    for _ in range(REPEATS):

        start = time.perf_counter()

        result = con.execute(
            query, params
        ).fetchone()[0]

        end = time.perf_counter()

        timings.append((end - start) * 1000)

    median_time = median(timings)

    print("Query result:", result)
    print("Executions:", REPEATS)
    print(f"Median query time: {median_time:.6f} ms")

    return median_time, result


# Number of rows

row_count = con.execute("""
    SELECT COUNT(*)
    FROM products
""").fetchone()[0]

print("Products in database:", row_count)

# 1. Without index

con.execute("""
    DROP INDEX IF EXISTS idx_products_location
""")

before, result_before = benchmark("WITHOUT INDEX")

# 2. With index

con.execute("""
    CREATE INDEX idx_products_location
    ON products(location_id)
""")

after, result_after = benchmark("WITH INDEX")

# 3. Comparison

print("\n=== COMPARISON ===")

print(f"Without index: {before:.6f} ms")
print(f"With index:    {after:.6f} ms")

print(f"Speedup: {before / after:.2f}x")

print("Results identical:", result_before == result_after)

con.close()