"""Smart Warehouse v2 — guided operations and explicit packed-stock reconciliation."""
import sqlite3
import re
import time
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "database" / "warehouse_v2.db"
SCRIPTS = ROOT / "scripts"
TABLES = ("categories", "locations", "products", "employees", "customers",
          "orders", "movements", "inventory")
SUCCESS = {
    "inbound.py": ("Inbound successful.",),
    "move.py": ("Movement successful.", "Packing successful."),
    "outbound.py": ("Outbound successful.",),
}
TESTS = ("test_injection.py", "index_benchmark.py")
CAPACITY_QUERY = "SELECT COALESCE(SUM(quantity), 0) FROM products WHERE location_id = ?"


def stock():
    return read("""
        SELECT p.product_id, p.sku, p.product_name, p.category_id, p.quantity,
               p.location_id, l.location_code, l.location_type
        FROM products p JOIN locations l ON l.location_id = p.location_id
        ORDER BY p.sku
    """)


def locations_with_capacity():
    return read("""
        SELECT l.location_id, l.location_code, l.location_type,
               l.allowed_category_id, l.capacity_units,
               COALESCE(SUM(p.quantity), 0) AS occupied,
               l.capacity_units - COALESCE(SUM(p.quantity), 0) AS free_units
        FROM locations l LEFT JOIN products p ON p.location_id = l.location_id
        GROUP BY l.location_id ORDER BY l.location_code
    """)


def product_orders(product_id):
    return read("""
        SELECT order_id, quantity, status, assigned_employee_id
        FROM orders WHERE product_id = ? ORDER BY order_id
    """, (int(product_id),))


def packed_orders():
    return read("""
        SELECT o.order_id, p.product_id, p.sku, o.quantity AS order_quantity,
               p.quantity AS stock_quantity, p.location_id, l.location_code,
               l.location_type
        FROM orders o JOIN products p ON p.product_id = o.product_id
        JOIN locations l ON l.location_id = p.location_id
        WHERE o.status = 'PACKED' ORDER BY o.order_id
    """)


def destination_checks(product, locations, kind, requested_qty=0, has_packed=False):
    """Return every destination and its eligibility, without writing anything."""
    result = locations.copy()
    reasons = []
    for loc in result.itertuples():
        same = int(loc.location_id) == int(product["location_id"])
        allowed = loc.allowed_category_id
        reason = ""
        if pd.notna(allowed) and int(allowed) != int(product["category_id"]):
            reason = "Wrong category"
        elif kind == "INBOUND":
            if loc.location_type != "STORAGE":
                reason = "Inbound requires STORAGE"
            elif int(product["quantity"]) > 0 and not same:
                reason = "SKU already has stock elsewhere"
            elif int(requested_qty) > int(loc.free_units):
                reason = "Insufficient capacity"
        elif kind == "RECOVERY":
            if loc.location_type != "PACKING" or same:
                reason = "Select a different PACKING location"
            elif int(product["quantity"]) <= 0:
                reason = "No stock to move"
            elif int(product["quantity"]) > int(loc.free_units):
                reason = "Insufficient capacity"
        elif kind in ("MOVE", "MOVE_PACK", "MOVE_STORAGE"):
            if kind == "MOVE_PACK" and loc.location_type != "PACKING":
                reason = "Packing requires PACKING"
            elif kind == "MOVE_STORAGE" and loc.location_type != "STORAGE":
                reason = "Relocation requires STORAGE"
            elif int(product["quantity"]) <= 0:
                reason = "No stock to move"
            elif has_packed:
                reason = "Existing PACKED order must be resolved first"
            elif same and loc.location_type != "PACKING":
                reason = "Already at this location"
            elif (0 if same else int(product["quantity"])) > int(loc.free_units):
                reason = "Insufficient capacity"
            elif loc.location_type not in ("STORAGE", "PACKING"):
                reason = "Unsupported destination type"
        reasons.append(reason or "Available")
    result["eligibility"] = reasons
    return result


