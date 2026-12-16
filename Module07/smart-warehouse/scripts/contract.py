"""Smart Warehouse: CSV row validation and SQLite schema verification."""
from datetime import datetime
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
from typing import Annotated, Literal

from pydantic import (
    BaseModel, ConfigDict, Field, AfterValidator, BeforeValidator,
    ValidationError, model_validator,
)
from sqlalchemy import MetaData, Table, create_engine, event, inspect
from sqlalchemy.engine import URL

# ======================================
# 1. Shared data types
# ======================================

def parse_integer(value):
    # CSV values are strings. Do not silently accept floats or booleans.
    if type(value) is int:
        return value
    if isinstance(value, str) and re.fullmatch(r"[+-]?[0-9]+", value.strip()):
        return int(value)
    raise ValueError("Expected a whole integer")


PositiveInt = Annotated[int, BeforeValidator(parse_integer), Field(gt=0)]
NonNegativeInt = Annotated[int, BeforeValidator(parse_integer), Field(ge=0)]
NonEmptyText = Annotated[str, Field(min_length=1)]


def check_date(value: str) -> str:
    if datetime.strptime(value, "%Y-%m-%d").date().isoformat() != value:
        raise ValueError("Use YYYY-MM-DD")
    return value


def check_file_path(value: str) -> str:
    # Use portable, project-relative paths; check file existence during ingestion.
    path = PurePosixPath(value)
    if (path.is_absolute() or PureWindowsPath(value).drive
            or "\\" in value or ".." in path.parts or path == PurePosixPath(".")
            or "\x00" in value):
        raise ValueError("Use a relative project file path with forward slashes")
    return value


DateText = Annotated[str, AfterValidator(check_date)]
FilePathText = Annotated[NonEmptyText, AfterValidator(check_file_path)]


