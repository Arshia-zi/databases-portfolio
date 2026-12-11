"""Smart Warehouse: application validation and SQLAlchemy schema verification."""
from datetime import datetime
from pathlib import Path
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, AfterValidator, BeforeValidator, ValidationError, model_validator
from sqlalchemy import MetaData, Table, create_engine, event, inspect
from sqlalchemy.engine import URL

# 1. Shared data types
def parse_integer(value):
    # CSV values are strings; accept integer strings, not floats or booleans.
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


def check_timestamp(value: str) -> str:
    parsed = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    if parsed.isoformat(sep=" ", timespec="seconds") != value:
        raise ValueError("Use YYYY-MM-DD HH:MM:SS (UTC)")
    return value


DateText = Annotated[str, AfterValidator(check_date)]
TimestampText = Annotated[str, AfterValidator(check_timestamp)]


class Row(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# 2. Pydantic models for the nine tables
class Category(Row):
    category_id: PositiveInt
    category_name: NonEmptyText
    description: str | None = None


class Product(Row):
    product_id: PositiveInt
    sku: NonEmptyText
    product_name: NonEmptyText
    category_id: PositiveInt
    brand: NonEmptyText
    price_cents: NonNegativeInt
    weight_grams: PositiveInt
    reorder_level: NonNegativeInt = 10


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
    order_date: DateText
    status: Literal["PENDING", "PICKING", "PACKED", "SHIPPED", "CANCELLED", "RETURNED"] = "PENDING"


class OrderItem(Row):
    order_item_id: PositiveInt
    order_id: PositiveInt
    product_id: PositiveInt
    quantity: PositiveInt
    unit_price_cents: NonNegativeInt


class Document(Row):
    document_id: PositiveInt
    product_id: PositiveInt
    document_name: NonEmptyText
    document_type: Literal["Manual", "Technical Specification", "Safety Instruction",
                           "Storage Instruction", "Warranty"]
    file_path: NonEmptyText
    uploaded_by: PositiveInt
    uploaded_at: TimestampText


class Movement(Row):
    movement_id: PositiveInt
    product_id: PositiveInt
    employee_id: PositiveInt
    from_location_id: PositiveInt | None = None
    to_location_id: PositiveInt | None = None
    quantity: PositiveInt
    movement_type: Literal["RECEIVE", "TRANSFER", "PICK", "SHIP", "RETURN"]
    movement_date: TimestampText
    order_item_id: PositiveInt | None = None
    reference_code: NonEmptyText

    @model_validator(mode="after")
    def check_movement(self):
        source, target = self.from_location_id, self.to_location_id
        kind = self.movement_type
        if kind in ("RECEIVE", "RETURN"):
            valid = source is None and target is not None
        elif kind in ("TRANSFER", "PICK"):
            valid = source is not None and target is not None and source != target
        else:  # SHIP
            valid = source is not None and target is None
        if not valid:
            raise ValueError("Invalid source or destination for movement type")
        if kind in ("PICK", "SHIP", "RETURN") and self.order_item_id is None:
            raise ValueError("This movement must reference an order item")
        return self


# 3. Match CSV table names to their validation models (dependency order)
MODELS = {
    "categories": Category,
    "products": Product,
    "locations": Location,
    "employees": Employee,
    "customers": Customer,
    "orders": Order,
    "order_items": OrderItem,
    "documents": Document,
    "movements": Movement,
}

EXPECTED_FKS = {
    "products": {("category_id", "categories", "category_id")},
    "locations": {("allowed_category_id", "categories", "category_id")},
    "orders": {("customer_id", "customers", "customer_id"),
               ("assigned_employee_id", "employees", "employee_id")},
    "order_items": {("order_id", "orders", "order_id"),
                    ("product_id", "products", "product_id")},
    "documents": {("product_id", "products", "product_id"),
                  ("uploaded_by", "employees", "employee_id")},
    "movements": {("product_id", "products", "product_id"),
                  ("employee_id", "employees", "employee_id"),
                  ("from_location_id", "locations", "location_id"),
                  ("to_location_id", "locations", "location_id"),
                  ("order_item_id", "order_items", "order_item_id")},
}

# 4. SQLAlchemy table representations of the existing SQL schema.
# schema.sql remains the source of truth; reflection avoids duplicate DDL.
DB_PATH = Path(__file__).resolve().parents[1] / "database" / "warehouse.db"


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
    if set(inspector.get_table_names()) != set(MODELS):
        raise AssertionError("Unexpected database tables")
    if "inventory" not in inspector.get_view_names():
        raise AssertionError("Inventory view is missing")
    for name, model in MODELS.items():
        table = Table(name, metadata, autoload_with=engine)
        if set(table.columns.keys()) != set(model.model_fields):
            raise AssertionError(f"Column mismatch: {name}")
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
    print("Schema check passed: 9 tables, 13 foreign keys and inventory view.")
    return metadata


# 5. Small validation tests (no test rows are written to the database)
def expect_rejection(model, values, label):
    try:
        model.model_validate(values)
    except ValidationError:
        print(f"Rejected: {label}")
    else:
        raise AssertionError(f"Invalid data accepted: {label}")


def self_test():
    product = dict(product_id=101, sku="GPU-001", product_name="Graphics card",
                   category_id=1, brand="Example", price_cents=59900,
                   weight_grams=1500)
    Product.model_validate(product)
    print("Accepted: valid product")
    expect_rejection(Product, {**product, "price_cents": -500}, "negative price")
    expect_rejection(Product, {**product, "weight_grams": 1.5}, "fractional weight")

    movement = dict(movement_id=1, product_id=101, employee_id=301,
                    from_location_id=201, to_location_id=202, quantity=10,
                    movement_type="TRANSFER", movement_date="2026-12-01 10:30:00",
                    reference_code="MOV-00001")
    Movement.model_validate(movement)
    print("Accepted: valid transfer")
    expect_rejection(Movement, {**movement, "quantity": -5}, "negative quantity")
    expect_rejection(Movement, {**movement, "to_location_id": 201}, "same location")
    expect_rejection(Movement, {**movement, "movement_date": "2026-02-30 10:30:00"},
                     "invalid date")
    expect_rejection(Movement, {**movement, "movement_type": "PICK"}, "missing order item")


if __name__ == "__main__":
    self_test()
    engine = make_engine()
    try:
        verify_schema(engine)
    finally:
        engine.dispose()
    print("All contract tests passed!")