def recover_packed_stock(employee_id, sku, destination):
    """Explicit physical move for legacy PACKED orders whose stock is in STORAGE.

    This is not a status reset. Re-check all conditions under the write lock,
    move the entire SKU, and record one real MOVE; leave order status unchanged.
    """
    lines = []
    try:
        with closing(sqlite3.connect(DB_PATH.as_uri() + "?mode=rw", uri=True)) as con:
            con.row_factory = sqlite3.Row
            con.execute("PRAGMA foreign_keys = ON")
            try:
                started = time.perf_counter()
                con.execute("BEGIN IMMEDIATE")
                if con.execute("SELECT 1 FROM employees WHERE employee_id=? AND is_active=1", (int(employee_id),)).fetchone() is None:
                    raise ValueError("Invalid employee.")
                product = con.execute("""
                    SELECT p.product_id, p.category_id, p.quantity, p.location_id, l.location_type
                    FROM products p JOIN locations l ON p.location_id=l.location_id
                    WHERE p.sku=?
                """, (sku,)).fetchone()
                if product is None or product["location_type"] != "STORAGE" or product["quantity"] <= 0:
                    raise ValueError("Recovery requires positive stock in STORAGE.")
                orders = con.execute("SELECT order_id, quantity FROM orders WHERE product_id=? AND status='PACKED' ORDER BY order_id", (product["product_id"],)).fetchall()
                if not orders:
                    raise ValueError("No PACKED orders to reconcile.")
                if sum(o["quantity"] for o in orders) > product["quantity"]:
                    raise ValueError("Stock is insufficient for all existing PACKED orders. Replenish stock first.")
                target = con.execute("SELECT location_id, location_type, capacity_units, allowed_category_id FROM locations WHERE location_code=?", (destination,)).fetchone()
                if target is None or target["location_type"] != "PACKING" or target["location_id"] == product["location_id"]:
                    raise ValueError("Select a different PACKING location.")
                if target["allowed_category_id"] is not None and target["allowed_category_id"] != product["category_id"]:
                    raise ValueError("Wrong category.")
                params = (target["location_id"],)
                lines.append("Query plan:")
                lines.extend(row[3] for row in con.execute("EXPLAIN QUERY PLAN " + CAPACITY_QUERY, params))
                start = time.perf_counter()
                occupied = con.execute(CAPACITY_QUERY, params).fetchone()[0]
                lines.append(f"Query time: {(time.perf_counter()-start)*1000:.6f} ms")
                capacity = target["capacity_units"]
                lines.extend([f"Capacity: {capacity}", f"Occupied: {occupied}", f"Available: {capacity-occupied}"])
                if product["quantity"] > capacity - occupied:
                    raise ValueError("Not enough space.")
                cur = con.execute("UPDATE products SET location_id=? WHERE product_id=?", (target["location_id"], product["product_id"]))
                if cur.rowcount != 1:
                    raise ValueError("Movement failed.")
                order_ref = orders[0]["order_id"] if len(orders) == 1 else None
                con.execute("""INSERT INTO movements (product_id, employee_id, movement_type,
                    from_location_id, to_location_id, quantity, order_id)
                    VALUES (?, ?, 'MOVE', ?, ?, ?, ?)""", (product["product_id"], int(employee_id), product["location_id"], target["location_id"], product["quantity"], order_ref))
                con.commit()
                lines.extend(["Movement successful. Existing PACKED orders reconciled.", f"Product: {sku}", f"Stock quantity: {product['quantity']}", f"From location: {product['location_id']}", f"To location: {target['location_id']}", "Orders still PACKED: " + ", ".join(str(o["order_id"]) for o in orders), f"Total transaction time: {(time.perf_counter()-started)*1000:.6f} ms"])
                return True, "\n".join(lines)
            except (ValueError, sqlite3.Error) as exc:
                con.rollback()
                return False, "\n".join(lines + [f"Operation rejected: {exc}"])
    except sqlite3.Error as exc:
        return False, f"Operation rejected: {exc}"



def read(sql, params=()):
    """All dashboard reads use a read-only connection."""
    with closing(sqlite3.connect(DB_PATH.as_uri() + "?mode=ro", uri=True)) as con:
        return pd.read_sql_query(sql, con, params=params)