class Row(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# ======================================
# 2. Pydantic models for the six CSV source tables
# ======================================

class Category(Row):
    category_id: PositiveInt
    category_name: NonEmptyText
    description: str | None = None


class Location(Row):
    location_id: PositiveInt
    location_code: NonEmptyText
    section: NonEmptyText | None = None
    rack: PositiveInt | None = None
    level: PositiveInt | None = None
    bin: PositiveInt | None = None
    allowed_category_id: PositiveInt | None = None
    capacity_units: PositiveInt
    location_type: Literal["STORAGE", "PACKING"]

    @model_validator(mode="after")
    def check_address(self):
        if self.location_type == "STORAGE":
            if None in (self.section, self.rack, self.level, self.bin,
                        self.allowed_category_id):
                raise ValueError("Storage needs a complete address and category")
            expected = f"{self.section}-{self.rack:02d}-{self.level:02d}-{self.bin:02d}"
            if self.location_code != expected:
                raise ValueError("Location code does not match its address")
        return self


class Product(Row):
    product_id: PositiveInt
    sku: NonEmptyText
    product_name: NonEmptyText
    category_id: PositiveInt
    brand: NonEmptyText
    price_cents: NonNegativeInt
    weight_grams: PositiveInt
    reorder_level: NonNegativeInt = 10
    location_id: PositiveInt
    quantity: NonNegativeInt = 0
    file_path: FilePathText | None = None


class Employee(Row):
    employee_id: PositiveInt
    first_name: NonEmptyText
    last_name: NonEmptyText
    role: Literal["Manager", "Warehouse Worker", "Order Picker", "Goods-in Clerk"]
    hire_date: DateText
    is_active: Annotated[int, BeforeValidator(parse_integer), Field(ge=0, le=1)] = 1


class Customer(Row):
    customer_id: PositiveInt
    customer_name: NonEmptyText
    email: NonEmptyText
    city: NonEmptyText
    country: NonEmptyText


class Order(Row):
    order_id: PositiveInt
    customer_id: PositiveInt
    assigned_employee_id: PositiveInt | None = None
    product_id: PositiveInt
    quantity: PositiveInt
    unit_price_cents: NonNegativeInt
    order_date: DateText
    status: Literal["PENDING", "PICKING", "PACKED", "SHIPPED", "CANCELLED", "RETURNED"] = "PENDING"


# ======================================
# 3. Table mapping and foreign keys
# ======================================
# Dependency order: parent rows must be imported before child rows.
# MODELS contains only the initial CSV snapshot; movements is generated at runtime.
MODELS = {
    "categories": Category,
    "locations": Location,
    "products": Product,
    "employees": Employee,
    "customers": Customer,
    "orders": Order,
}

# Schema verification includes the runtime table, without adding it to ingestion.
EXPECTED_COLUMNS = {name: tuple(model.model_fields) for name, model in MODELS.items()}
EXPECTED_COLUMNS["movements"] = (
    "movement_id", "product_id", "employee_id", "movement_type",
    "from_location_id", "to_location_id", "quantity", "order_id", "movement_date",
)

EXPECTED_FKS = {
    "locations": {("allowed_category_id", "categories", "category_id")},
    "products": {("category_id", "categories", "category_id"),
                 ("location_id", "locations", "location_id")},
    "orders": {("customer_id", "customers", "customer_id"),
               ("assigned_employee_id", "employees", "employee_id"),
               ("product_id", "products", "product_id")},
    "movements": {("product_id", "products", "product_id"),
                  ("employee_id", "employees", "employee_id"),
                  ("from_location_id", "locations", "location_id"),
                  ("to_location_id", "locations", "location_id"),
                  ("order_id", "orders", "order_id")},
}

# ======================================
# 4. SQLAlchemy schema verification
# ======================================
# Reflect the SQL schema instead of defining it twice.
DB_PATH = Path(__file__).resolve().parents[1] / "database" / "warehouse_v2.db"


def make_engine(db_path=DB_PATH):
    db_path = Path(db_path)
    if not db_path.is_file():
        raise FileNotFoundError(f"Database not found: {db_path}")
    engine = create_engine(URL.create("sqlite", database=str(db_path)))

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys = ON")

    return engine


def verify_schema(engine):
    metadata = MetaData()
    inspector = inspect(engine)
    actual_tables = set(inspector.get_table_names())
    expected_tables = set(EXPECTED_COLUMNS)
    if actual_tables != expected_tables:
        raise AssertionError(
            f"Database table mismatch: missing={sorted(expected_tables - actual_tables)}, "
            f"unexpected={sorted(actual_tables - expected_tables)}"
        )
    if "inventory" not in inspector.get_view_names():
        raise AssertionError("Inventory view is missing")
    if {c["name"] for c in inspector.get_columns("inventory")} != {
        "product_id", "location_id", "quantity"
    }:
        raise AssertionError("Inventory view column mismatch")

    for name, columns in EXPECTED_COLUMNS.items():
        table = Table(name, metadata, autoload_with=engine)
        if set(table.columns.keys()) != set(columns):
            raise AssertionError(f"Column mismatch: {name}")
        if list(table.primary_key.columns.keys()) != [columns[0]]:
            raise AssertionError(f"Primary key mismatch: {name}")
        actual_fks = {
            (fk.parent.name, fk.column.table.name, fk.column.name)
            for fk in table.foreign_keys
        }
        if actual_fks != EXPECTED_FKS.get(name, set()):
            raise AssertionError(f"Foreign key mismatch: {name}")

    with engine.connect() as connection:
        if connection.exec_driver_sql("PRAGMA foreign_keys").scalar() != 1:
            raise AssertionError("Foreign keys are disabled")
        if connection.exec_driver_sql("PRAGMA foreign_key_check").fetchall():
            raise AssertionError("Foreign key violations found")
    fk_count = sum(len(keys) for keys in EXPECTED_FKS.values())
    print(f"Schema check passed: {len(EXPECTED_COLUMNS)} tables, "
          f"{fk_count} foreign keys and inventory view.")
    return metadata


# ======================================
# 5. Validation tests (no database writes)
# ======================================

def expect_rejection(model, values, label):
    try:
        model.model_validate(values)
    except ValidationError:
        print(f"Rejected: {label}")
    else:
        raise AssertionError(f"Invalid data accepted: {label}")


def self_test():
    category = dict(category_id=1, category_name="Computer Components")
    location = dict(location_id=201, location_code="A-01-01-01", section="A",
                    rack=1, level=1, bin=1, allowed_category_id=1,
                    capacity_units=100, location_type="STORAGE")
    product = dict(product_id=101, sku="GPU-001", product_name="Graphics card",
                   category_id=1, brand="Example", price_cents=59900,
                   weight_grams=1500, location_id=201, quantity=50,
                   file_path="documents/generated/GPU-001.txt")
    employee = dict(employee_id=301, first_name="Alex", last_name="Example",
                    role="Manager", hire_date="2024-06-15")
    customer = dict(customer_id=501, customer_name="Example Customer",
                    email="customer@example.com", city="Bielefeld", country="Germany")
    order = dict(order_id=601, customer_id=501, assigned_employee_id=301,
                 product_id=101, quantity=3, unit_price_cents=59900,
                 order_date="2026-12-01", status="PENDING")

    for model, values, label in [
        (Category, category, "category"), (Location, location, "location"),
        (Product, product, "product"), (Employee, employee, "employee"),
        (Customer, customer, "customer"), (Order, order, "order"),
    ]:
        model.model_validate(values)
        print(f"Accepted: valid {label}")

    Product.model_validate({**product, "quantity": "0", "file_path": None})
    print("Accepted: zero stock and optional documentation")
    Order.model_validate({**order, "assigned_employee_id": None})
    print("Accepted: unassigned order")

    expect_rejection(Product, {**product, "price_cents": -500}, "negative price")
    expect_rejection(Product, {**product, "weight_grams": 1.5}, "fractional weight")
    expect_rejection(Product, {**product, "quantity": -5}, "negative stock")
    expect_rejection(Product, {**product, "quantity": "2.5"}, "fractional stock")
    expect_rejection(Product, {**product, "location_id": None}, "missing product location")
    expect_rejection(Product, {**product, "file_path": "../manual.txt"}, "invalid documentation path")
    expect_rejection(Location, {**location, "location_code": "B-01-01-01"}, "incorrect location code")
    expect_rejection(Employee, {**employee, "is_active": 2}, "invalid employee flag")
    expect_rejection(Order, {**order, "quantity": 0}, "zero order quantity")
    expect_rejection(Order, {**order, "order_date": "2026-02-30"}, "invalid order date")
    expect_rejection(Order, {**order, "status": "UNKNOWN"}, "invalid order status")


if __name__ == "__main__":
    self_test()
    engine = make_engine()
    try:
        verify_schema(engine)
    finally:
        engine.dispose()
    print("All contract tests passed!")
