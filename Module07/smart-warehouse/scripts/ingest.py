"""Import a complete Smart Warehouse CSV dataset safely into SQLite.
Run from the project root: python scripts/ingest.py
"""
import csv
import sqlite3
from collections import defaultdict
from pathlib import Path

from contract import MODELS, DB_PATH, make_engine, verify_schema

ROOT = Path(__file__).resolve().parents[1]


# 1. Read and validate CSV records using the existing Pydantic contract.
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
                    # Empty optional CSV fields represent SQL NULL.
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
        if name == "movements":
            rows.sort(key=lambda r: (r["movement_date"], r["movement_id"]))
        data[name] = rows
        print(f"Validated {path.name}: {len(rows):,} records")
    return data


# 2. Check cross-record movement rules before writing to the database.
# These checks complement the later SQLite triggers; they do not replace them.
def check_movements(data):
    products = {r["product_id"]: r for r in data["products"]}
    locations = {r["location_id"]: r for r in data["locations"]}
    employees = {r["employee_id"]: r for r in data["employees"]}
    items = {r["order_item_id"]: r for r in data["order_items"]}
    orders = {r["order_id"]: r for r in data["orders"]}
    stock = defaultdict(int)
    used = defaultdict(int)
    picked = defaultdict(int)
    shipped = defaultdict(int)
    returned = defaultdict(int)
    packing_by_item = defaultdict(int)
    kinds = {"RECEIVE": (None, "STORAGE"), "RETURN": (None, "STORAGE"),
             "TRANSFER": ("STORAGE", "STORAGE"), "PICK": ("STORAGE", "PACKING"),
             "SHIP": ("PACKING", None)}
    for row in data["movements"]:
        p, q, kind = row["product_id"], row["quantity"], row["movement_type"]
        src, dst, item_id = row["from_location_id"], row["to_location_id"], row["order_item_id"]
        label = f"Movement {row['movement_id']}"
        def require(condition, message):
            if not condition:
                raise ValueError(f"{label}: {message}")
        require(p in products and row["employee_id"] in employees, "Unknown product or employee")
        require(employees[row["employee_id"]]["is_active"] == 1, "Inactive employee")
        require(src is None or src in locations, "Unknown source location")
        require(dst is None or dst in locations, "Unknown destination location")
        actual_types = (locations[src]["location_type"] if src is not None else None,
                        locations[dst]["location_type"] if dst is not None else None)
        require(actual_types == kinds[kind], "Incorrect location type")
        if item_id is not None:
            require(item_id in items, "Unknown order item")
            item = items[item_id]
            require(item["product_id"] == p, "Product does not match order item")
            require(item["order_id"] in orders, "Unknown order")
            require(row["movement_date"][:10] >= orders[item["order_id"]]["order_date"],
                    "Movement precedes order")
        if kind == "PICK":
            picked[item_id] += q
            require(picked[item_id] <= items[item_id]["quantity"], "Picked too many units")
            packing_by_item[item_id, dst] += q
        elif kind == "SHIP":
            require(packing_by_item[item_id, src] >= q, "Not enough units picked for this order at packing location")
            packing_by_item[item_id, src] -= q
            shipped[item_id] += q
            require(shipped[item_id] <= items[item_id]["quantity"], "Shipped too many units")
        elif kind == "RETURN":
            returned[item_id] += q
            require(returned[item_id] <= shipped[item_id], "Returned more than shipped")
        if src is not None:
            require(stock[p, src] >= q, "Insufficient stock")
            stock[p, src] -= q
            used[src] -= q
        if dst is not None:
            allowed = locations[dst]["allowed_category_id"]
            require(allowed is None or allowed == products[p]["category_id"], "Wrong product category")
            require(used[dst] + q <= locations[dst]["capacity_units"], "Capacity exceeded")
            stock[p, dst] += q
            used[dst] += q
    print("Movement history validation passed.")
    return {key: qty for key, qty in stock.items() if qty != 0}


# 3. Import everything in one transaction, using bound parameters.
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
        for name, rows in data.items():
            # Identifiers come only from the fixed contract, never from CSV input.
            columns = list(MODELS[name].model_fields)
            values = [tuple(row[c] for c in columns) for row in rows]
            column_sql = ", ".join(columns)
            if already_populated:
                # Identical snapshot -> no-op. Different snapshot -> fail safely.
                existing = con.execute(f"SELECT {column_sql} FROM {name}").fetchall()
                if len(existing) != len(values) or set(existing) != set(values):
                    raise ValueError(f"{name}: existing database differs from CSV dataset. "
                                     "No changes made; use a separate empty database for a different dataset.")
                print(f"{name}: {len(values):,} already imported (unchanged)")
            else:
                placeholders = ", ".join("?" for _ in columns)
                con.executemany(f"INSERT INTO {name} ({column_sql}) VALUES ({placeholders})", values)
                print(f"{name}: {len(values):,} inserted (pending commit)")
        if con.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Foreign-key violations found")
        actual_stock = {(p, l): q for p, l, q in con.execute(
            "SELECT product_id, location_id, quantity FROM inventory")}
        if actual_stock != expected_stock:
            raise ValueError("Inventory view does not match the movement history")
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
    data = read_data(ROOT / "data")
    stock = check_movements(data)
    import_data(DB_PATH, data, stock)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"Import failed: {exc}") from exc