def run_script(name, values=()):
    """Send the same inputs as the terminal, without invoking a shell."""
    if name not in SUCCESS and name not in TESTS:
        raise ValueError("Unknown script.")
    path = SCRIPTS / name
    if not path.is_file():
        return False, f"Missing file: scripts/{name}"
    values = tuple(str(v) for v in values)
    if any("\n" in v or "\r" in v for v in values):
        return False, "Input must not contain line breaks."
    try:
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(path)], cwd=ROOT,
            input="\n".join(values) + "\n" if values else "",
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60, check=False,
        )
    except subprocess.TimeoutExpired:
        return False, "Script timed out. Check the database before retrying; the outcome is uncertain."
    except OSError as exc:
        return False, str(exc)
    output = result.stdout + ("\n" + result.stderr if result.stderr else "")
    # The existing scripts catch errors and may return exit code zero.
    if name in SUCCESS:
        ok = (result.returncode == 0 and not result.stderr.strip()
              and any(marker in result.stdout for marker in SUCCESS[name])
              and "Operation rejected:" not in result.stdout
              and "Error:" not in result.stdout)
    else:
        ok = result.returncode == 0 and not result.stderr.strip()
    return ok, output.strip()


def cleaned_output(output):
    prompts = ("Employee ID:", "Product SKU:", "Quantity:", "Destination:",
               "Order ID:", "Confirm physical packing (y/n):")
    result = []
    for line in output.splitlines():
        if line.startswith("Employee ID:"):
            for prompt in prompts:
                if line.startswith(prompt):
                    line = line[len(prompt):].lstrip()
        if line.strip():
            result.append(line)
    return "\n".join(result)


def show_result(key):
    if key not in st.session_state:
        return
    ok, output = st.session_state[key]
    output = cleaned_output(output)
    if ok:
        st.success("Operation / test completed successfully.")
    else:
        reason = re.search(r"(?:Operation rejected:|Error:)\s*([^\n]+)", output)
        st.error(reason.group(1) if reason else output or "Script did not report success.")
    query = re.search(r"^Query time:\s*([0-9.eE+-]+) ms", output, re.M)
    transaction = re.search(r"^Total transaction time:\s*([0-9.eE+-]+) ms", output, re.M)
    if query or transaction:
        cols = st.columns(2)
        if query:
            cols[0].metric("Query execution", f"{float(query.group(1)):.6f} ms")
        if transaction:
            cols[1].metric("Transaction", f"{float(transaction.group(1)):.4f} ms")
        plans = re.findall(r"^(?:SEARCH|SCAN) .+$", output, re.M)
        if plans:
            st.caption("EXPLAIN QUERY PLAN")
            st.code("\n".join(plans), language="text")
        with st.expander("Complete operation details", expanded=not ok):
            st.code(output, language="text")
    else:
        st.code(output, language="text")
    if st.button("Clear result", key=f"clear_{key}"):
        del st.session_state[key]
        st.rerun()


def history():
    return read("""
        SELECT m.movement_id, p.sku, m.employee_id, m.movement_type,
               src.location_code AS from_location, dst.location_code AS to_location,
               m.quantity, m.order_id, m.movement_date
        FROM movements AS m
        JOIN products AS p ON p.product_id = m.product_id
        LEFT JOIN locations AS src ON src.location_id = m.from_location_id
        LEFT JOIN locations AS dst ON dst.location_id = m.to_location_id
        ORDER BY m.movement_id DESC
    """)


def dashboard():
    st.header("Warehouse dashboard")
    cols = st.columns(4)
    for col, table, label in zip(cols, ("products", "locations", "orders", "movements"),
                                 ("Products", "Locations", "Orders", "Movements")):
        col.metric(label, int(read(f"SELECT COUNT(*) AS n FROM {table}").iloc[0, 0]))
    packed = packed_orders()
    problems = packed[(packed.location_type != "PACKING") | (packed.order_quantity > packed.stock_quantity)]
    if not problems.empty:
        st.warning(f"{len(problems)} PACKED order(s) have a stock or location issue. Open Operations → MOVE or OUTBOUND to review.")
        with st.expander("View affected orders"):
            st.dataframe(problems[["order_id", "sku", "order_quantity", "stock_quantity", "location_code", "location_type"]], hide_index=True)
    st.subheader("Current inventory")
    st.dataframe(read("""
        SELECT p.sku, p.product_name, p.quantity, l.location_code, l.location_type
        FROM products AS p JOIN locations AS l ON p.location_id = l.location_id
        ORDER BY p.sku
    """), hide_index=True)
    st.subheader("Order status")
    statuses = read("SELECT status, COUNT(*) AS orders FROM orders GROUP BY status")
    st.bar_chart(statuses.set_index("status"))
    st.subheader("Recent movements")
    st.dataframe(history().head(10), hide_index=True)


