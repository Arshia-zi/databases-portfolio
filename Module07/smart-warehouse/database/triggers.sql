-- ======================================================================
-- Smart Warehouse v2 - Part 3: Preventing mistakes (SQLite triggers)
-- Apply after schema.sql:  sqlite3 warehouse_v2.db < triggers.sql
--
-- schema.sql already blocks simple mistakes with CHECK / FOREIGN KEY
-- constraints (negative stock, non-integer stock, unknown location ...).
-- These triggers add the rules that need data from OTHER rows or tables:
--   1. a product may only be stored in a location that allows its category
--   2. a location may never hold more units than its capacity
--   3. a location cannot be shrunk / re-assigned under stock already in it
--   4. an order may only be assigned to an active employee
--   5. order status may only follow the allowed workflow, and an order needs
--      an assigned employee before picking starts
--   6. a shipment may not exceed the stock in the warehouse
--   7. stock is deducted exactly once on shipping, restored exactly once on
--      return; shipped / returned / cancelled orders cannot be edited
-- Order triggers fire on UPDATE of status only, never on INSERT, so importing
-- the historical order snapshot (ingest.py) does not touch stock (contract 10).
-- SQLite's RAISE() only accepts a fixed message, so each message names the
-- broken rule; the failing statement itself shows which row was involved.
-- ======================================================================

DROP TRIGGER IF EXISTS trg_products_check_insert;
DROP TRIGGER IF EXISTS trg_products_check_update;
DROP TRIGGER IF EXISTS trg_locations_check_update;
DROP TRIGGER IF EXISTS trg_orders_active_employee_insert;
DROP TRIGGER IF EXISTS trg_orders_active_employee_update;
DROP TRIGGER IF EXISTS trg_orders_status_workflow;
DROP TRIGGER IF EXISTS trg_orders_ship_deduct_stock;
DROP TRIGGER IF EXISTS trg_orders_return_restore_stock;
DROP TRIGGER IF EXISTS trg_orders_lock_closed;

-- ---------- 1 + 2: product placement (new product) --------------------
CREATE TRIGGER trg_products_check_insert
BEFORE INSERT ON products
BEGIN
    SELECT RAISE(ABORT,
        'Wrong storage section: this location does not accept products of this category.')
    WHERE EXISTS (SELECT 1 FROM locations l
                  WHERE l.location_id = NEW.location_id
                    AND l.allowed_category_id IS NOT NULL
                    AND l.allowed_category_id <> NEW.category_id);

    SELECT RAISE(ABORT,
        'Over capacity: this location does not have enough free space for that quantity.')
    WHERE (SELECT COALESCE(SUM(p.quantity), 0) FROM products p
           WHERE p.location_id = NEW.location_id) + NEW.quantity
          > (SELECT capacity_units FROM locations WHERE location_id = NEW.location_id);
END;

-- ---------- 1 + 2: product placement (move product / change stock) ----
CREATE TRIGGER trg_products_check_update
BEFORE UPDATE OF category_id, location_id, quantity ON products
BEGIN
    SELECT RAISE(ABORT,
        'Wrong storage section: this location does not accept products of this category.')
    WHERE EXISTS (SELECT 1 FROM locations l
                  WHERE l.location_id = NEW.location_id
                    AND l.allowed_category_id IS NOT NULL
                    AND l.allowed_category_id <> NEW.category_id);

    -- the product's own old row is excluded, so re-saving it is not double counted
    SELECT RAISE(ABORT,
        'Over capacity: this location does not have enough free space for that quantity.')
    WHERE (SELECT COALESCE(SUM(p.quantity), 0) FROM products p
           WHERE p.location_id = NEW.location_id
             AND p.product_id IS NOT NEW.product_id) + NEW.quantity
          > (SELECT capacity_units FROM locations WHERE location_id = NEW.location_id);
END;

