"""Clean the raw Zippto files and load them into SQLite. Run: python src/pipeline.py"""
import json, sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT/'data/raw', ROOT/'data/processed'
CITY = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru','mumbai':'Mumbai','bombay':'Mumbai',
        'gurugram':'Gurugram','gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'}
LAUNCH = pd.Timestamp('2026-09-28')

def clean():
    o = pd.read_csv(RAW/'orders.csv')                       # raw file is never modified
    log = [('raw rows', len(o))]
    log.append(('rows stamped in UTC', int(o.created_at.str.endswith('Z').sum())))
    # 1. One city name per city
    log.append(('city spellings fixed', int((~o.city.isin(set(CITY.values()))).sum())))
    o['city'] = o.city.str.strip().str.lower().map(CITY)
    assert o.city.notna().all(), 'unknown city spelling'
    # 2. legacy_pos ends in Z (UTC): add 5h30m. app rows are already IST.
    utc = o.created_at.str.endswith('Z')
    t = pd.to_datetime(o.created_at.str.replace('T',' ').str.rstrip('Z'), format='%Y-%m-%d %H:%M:%S')
    o['created_ist'] = t.where(~utc, t + pd.Timedelta('5h30m'))
    # 3. Duplicates: same order_id AND status (refunds have their own "-R" id)
    key = ['order_id','status']
    same = o.drop(columns=['source_system','created_at']).drop_duplicates()
    assert not same.duplicated(key).any(), 'duplicate keys disagree on values'
    before = len(o); o = o.drop_duplicates(key); log.append(('duplicate rows removed', before-len(o)))
    # 4. Test orders
    log.append(('test rows removed', int(o.is_test.sum()))); o = o[~o.is_test].copy()
    o['hour'] = o.created_ist.dt.hour
    o['is_night'] = (o.hour < 4).astype(int)
    o['since_launch'] = (o.created_ist >= LAUNCH).astype(int)
    o['on_time'] = (o.delivered_minutes <= o.promised_minutes).astype(int)
    # 5. Split by status; refunds are kept, linked back to the original order
    orders = o[o.status=='DELIVERED'].copy()
    refunds = o[o.status=='REFUNDED'].copy()
    refunds['order_id'] = refunds.order_id.str.removesuffix('-R')
    refunds['refund_amount'] = -refunds.gmv
    log += [('cancelled rows set aside', int((o.status=='CANCELLED').sum())), ('refund rows', len(refunds)),
            ('refunds without a delivered order', int((~refunds.order_id.isin(orders.order_id)).sum())),
            ('delivered orders', len(orders))]
    return orders, refunds[['order_id','refund_amount','created_ist']], log

def build():
    OUT.mkdir(parents=True, exist_ok=True)
    orders, refunds, log = clean()
    cfg = json.loads((RAW/'cost_sheet.json').read_text())
    with sqlite3.connect(OUT/'zippto.db') as db:
        orders.to_sql('orders', db, index=False, if_exists='replace')
        refunds.to_sql('refunds', db, index=False, if_exists='replace')
        for name, f in [('rider_cost','cost_rider_by_hour'),('stores','stores'),('customers','customers'),('experiment','experiment_assignment')]:
            pd.read_csv(RAW/f'{f}.csv').to_sql(name, db, index=False, if_exists='replace')
        pd.DataFrame([{k:v for k,v in cfg.items() if k!='notes'}]).to_sql('costs', db, index=False, if_exists='replace')
        pd.DataFrame(log, columns=['step','rows']).to_sql('cleaning_log', db, index=False, if_exists='replace')
        db.execute('CREATE INDEX ix_r ON refunds(order_id)')
        db.executescript((ROOT/'sql/views.sql').read_text())
    pd.DataFrame(log, columns=['step','rows']).to_csv(ROOT/'reports/cleaning_log.csv', index=False)
    orders.to_csv(OUT/'orders_clean.csv.gz', index=False)
    export_dashboard()
    return log

def export_dashboard():
    """One small file that the Streamlit app reads (also works on Streamlit Cloud)."""
    with sqlite3.connect(OUT/'zippto.db') as db:
        d = pd.read_sql('''SELECT v.order_id, v.customer_id, v.store_id, v.city, v.created_ist, v.hour, v.is_night,
            v.since_launch, v.gmv, v.discount, v.delivery_fee, v.refund, v.on_time, v.variable_cm,
            e.experiment_group AS grp FROM v LEFT JOIN experiment e USING(customer_id)''', db)
        pool = pd.read_sql('SELECT city, cost/nights AS per_night FROM store_cost', db).set_index('city').per_night
    # Share each city-night's store cost over that night's orders, so filtered totals still add up
    night = (d.is_night==1) & (d.since_launch==1)
    n = d[night].groupby(['city', d.created_ist.str[:10]]).order_id.transform('size')
    assert len(d[night].groupby(['city', d.created_ist.str[:10]])) == len(pool)*d[night].created_ist.str[:10].nunique()
    d['store_cost'] = 0.0
    d.loc[night, 'store_cost'] = d.loc[night, 'city'].map(pool) / n
    d['cm'] = d.variable_cm - d.store_cost
    d.round(4).to_csv(ROOT/'data/dashboard.csv.gz', index=False)

if __name__ == '__main__':
    for step, n in build(): print(f'{step}: {n:,}')