def choose_destination(product, kind, qty=0, has_packed=False):
    choices = destination_checks(product, locations_with_capacity(), kind, qty, has_packed)
    valid = choices[choices.eligibility == "Available"]
    with st.expander("All locations and eligibility", expanded=valid.empty):
        st.dataframe(choices[["location_code", "location_type", "capacity_units", "occupied", "free_units", "eligibility"]], hide_index=True)
    if valid.empty:
        st.warning("No eligible destination. See the reasons above.")
        return None
    labels = {r.location_code: f"{r.location_code} — {r.location_type} ({r.free_units} free)" for r in valid.itertuples()}
    destination = st.selectbox("Destination", list(labels), format_func=labels.get,
                              key=f"destination_{kind}_{product['sku']}")
    loc = valid[valid.location_code == destination].iloc[0]
    incoming = int(qty) if kind == "INBOUND" else (0 if int(loc.location_id) == int(product["location_id"]) else int(product["quantity"]))
    cols = st.columns(3)
    cols[0].metric("Capacity", int(loc.capacity_units))
    cols[1].metric("Occupied now", int(loc.occupied))
    cols[2].metric("Free after operation", int(loc.free_units) - incoming)
    if int(loc.capacity_units) > 0:
        st.progress(max(0.0, min(1.0, (int(loc.occupied) + incoming) / int(loc.capacity_units))), text="Projected occupancy")
    return loc


def submit_operation(key, script, values):
    st.session_state[key] = run_script(script, values)
    st.rerun()