-- ---------- 3: changing a location underneath existing stock ----------
CREATE TRIGGER trg_locations_check_update
BEFORE UPDATE OF capacity_units, allowed_category_id ON locations
BEGIN
    SELECT RAISE(ABORT,
        'Cannot shrink location: it currently holds more units than the new capacity.')
    WHERE (SELECT COALESCE(SUM(quantity), 0) FROM products
           WHERE location_id = NEW.location_id) > NEW.capacity_units;

    SELECT RAISE(ABORT,
        'Cannot change allowed category: the location still holds products of other categories.')
    WHERE NEW.allowed_category_id IS NOT NULL
      AND EXISTS (SELECT 1 FROM products
                  WHERE location_id = NEW.location_id
                    AND category_id <> NEW.allowed_category_id);
END;

-- ---------- 4: only active employees can be assigned orders ----------
CREATE TRIGGER trg_orders_active_employee_insert
BEFORE INSERT ON orders
WHEN NEW.assigned_employee_id IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'Inactive employee: orders can only be assigned to active employees.')
    WHERE (SELECT is_active FROM employees
           WHERE employee_id = NEW.assigned_employee_id) = 0;
END;

CREATE TRIGGER trg_orders_active_employee_update
BEFORE UPDATE OF assigned_employee_id ON orders
WHEN NEW.assigned_employee_id IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'Inactive employee: orders can only be assigned to active employees.')
    WHERE (SELECT is_active FROM employees
           WHERE employee_id = NEW.assigned_employee_id) = 0;
END;

-- ---------- 5 + 6: status workflow and stock check on shipping --------
CREATE TRIGGER trg_orders_status_workflow
BEFORE UPDATE OF status ON orders
WHEN NEW.status <> OLD.status
BEGIN
    SELECT RAISE(ABORT,
        'Invalid status change: allowed flow is PENDING > PICKING > PACKED > SHIPPED, cancel before shipping, return after shipping.')
    WHERE NOT (
           (OLD.status = 'PENDING' AND NEW.status IN ('PICKING', 'CANCELLED'))
        OR (OLD.status = 'PICKING' AND NEW.status IN ('PACKED',  'CANCELLED'))
        OR (OLD.status = 'PACKED'  AND NEW.status IN ('SHIPPED', 'CANCELLED'))
        OR (OLD.status = 'SHIPPED' AND NEW.status = 'RETURNED'));

    SELECT RAISE(ABORT,
        'No employee assigned: assign an active employee before picking starts.')
    WHERE NEW.status = 'PICKING' AND NEW.assigned_employee_id IS NULL;

    SELECT RAISE(ABORT,
        'Not enough stock: the shipment is larger than the units currently in stock.')
    WHERE NEW.status = 'SHIPPED'
      AND (SELECT quantity FROM products WHERE product_id = NEW.product_id) < NEW.quantity;
END;

-- ---------- 7: stock moves exactly once ------------------------------
-- (OLD.status <> NEW.status is guaranteed by the WHEN clause, so saving
--  an already SHIPPED order again can never deduct twice)
CREATE TRIGGER trg_orders_ship_deduct_stock
AFTER UPDATE OF status ON orders
WHEN NEW.status = 'SHIPPED' AND OLD.status <> 'SHIPPED'
BEGIN
    UPDATE products SET quantity = quantity - NEW.quantity
    WHERE product_id = NEW.product_id;
END;

CREATE TRIGGER trg_orders_return_restore_stock
AFTER UPDATE OF status ON orders
WHEN NEW.status = 'RETURNED' AND OLD.status = 'SHIPPED'
BEGIN
    UPDATE products SET quantity = quantity + NEW.quantity
    WHERE product_id = NEW.product_id;
END;

-- A closed order must not change product or quantity, otherwise the stock
-- that was deducted / restored would no longer match the order.
CREATE TRIGGER trg_orders_lock_closed
BEFORE UPDATE OF product_id, quantity ON orders
WHEN OLD.status IN ('SHIPPED', 'RETURNED', 'CANCELLED')
 AND (NEW.product_id <> OLD.product_id OR NEW.quantity <> OLD.quantity)
BEGIN
    SELECT RAISE(ABORT,
        'Order is closed: product and quantity cannot be changed after shipping, return or cancellation.');
END;
