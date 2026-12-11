"""Smart Warehouse v2: generate six reproducible CSV files, without database writes."""
import argparse
import csv
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from contract import MODELS

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
SIZES = {
    "small": dict(products=30, locations=60, employees=5, customers=20, orders=50),
    "full": dict(products=500, locations=600, employees=40, customers=2000, orders=100000),
}
# Fictional product catalog: name, brand, base price in cents, weight in grams.
CATALOG = [
    ('Computer Components', 'Internal computer hardware', [('Graphics Card','NovaTech',49900,1400),('Processor','CorePeak',24900,100),('RAM Kit','ByteWorks',5900,120),('SSD','ByteWorks',7900,65),('Motherboard','NovaTech',14900,900)]),
    ('Peripherals', 'Input and audio devices', [('Mouse','ClickLab',2900,100),('Keyboard','ClickLab',5900,800),('Headset','WaveGear',6900,350),('Webcam','WaveGear',4500,150),('Game Controller','ClickLab',4900,250)]),
    ('Mobile Devices', 'Portable electronic devices', [('Smartphone','PocketLabs',39900,190),('Tablet','PocketLabs',29900,500),('E-reader','PocketLabs',12900,200),('Smartwatch','PulseTech',14900,50),('Rugged Phone','PulseTech',34900,300)]),
    ('Networking', 'Network equipment', [('Wi-Fi Router','NetForge',8900,600),('Network Switch','NetForge',6900,500),('Access Point','LinkWorks',10900,400),('Mesh Node','LinkWorks',9900,350),('Network Adapter','NetForge',1900,50)]),
    ('Accessories', 'Cables and power accessories', [('HDMI Cable','WireLab',1200,80),('USB-C Cable','WireLab',900,60),('USB Charger','VoltWorks',2500,120),('Power Bank','VoltWorks',3500,250),('USB Hub','WireLab',2900,100)]),
    ('Displays', 'Monitors and screens', [('24-inch Monitor','ViewCraft',12900,3500),('27-inch Monitor','ViewCraft',24900,4500),('32-inch Monitor','PixelWorks',34900,6000),('Portable Monitor','PixelWorks',15900,900),('Ultrawide Monitor','ViewCraft',44900,7500)]),
]
FIRST = ['Alex','Thomas','Sarah','Daniel','Laura','Mina','Lena','Jonas','Sam','Nora']
LAST = ['Mueller','Weber','Fischer','Wagner','Schmidt','Klein','Becker','Hoffmann','Wolf','Koch']
CITIES = ['Bielefeld','Berlin','Hamburg','Cologne','Dortmund','Hannover']
ROLES = ['Manager','Warehouse Worker','Order Picker','Goods-in Clerk']

STATUSES = ["PENDING", "PICKING", "PACKED", "SHIPPED", "CANCELLED", "RETURNED"]