def operations():
    st.header("Warehouse operations")
    st.caption("Live stock, eligible destinations and orders. All submitted operations change the local SQLite database.")
    kind = st.radio("Operation", ("INBOUND", "MOVE", "OUTBOUND"), horizontal=True)
    result_key = f"operation_result_{kind}"
    show_result(result_key)
    employees = read("SELECT employee_id, first_name, last_name FROM employees WHERE is_active = 1 ORDER BY employee_id")
    if employees.empty:
        st.warning("No active employees.")
        return
    employee_labels = {int(r.employee_id): f"{r.employee_id} — {r.first_name} {r.last_name}" for r in employees.itertuples()}
    employee = st.selectbox("Employee", list(employee_labels), format_func=employee_labels.get, key=f"employee_{kind}")
    if kind == "OUTBOUND":
        orders = packed_orders()
        if orders.empty:
            st.info("No PACKED orders. Use MOVE to a PACKING location and confirm packing first.")
            return
        orders["readiness"] = orders.apply(lambda r: "Move stock to PACKING in MOVE" if r.location_type != "PACKING" else ("Insufficient stock" if r.order_quantity > r.stock_quantity else "Ready to ship"), axis=1)
        st.subheader("Packed orders and shipping readiness")
        st.dataframe(orders[["order_id", "sku", "order_quantity", "stock_quantity", "location_code", "readiness"]], hide_index=True)
        ready = orders[orders.readiness == "Ready to ship"]
        if ready.empty:
            st.warning("No order can be shipped. Resolve the issues listed above in MOVE or INBOUND.")
            return
        labels = {int(r.order_id): f"{r.order_id} — {r.sku} ({r.order_quantity} units) · {r.location_code}" for r in ready.itertuples()}
        order = st.selectbox("Order to ship", list(labels), format_func=labels.get)
        selected = ready[ready.order_id == order].iloc[0]
        st.caption(f"Stock after shipping: {int(selected.stock_quantity - selected.order_quantity)} units. Order status will become SHIPPED.")
        if st.button("Execute OUTBOUND", type="primary"):
            submit_operation(result_key, "outbound.py", (employee, order))
    else:
        products = stock()
        if products.empty:
            st.warning("No products in the database.")
            return
        labels = {r.sku: f"{r.sku} — {r.product_name} ({r.quantity} units · {r.location_code})" for r in products.itertuples()}
        sku = st.selectbox("Product SKU", list(labels), format_func=labels.get, key=f"sku_{kind}")
        product = products[products.sku == sku].iloc[0]
        orders = product_orders(product.product_id)
        packed = orders[orders.status == "PACKED"]
        waiting = orders[orders.status.isin(("PENDING", "PICKING"))].copy()
        cols = st.columns(3)
        cols[0].metric("Current stock", int(product.quantity))
        cols[1].metric("Current location", product.location_code)
        cols[2].metric("PACKED orders", len(packed))
        st.caption(f"Location type: {product.location_type} · Product ID: {product.product_id} · Category ID: {product.category_id}")
        st.subheader("Orders for this product")
        if orders.empty:
            st.caption("No related orders.")
        else:
            st.dataframe(orders, hide_index=True)
        if kind == "INBOUND":
            qty = st.number_input("Quantity to receive", min_value=1, value=1, step=1, key=f"qty_{sku}")
            loc = choose_destination(product, kind, int(qty))
            if loc is not None:
                st.caption(f"Stock after inbound: {int(product.quantity) + int(qty)} units.")
                if st.button("Execute INBOUND", type="primary"):
                    submit_operation(result_key, "inbound.py", (employee, sku, int(qty), loc.location_code))
        elif not packed.empty:
            ids = ", ".join(str(v) for v in packed.order_id)
            total_packed = int(packed.quantity.sum())
            if product.location_type == "PACKING":
                st.warning(f"Orders {ids} are already PACKED. Ship them in OUTBOUND before moving the stock or packing another order.")
                if total_packed > int(product.quantity):
                    st.warning(f"Packed orders require {total_packed} units; only {int(product.quantity)} are available. Review stock and orders.")
            else:
                st.error(f"Data inconsistency: orders {ids} are PACKED, but {sku} is in {product.location_code} ({product.location_type}). Ordinary MOVE is blocked by move.py.")
                st.info("Recovery: physically verify the packed orders and transfer the entire SKU to a PACKING location. Existing order statuses will not be changed. One real MOVE is recorded.")
                if total_packed > int(product.quantity):
                    st.warning(f"Packed orders require {total_packed} units. Replenish the missing {total_packed-int(product.quantity)} units in INBOUND before recovery.")
                elif product.location_type == "STORAGE":
                    loc = choose_destination(product, "RECOVERY")
                    if loc is not None:
                        confirmed = st.checkbox("I verified the packed orders and physically moved this stock to the selected PACKING location.", key=f"recover_{sku}_{loc.location_code}")
                        if st.button("Reconcile packed stock", type="primary", disabled=not confirmed):
                            st.session_state[result_key] = recover_packed_stock(employee, sku, loc.location_code)
                            st.rerun()
        elif int(product.quantity) <= 0:
            st.warning("No stock to move. Receive stock through INBOUND first.")
        else:
            waiting["readiness"] = waiting.quantity.map(lambda q: "Ready to pack" if int(q) <= int(product.quantity) else "Insufficient stock")
            ready = waiting[waiting.readiness == "Ready to pack"]
            if not waiting.empty:
                st.caption("Orders awaiting packing")
                st.dataframe(waiting[["order_id", "quantity", "status", "readiness"]], hide_index=True)
            mode = st.radio("Move purpose", ("Storage relocation", "Move to packing / confirm packing"), horizontal=True, key=f"purpose_{sku}")
            wants_packing = mode == "Move to packing / confirm packing"
            if wants_packing and ready.empty:
                st.warning("No PENDING or PICKING order with sufficient stock for this SKU.")
            else:
                # Only display destinations of the chosen type as selectable.
                loc = choose_destination(product, "MOVE_PACK" if wants_packing else "MOVE_STORAGE", has_packed=False)
                if loc is not None:
                    if wants_packing:
                        order_labels = {int(r.order_id): f"{r.order_id} — {r.quantity} units ({r.status})" for r in ready.itertuples()}
                        order = st.selectbox("Order ID", list(order_labels), format_func=order_labels.get, key=f"pack_order_{sku}")
                        confirmed = st.checkbox("Confirm physical packing", key=f"confirm_{sku}_{loc.location_code}_{order}")
                        st.caption("The entire SKU stays together. The selected order will become PACKED; shipping is a separate OUTBOUND operation.")
                        if st.button("Execute MOVE / PACK", type="primary", disabled=not confirmed):
                            submit_operation(result_key, "move.py", (employee, sku, loc.location_code, order, "y"))
                    else:
                        if st.button("Execute MOVE", type="primary"):
                            submit_operation(result_key, "move.py", (employee, sku, loc.location_code))
        st.subheader("Movement history for this SKU")
        frame = history()
        st.dataframe(frame[frame.sku == sku].head(20), hide_index=True)
    with st.expander("All current stock and locations"):
        st.dataframe(stock()[["sku", "quantity", "location_code", "location_type"]], hide_index=True)


