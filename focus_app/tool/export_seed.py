"""Django-гийн demo.sqlite3-аас (зөвхөн уншиж) апп-ын анхны өгөгдлийг assets/seed.json болгоно."""
import json, re, sqlite3, pathlib

root = pathlib.Path(__file__).resolve().parents[2]
db = sqlite3.connect(f'file:{root / "demo.sqlite3"}?mode=ro', uri=True)
db.row_factory = sqlite3.Row
q = lambda sql: [dict(r) for r in db.execute(sql)]
seed_src = (root / 'market/management/commands/seed_demo.py').read_text(encoding='utf-8')
m = re.search(r"'--password', default='([^']+)'", seed_src)
assert m, 'seed_demo.py дотроос туршилтын нууц үг олдсонгүй'
data = {
    'demo_password': m.group(1),
    'categories': q('select id,parent_id,name,slug,sort from market_category order by id'),
    'sellers': q('select id,phone,full_name from market_seller order by id'),
    'stores': q('select id,seller_id,name,description,logo,phone,status,delivery_fee,created_at from market_store order by id'),
    'products': q('select id,store_id,category_id,name,description,price,stock,image_url,status,sold,created_at from market_product order by id'),
    'customers': q('select distinct c.id,c.phone,c.full_name from market_customer c join market_review r on r.customer_id=c.id order by c.id'),
    'reviews': q('select product_id,customer_id,rating,comment,created_at from market_review order by id'),
    'bank': q('select bank_name,bank_account,bank_holder,commission_rate from market_platformsettings limit 1'),
}
# Барааны жагсаалтгүй, туршилтын бус бүртгэлийг (гараар үүсгэсэн дэлгүүр) апп-д оруулахгүй.
has_goods = {p['store_id'] for p in data['products']}
data['stores'] = [s for s in data['stores'] if s['id'] in has_goods or s['status'] == 'pending']
keep = {s['seller_id'] for s in data['stores']}
data['sellers'] = [s for s in data['sellers'] if s['id'] in keep]
# Туршилтын захиалгууд: зөвхөн дээрх туршилтын худалдан авагчдынх.
who = ','.join(str(c['id']) for c in data['customers'])
stores_in = ','.join(str(s['id']) for s in data['stores'])
data['orders'] = q(f'select id,customer_id,order_number as number,phone,address,note,total_amount,payment_status,payment_method,created_at from market_order where customer_id in ({who}) order by created_at,id')
ids = ','.join(str(o['id']) for o in data['orders']) or '0'
data['sub_orders'] = q(f'select id,order_id,store_id,sub_total,delivery_fee,commission,payout,status from market_suborder where order_id in ({ids}) and store_id in ({stores_in}) order by id')
subs = ','.join(str(x['id']) for x in data['sub_orders']) or '0'
data['order_items'] = q(f'select id,sub_order_id,product_id,name,quantity,unit_price from market_orderitem where sub_order_id in ({subs}) order by id')
data['payments'] = q(f'select id,order_id,method,amount,status,paid_at,reported_at from market_payment where order_id in ({ids}) order by id')
data['deliveries'] = q(f'select id,sub_order_id,phone,address,fee,shipped_at,delivered_at from market_delivery where sub_order_id in ({subs}) order by id')
data['receipts'] = q(f'select id,product_id,quantity,note,stock_after,created_at from market_stockreceipt order by id')
data['reviews'] = q('select product_id,customer_id,order_id,rating,comment,created_at from market_review order by id')
for r in data['reviews']:
    if r['order_id'] is not None and str(r['order_id']) not in ids.split(','):
        r['order_id'] = None
out = root / 'focus_app/assets/seed.json'
out.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print({k: len(v) for k, v in data.items() if isinstance(v, list)})