# ======================================
# 1. Generate categories and locations
# ======================================
def generate(size_name):
    size = SIZES[size_name]
    rng = random.Random(SEED)
    rows = {name: [] for name in MODELS}
    for i, (name, description, _) in enumerate(CATALOG, 1):
        rows["categories"].append(dict(category_id=i, category_name=name,
                                      description=description))

    storage = defaultdict(list)
    free = {}
    per_category = (size["locations"] - 6) // 6
    for category in range(1, 7):
        section = chr(64 + category)
        for j in range(per_category):
            rack, level, bin_no = j // 9 + 1, (j % 9) // 3 + 1, j % 3 + 1
            lid = len(rows["locations"]) + 1
            capacity = 200 if category == 6 else 400
            rows["locations"].append(dict(location_id=lid,
                location_code=f"{section}-{rack:02d}-{level:02d}-{bin_no:02d}",
                section=section, rack=rack, level=level, bin=bin_no,
                allowed_category_id=category, capacity_units=capacity,
                location_type="STORAGE"))
            storage[category].append(lid)
            free[lid] = capacity
    for j in range(1, 7):
        rows["locations"].append(dict(location_id=len(rows["locations"]) + 1,
            location_code=f"PACK-{j:02d}", section=None, rack=None, level=None,
            bin=None, allowed_category_id=None, capacity_units=500,
            location_type="PACKING"))

    # ======================================
    # 2. Generate products and current stock
    # ======================================
    for i in range(size["products"]):
        category = i % 6 + 1
        variant = i // 6
        name, brand, price, weight = CATALOG[category - 1][2][variant % 5]
        # Prefer locations with free space; multiple SKUs may share a location.
        candidates = [lid for lid in storage[category] if free[lid] > 0]
        lid = rng.choice(candidates or storage[category])
        # Include occasional zero-stock products to test inventory queries.
        quantity = 0 if i % 13 == 0 else rng.randint(1, max(1, min(80, free[lid])))
        quantity = min(quantity, free[lid])
        free[lid] -= quantity
        sku = f"EL-{i + 1:04d}"
        rows["products"].append(dict(product_id=i + 1, sku=sku,
            product_name=f"{name} {brand} M{variant // 5 + 1:02d}",
            category_id=category, brand=brand, price_cents=price + (variant // 5)*300,
            weight_grams=weight + (variant // 5)*5, reorder_level=10,
            location_id=lid, quantity=quantity,
            file_path=f"documents/generated_v2/{sku}.txt"))

    # ======================================
    # 3. Generate fictional people and orders
    # ======================================
    for i in range(1, size["employees"] + 1):
        rows["employees"].append(dict(employee_id=i, first_name=rng.choice(FIRST),
            last_name=rng.choice(LAST), role=ROLES[(i-1)%4],
            hire_date="2025-01-15", is_active=1))
    for i in range(1, size["customers"] + 1):
        rows["customers"].append(dict(customer_id=i,
            customer_name=f"{rng.choice(FIRST)} {rng.choice(LAST)}",
            email=f"customer{i:05d}@example.com", city=rng.choice(CITIES), country="Germany"))

    start = date(2026, 1, 1)
    end = date(2026, 12, 1)
    days = (end - start).days
    for i in range(1, size["orders"] + 1):
        product = rng.choice(rows["products"])
        # Ensure all statuses appear, then use weighted random statuses.
        status = STATUSES[i-1] if i <= len(STATUSES) else rng.choices(
            STATUSES, weights=[15, 8, 7, 60, 5, 5], k=1)[0]
        employee = None if status == "PENDING" and rng.random() < 0.3 else rng.randint(1, size["employees"])
        # Current stock is a snapshot, not an opening balance. Historical
        # orders must not deduct stock again when imported.
        rows["orders"].append(dict(order_id=i, customer_id=rng.randint(1, size["customers"]),
            assigned_employee_id=employee, product_id=product["product_id"],
            quantity=rng.randint(1, 5), unit_price_cents=product["price_cents"],
            order_date=(start + timedelta(days=(i-1)*days//max(1,size["orders"]-1))).isoformat(),
            status=status))
    return rows

# ======================================
# 4. Validate rows and cross-table rules
# ======================================
def validate(rows):
    for name, model in MODELS.items():
        rows[name] = [model.model_validate(row).model_dump() for row in rows[name]]
    categories = {r["category_id"] for r in rows["categories"]}
    locations = {r["location_id"]: r for r in rows["locations"]}
    products = {r["product_id"]: r for r in rows["products"]}
    employees = {r["employee_id"]: r for r in rows["employees"]}
    customers = {r["customer_id"] for r in rows["customers"]}
    for name, model in MODELS.items():
        pk = next(iter(model.model_fields))
        if len({r[pk] for r in rows[name]}) != len(rows[name]):
            raise ValueError(f"Duplicate ID in {name}")
    for name, key in [("categories","category_name"), ("locations","location_code"),
                      ("products","sku"), ("customers","email")]:
        if len({r[key] for r in rows[name]}) != len(rows[name]):
            raise ValueError(f"Duplicate {key}")
    used = defaultdict(int)
    for location in locations.values():
        if location["allowed_category_id"] is not None and location["allowed_category_id"] not in categories:
            raise ValueError("Unknown location category")
    for product in products.values():
        loc = locations[product["location_id"]]
        if product["category_id"] not in categories or loc["allowed_category_id"] != product["category_id"]:
            raise ValueError("Invalid product category or location")
        used[loc["location_id"]] += product["quantity"]
        if used[loc["location_id"]] > loc["capacity_units"]:
            raise ValueError("Location capacity exceeded")
    for order in rows["orders"]:
        if order["customer_id"] not in customers or order["product_id"] not in products:
            raise ValueError("Invalid order reference")
        eid = order["assigned_employee_id"]
        if eid is not None and (eid not in employees or employees[eid]["is_active"] != 1):
            raise ValueError("Invalid assigned employee")
    print("Data validation passed: relationships, stock, categories and capacity.")

# ======================================
# 5. Save CSVs and product documentation
# ======================================
def write_files(rows, root):
    # Separate v2 output protects the original nine-table dataset.
    data_dir = root / "data_v2"
    data_dir.mkdir(parents=True, exist_ok=True)
    for name, model in MODELS.items():
        with (data_dir / f"{name}.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(model.model_fields))
            writer.writeheader()
            writer.writerows(rows[name])  # None becomes a blank CSV field.
        print(f"{name}.csv: {len(rows[name]):,} records")
    for product in rows["products"]:
        path = root / product["file_path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{product['product_name']}\nSKU: {product['sku']}\n"
                        f"Weight: {product['weight_grams']} grams\n"
                        "Fictional documentation for the Smart Warehouse course project.\n",
                        encoding="utf-8")
    print(f"Total CSV records: {sum(map(len, rows.values())):,}")
    print("Data generated successfully! No database changes made.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", choices=SIZES, default="small")
    parser.add_argument("--output", type=Path, default=ROOT, help="Optional project output root")
    args = parser.parse_args()
    print(f"Generating {args.size} v2 dataset with seed {SEED}...")
    rows = generate(args.size)
    validate(rows)
    write_files(rows, args.output)