def explorer():
    st.header("Database explorer")
    available = set(read("SELECT name FROM sqlite_master WHERE type IN ('table', 'view')")["name"])
    table = st.selectbox("Table or view", [name for name in TABLES if name in available])
    # Only the fixed table allowlist may be used as an SQL identifier.
    frame = read(f'SELECT * FROM "{table}"')
    search = st.text_input("Search any column", key=f"search_{table}").strip()
    if search:
        mask = frame.astype(str).apply(lambda col: col.str.contains(search, case=False, regex=False)).any(axis=1)
        frame = frame[mask]
    st.caption(f"{len(frame)} rows")
    st.dataframe(frame, hide_index=True)


def movements():
    st.header("Movement history")
    frame = history()
    kind = st.selectbox("Movement type", ("ALL", "INBOUND", "MOVE", "OUTBOUND"))
    if kind != "ALL":
        frame = frame[frame.movement_type == kind]
    sku_search = st.text_input("Filter by SKU").strip()
    if sku_search:
        frame = frame[frame.sku.str.contains(sku_search, case=False, regex=False)]
    st.dataframe(frame, hide_index=True)
    raw = read("SELECT * FROM movements ORDER BY movement_id")
    st.download_button("Download complete movements.csv", raw.to_csv(index=False).encode("utf-8"),
                       file_name="movements.csv", mime="text/csv")


def performance():
    st.header("Performance and security")
    st.caption("Run the existing evidence scripts against the current database. Results are live, not hardcoded.")
    if st.button("Run SQL injection test"):
        st.session_state["injection_result"] = run_script("test_injection.py")
    show_result("injection_result")
    if st.button("Run index benchmark"):
        st.session_state["benchmark_result"] = run_script("index_benchmark.py")
    show_result("benchmark_result")
    st.caption("Benchmark timings can vary on a small dataset. A SEARCH plan confirms index use, not guaranteed speedup.")
    st.subheader("Current product-location indexes")
    st.dataframe(read("PRAGMA index_list('products')"), hide_index=True)


def main():
    st.set_page_config(page_title="Smart Warehouse", page_icon="📦", layout="wide")
    st.title("Smart Warehouse")
    st.caption("SQLite inventory and order management · Local demonstration · v2")
    if not DB_PATH.is_file():
        st.error(f"Database not found: {DB_PATH}")
        st.stop()
    page = st.sidebar.radio("Navigation", ("Dashboard", "Operations", "Database explorer", "Movement history", "Performance & security"))
    st.sidebar.caption("warehouse_v2.db")
    pages = {"Dashboard": dashboard, "Operations": operations, "Database explorer": explorer,
             "Movement history": movements, "Performance & security": performance}
    try:
        pages[page]()
    except (sqlite3.Error, pd.errors.DatabaseError, ValueError) as exc:
        st.error(f"Database or input error: {exc}")


if __name__ == "__main__":
    main()
