"""Smart Warehouse: reproducible, validated CSV data (no database writes).
Run: python scripts/generate_data.py --size small
"""
import argparse
import csv
import random
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from contract import MODELS

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
SIZES = {
    'small': dict(products=30, locations=60, employees=5, customers=20,
                  orders=50, order_items=100, documents=30, movements=500),
    'full': dict(products=500, locations=600, employees=40, customers=2000,
                 orders=5000, order_items=12500, documents=1000, movements=100000),
}
# Fictional product catalog: name, brand, base price (cents), weight (grams).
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
DOCUMENT_TYPES = ['Manual','Technical Specification','Safety Instruction','Storage Instruction','Warranty']
START = datetime(2026, 10, 1, 8)


# 1. Generate master data: categories, products, locations, employees, customers.
def master_data(rows, size, rng):
    for i, (name, description, _) in enumerate(CATALOG, 1):
        rows['categories'].append(dict(category_id=i, category_name=name, description=description))
    for i in range(size['products']):
        category = i % 6 + 1
        variant = i // 6
        name, brand, price, weight = CATALOG[category-1][2][variant % 5]
        rows['products'].append(dict(product_id=i+1, sku=f'EL-{i+1:04d}',
            product_name=f'{name} {brand} M{variant//5+1:02d}', category_id=category,
            brand=brand, price_cents=price + (variant//5)*300,
            weight_grams=weight + (variant//5)*5, reorder_level=10))
    # Six packing locations, remaining storage locations evenly split into six sections.
    per_category = (size['locations']-6)//6
    for category in range(1,7):
        section = chr(64+category)
        for j in range(per_category):
            rack, level, bin_no = j//9+1, (j%9)//3+1, j%3+1
            rows['locations'].append(dict(location_id=len(rows['locations'])+1,
                location_code=f'{section}-{rack:02d}-{level:02d}-{bin_no:02d}',
                section=section, rack=rack, level=level, bin=bin_no,
                allowed_category_id=category, capacity_units=200 if category==6 else 400,
                location_type='STORAGE'))
    for j in range(1,7):
        rows['locations'].append(dict(location_id=len(rows['locations'])+1,
            location_code=f'PACK-{j:02d}', section=None, rack=None, level=None, bin=None,
            allowed_category_id=None, capacity_units=500, location_type='PACKING'))
    for i in range(1,size['employees']+1):
        rows['employees'].append(dict(employee_id=i, first_name=rng.choice(FIRST),
            last_name=rng.choice(LAST), role=ROLES[(i-1)%4],
            hire_date='2025-01-15', is_active=1))
    for i in range(1,size['customers']+1):
        rows['customers'].append(dict(customer_id=i,
            customer_name=f'{rng.choice(FIRST)} {rng.choice(LAST)}',
            email=f'customer{i:05d}@example.com', city=rng.choice(CITIES), country='Germany'))


# 2. Simulate physical stock; never move items that do not exist.
class Warehouse:
    def __init__(self, rows, rng):
        self.rows, self.rng = rows, rng
        self.products = {p['product_id']: p for p in rows['products']}
        self.locations = {l['location_id']: l for l in rows['locations']}
        self.storage = {c: [l['location_id'] for l in rows['locations']
                          if l['allowed_category_id']==c] for c in range(1,7)}
        self.packing = [l['location_id'] for l in rows['locations'] if l['location_type']=='PACKING']
        self.stock = defaultdict(int)  # (product_id, location_id) -> units
        self.used = defaultdict(int)   # location_id -> total units
        self.employees = [e['employee_id'] for e in rows['employees']]

    def now(self):
        return START + timedelta(seconds=30*len(self.rows['movements']))

    def free(self, location):
        return self.locations[location]['capacity_units'] - self.used[location]

    def bins(self, product):
        return self.storage[self.products[product]['category_id']]

    def move(self, product, source, target, quantity, kind, item=None, employee=None):
        if quantity <= 0 or (source is not None and source == target):
            raise ValueError('Invalid movement quantity or location')
        if source is not None and self.stock[product,source] < quantity:
            raise ValueError('Insufficient stock')
        if target is not None:
            if self.free(target) < quantity:
                raise ValueError('Location capacity exceeded')
            allowed = self.locations[target]['allowed_category_id']
            if allowed is not None and allowed != self.products[product]['category_id']:
                raise ValueError('Wrong storage category')
        movement_id = len(self.rows['movements'])+1
        record = dict(movement_id=movement_id, product_id=product,
            employee_id=employee if employee is not None else self.rng.choice(self.employees),
            from_location_id=source, to_location_id=target, quantity=quantity,
            movement_type=kind, movement_date=self.now().strftime('%Y-%m-%d %H:%M:%S'),
            order_item_id=item, reference_code=f'MOV-{movement_id:06d}')
        MODELS['movements'].model_validate(record)
        if source is not None:
            self.stock[product,source] -= quantity
            self.used[source] -= quantity
        if target is not None:
            self.stock[product,target] += quantity
            self.used[target] += quantity
        self.rows['movements'].append(record)

    def receive(self, product, quantity, kind='RECEIVE', item=None, employee=None):
        targets = [l for l in self.bins(product) if self.free(l)>=quantity]
        if not targets:
            raise ValueError(f'No storage capacity for product {product}')
        target = self.rng.choice(targets)
        self.move(product,None,target,quantity,kind,item,employee)
        return target

    def pick(self, product, quantity, item, employee):
        sources = [l for l in self.bins(product) if self.stock[product,l]>=quantity]
        source = self.rng.choice(sources) if sources else self.receive(product,quantity+5)
        targets = [l for l in self.packing if self.free(l)>=quantity]
        if not targets:
            raise ValueError('Packing capacity exceeded')
        target = self.rng.choice(targets)
        self.move(product,source,target,quantity,'PICK',item,employee)
        return target

    def transfer(self):
        # Exactly one movement. If a product has no available stock, try another.
        products = list(self.products)
        self.rng.shuffle(products)
        for product in products:
            bins = self.bins(product)
            sources = [l for l in bins if self.stock[product,l]>0]
            self.rng.shuffle(sources)
            for source in sources:
                targets = [l for l in bins if l!=source and self.free(l)>0]
                if targets:
                    target = self.rng.choice(targets)
                    qty = self.rng.randint(1,min(10,self.stock[product,source],self.free(target)))
                    self.move(product,source,target,qty,'TRANSFER')
                    return
        raise ValueError('No valid transfer available')


# 3. Generate orders and their movements in chronological order.
def order_data(rows, size, rng, warehouse):
    for p in rows['products']:
        warehouse.receive(p['product_id'],rng.randint(15,25))
    statuses = ['SHIPPED','RETURNED','PENDING','CANCELLED','PACKED','PICKING']
    base, extra = divmod(size['order_items'],size['orders'])
    for i in range(1,size['orders']+1):
        status = statuses[i-1] if i<=len(statuses) else rng.choices(statuses,[70,8,8,8,3,3])[0]
        employee = rng.choice(warehouse.employees)
        rows['orders'].append(dict(order_id=i, customer_id=rng.randint(1,size['customers']),
            assigned_employee_id=employee, order_date=warehouse.now().strftime('%Y-%m-%d'), status=status))
        product_ids = rng.sample(list(warehouse.products),base+(i<=extra))
        for j, product in enumerate(product_ids):
            item = len(rows['order_items'])+1
            quantity = rng.randint(1,5)
            rows['order_items'].append(dict(order_item_id=item,order_id=i,product_id=product,
                quantity=quantity,unit_price_cents=warehouse.products[product]['price_cents']))
            if status in ('SHIPPED','RETURNED','PACKED') or (status=='PICKING' and j==0):
                packing = warehouse.pick(product,quantity,item,employee)
                if status in ('SHIPPED','RETURNED'):
                    warehouse.move(product,packing,None,quantity,'SHIP',item,employee)
                if status=='RETURNED':
                    warehouse.receive(product,quantity,'RETURN',item,employee)
        # Interleave ordinary shelf transfers with customer work.
        for _ in range(2 if size['orders']==50 else 10):
            warehouse.transfer()
    while len(rows['movements']) < size['movements']:
        warehouse.transfer()
    if len(rows['movements']) != size['movements']:
        raise ValueError('Movement target is too small for generated orders')


# 4. Generate document metadata and matching fictional text documents.
def document_data(rows, size):
    for i in range(1,size['documents']+1):
        product = rows['products'][(i-1)%size['products']]
        kind = DOCUMENT_TYPES[((i-1)//size['products'])%len(DOCUMENT_TYPES)]
        rows['documents'].append(dict(document_id=i,product_id=product['product_id'],
            document_name=f"{product['product_name']} - {kind}",document_type=kind,
            file_path=f'documents/generated/DOC-{i:05d}.txt',uploaded_by=1,
            uploaded_at='2026-09-01 09:00:00'))


def generate(size_name):
    size = SIZES[size_name]
    rng = random.Random(SEED)
    rows = {name: [] for name in MODELS}
    master_data(rows,size,rng)
    order_data(rows,size,rng,Warehouse(rows,rng))
    document_data(rows,size)
    # Validate all rows before writing any output.
    for name, model in MODELS.items():
        expected = 6 if name=='categories' else size[name]
        if len(rows[name]) != expected:
            raise ValueError(f'{name}: expected {expected} records')
        for row in rows[name]:
            model.model_validate(row)
    return rows


# 5. Save CSVs using the exact column names from contract.py.
def write_files(rows, root):
    data_dir = root/'data'
    data_dir.mkdir(parents=True,exist_ok=True)
    for name, model in MODELS.items():
        with (data_dir/f'{name}.csv').open('w',encoding='utf-8',newline='') as f:
            writer = csv.DictWriter(f,fieldnames=list(model.model_fields))
            writer.writeheader()
            writer.writerows(rows[name])  # None becomes an empty CSV field (SQL NULL later).
        print(f'{name}.csv: {len(rows[name]):,} records')
    for doc in rows['documents']:
        path = root/doc['file_path']
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(f"{doc['document_name']}\n\nFictional document for the Smart Warehouse course project.\nProduct ID: {doc['product_id']}\nNot a real manufacturer document.\n",encoding='utf-8')
    print(f"Total CSV records: {sum(map(len,rows.values())):,}")
    print('Data generated successfully! No database changes made.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--size',choices=SIZES,default='small')
    parser.add_argument('--output',type=Path,default=ROOT,help='Project output root (optional)')
    args = parser.parse_args()
    print(f'Generating {args.size} dataset with seed {SEED}...')
    write_files(generate(args.size),args.output)
