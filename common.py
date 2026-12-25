"""Shared by the dashboard and analysis so both use one margin formula."""
import pandas as pd
BANDS = {0:'00-02 night',1:'00-02 night',2:'02-04 night',3:'02-04 night'}
def band(h):
    return BANDS.get(h) or ('04-12 morning' if h<12 else '12-17 afternoon' if h<17 else '17-22 evening' if h<22 else '22-24 late')
def load():
    o = pd.read_parquet('data/orders_clean.parquet'); sn = pd.read_csv('data/store_nights.csv', parse_dates=['night_date'])
    o['band'] = o.ts.dt.hour.map(band)
    o['week'] = o.ts.dt.to_period('W-SUN').dt.start_time.dt.strftime('%Y-%m-%d')
    o['var_cm'] = o.net_revenue - o.rider_cost - o.packaging
    # each store-night's Rs 2300 is split across its night orders
    key = [o.store_id, o.ts.dt.normalize()]
    night = o.night & o.post
    o['store_cost'] = 0.0
    o.loc[night, 'store_cost'] = 2300 / o[night].groupby(['store_id', o[night].ts.dt.normalize()]).gmv.transform('size')
    o['cm'] = o.var_cm - o.store_cost
    o['on_time'] = o.delivered_minutes <= o.promised_minutes
    return o, sn
def summarise(d, sn, by):
    g = d.groupby(by)
    r = g.agg(orders=('gmv','size'), gmv=('gmv','sum'), aov=('gmv','mean'), margin_per_order=('cm','mean'), on_time=('on_time','mean'))
    n = d.groupby(([by] if isinstance(by,str) else by)+['customer_id']).size()
    r['repeat_rate'] = (n>=2).groupby(level=list(range(n.index.nlevels-1))).mean()
    r['on_time'] *= 100; r['repeat_rate'] *= 100
    return r.round(2).reset_index()
