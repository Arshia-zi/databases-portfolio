"""Import the six-table Smart Warehouse v2 snapshot safely into SQLite.
Run: python scripts/ingest.py
"""
import csv
import sqlite3
from collections import defaultdict
from pathlib import Path

from contract import MODELS, DB_PATH, make_engine, verify_schema

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data_v2"


# ======================================
# 1. Read and validate CSV records
# ======================================
def read_data(data_dir):
    data = {}
    for name, model in MODELS.items():
        path = data_dir / f"{name}.csv"
        columns = list(model.model_fields)
        seen = set()
        rows = []
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            if reader.fieldnames is None or sorted(reader.fieldnames) != sorted(columns):
                raise ValueError(f"{path.name}: incorrect CSV headers")
            for line, raw in enumerate(reader, 2):
                try:
                    if None in raw or any(v is None for v in raw.values()):
                        raise ValueError("Wrong number of CSV fields")
                    # A blank optional CSV field represents SQL NULL.
                    row = model.model_validate({k: None if v == "" else v
                                                for k, v in raw.items()}).model_dump()
                    key = row[columns[0]]
                    if key in seen:
                        raise ValueError(f"Duplicate primary key {key}")
                    seen.add(key)
                    rows.append(row)
                except ValueError as exc:
                    raise ValueError(f"{path.name}, CSV record {line}: {exc}") from exc
        if not rows:
            raise ValueError(f"{path.name}: no data records")
        data[name] = rows
        print(f"Validated {path.name}: {len(rows):,} records")
    return data


# ======================================
# 2. Validate relationships and business rules
# ======================================
def check_data(data, root=ROOT):
    categories = {r["category_id"] for r in data["categories"]}
    locations = {r["location_id"]: r for r in data["locations"]}
    products = {r["product_id"]: r for r in data["products"]}
    employees = {r["employee_id"]: r for r in data["employees"]}
    customers = {r["customer_id"] for r in data["customers"]}

    for name, column in [("categories", "category_name"), ("locations", "location_code"),
                         ("products", "sku"), ("customers", "email")]:
        if len({r[column] for r in data[name]}) != len(data[name]):
            raise ValueError(f"{name}: duplicate {column}")

    addresses = set()
    for location in locations.values():
        allowed = location["allowed_category_id"]
        if allowed is not None and allowed not in categories:
            raise ValueError(f"Location {location['location_id']}: unknown category")
        address = tuple(location[c] for c in ("section", "rack", "level", "bin"))
        # SQLite UNIQUE permits repeated combinations containing NULL.
        if None not in address:
            if address in addresses:
                raise ValueError(f"Duplicate location address: {address}")
            addresses.add(address)

    used = defaultdict(int)
    expected_stock = {}
    root = root.resolve()
    for p in products.values():
        label = f"Product {p['product_id']}"
        if p["category_id"] not in categories or p["location_id"] not in locations:
            raise ValueError(f"{label}: unknown category or location")
        location = locations[p["location_id"]]
        allowed = location["allowed_category_id"]
        if allowed is not None and allowed != p["category_id"]:
            raise ValueError(f"{label}: incorrect storage category")
        used[p["location_id"]] += p["quantity"]
        if used[p["location_id"]] > location["capacity_units"]:
            raise ValueError(f"{label}: location capacity exceeded")
        if p["file_path"] is not None:
            path = (root / p["file_path"]).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f"{label}: missing or invalid document path: {p['file_path']}")
        if p["quantity"] > 0:
            expected_stock[p["product_id"], p["location_id"]] = p["quantity"]

    for order in data["orders"]:
        label = f"Order {order['order_id']}"
        if order["customer_id"] not in customers or order["product_id"] not in products:
            raise ValueError(f"{label}: unknown customer or product")
        eid = order["assigned_employee_id"]
        if eid is not None and (eid not in employees or employees[eid]["is_active"] != 1):
            raise ValueError(f"{label}: unknown or inactive assigned employee")
        # Orders are historical snapshot records, NOT new shipments.
        # Do not deduct or restore their quantities during ingestion.
        # Open orders do not reserve stock under our current data contract.

    print("Data checks passed: relationships, stock, categories, capacity and documents.")
    return expected_stock


# ======================================
# 3. Import in one transaction using bound parameters
# ======================================
def import_data(db_path, data, expected_stock):
    if not db_path.is_file():
        raise FileNotFoundError(f"Database missing: {db_path}")
    con = sqlite3.connect(db_path)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        if con.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise RuntimeError("Foreign-key enforcement is disabled")
        con.execute("BEGIN IMMEDIATE")
        counts = {name: con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
                  for name in MODELS}
        already_populated = any(counts.values())
        for name in MODELS:
            # Table/column names come from our fixed contract, not external input.
            columns = list(MODELS[name].model_fields)
            column_sql = ", ".join(columns)
            values = [tuple(row[c] for c in columns) for row in data[name]]
            if not already_populated:
                placeholders = ", ".join("?" for _ in columns)
                con.executemany(f"INSERT INTO {name} ({column_sql}) VALUES ({placeholders})", values)
                print(f"{name}: {len(values):,} inserted (pending commit)")
            else:
                print(f"{name}: checking {len(values):,} existing records")

        # Verify the entire snapshot, including any effects of database triggers.
        # Never overwrite existing rows or silently skip conflicting records.
        for name in MODELS:
            columns = list(MODELS[name].model_fields)
            values = [tuple(row[c] for c in columns) for row in data[name]]
            existing = con.execute(f"SELECT {', '.join(columns)} FROM {name}").fetchall()
            if len(existing) != len(values) or set(existing) != set(values):
                raise ValueError(f"{name}: database differs from CSV snapshot. "
                                 "No changes committed. Use a separate empty database for a different dataset; "
                                 "check for triggers that modify imported records.")
            if already_populated:
                print(f"{name}: {len(values):,} already imported (unchanged)")
        if con.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Foreign-key violations found")
        actual_stock = con.execute("SELECT product_id, location_id, quantity FROM inventory").fetchall()
        if len(actual_stock) != len(expected_stock) or {(p, l): q for p, l, q in actual_stock} != expected_stock:
            raise ValueError("Inventory view does not match product quantities")
        con.commit()
        print("Inventory and foreign-key checks passed.")
        print(f"Total records in dataset: {sum(map(len, data.values())):,}")
        print("No duplicates added. Database unchanged." if already_populated
              else "Import successful! All records committed.")
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def main():
    engine = make_engine(DB_PATH)
    try:
        verify_schema(engine)
    finally:
        engine.dispose()
    data = read_data(DATA_DIR)
    stock = check_data(data)
    import_data(DB_PATH, data, stock)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"Import failed: {exc}") from exc
