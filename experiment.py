"""Free delivery vs control. Unit of analysis = assigned user (intention to treat)."""
import pandas as pd, numpy as np, json
from scipy import stats
o = pd.read_parquet('data/orders_clean.parquet')
e = pd.read_csv('data/experiment_assignment.csv').set_index('customer_id')
c = pd.read_csv('data/customers.csv').set_index('customer_id')
o['var_cm'] = o.net_revenue - o.rider_cost - o.packaging   # store cost is fixed, same for both arms
P, B = o[o.post], o[~o.post]
u = e[['experiment_group']].copy()
def add(name, s): u[name] = s.reindex(u.index).fillna(0)
for tag, d in [('night', P[P.night]), ('day', P[~P.night]), ('all', P), ('pre', B)]:
    g = d.groupby('customer_id')
    add(f'{tag}_orders', g.size()); add(f'{tag}_gmv', g.gmv.sum()); add(f'{tag}_cm', g.var_cm.sum())
u['night_conv'] = (u.night_orders > 0).astype(float)
T, C = u[u.experiment_group=='free_delivery'], u[u.experiment_group=='control']
def diff(a, b):
    d = a.mean()-b.mean(); se = np.sqrt(a.var()/len(a)+b.var()/len(b))
    return dict(control=b.mean(), free=a.mean(), diff=d, lo=d-1.96*se, hi=d+1.96*se, p=2*stats.norm.sf(abs(d/se)))
def ratio(num, den):
    """ratio metric (e.g. AOV), delta-method SE because orders cluster within users"""
    def est(x):
        r = x[num].sum()/x[den].sum(); v = (x[num]-r*x[den]).var()/len(x)/x[den].mean()**2
        return r, v
    (a, va), (b, vb) = est(T), est(C); d = a-b; se = np.sqrt(va+vb)
    return dict(control=b, free=a, diff=d, lo=d-1.96*se, hi=d+1.96*se, p=2*stats.norm.sf(abs(d/se)))
res = {'users': {'free': len(T), 'control': len(C)},
 'srm_p': stats.chisquare([len(T), len(C)]).pvalue,
 'city_balance_p': stats.chi2_contingency(pd.crosstab(c.loc[u.index].city, u.experiment_group))[1],
 'balance': {m: diff(T[m], C[m]) for m in ['pre_orders','pre_gmv']},
 'metrics': {
  'Night conversion (share of users)': diff(T.night_conv, C.night_conv),
  'Night orders per user': diff(T.night_orders, C.night_orders),
  'Day orders per user': diff(T.day_orders, C.day_orders),
  'All orders per user': diff(T.all_orders, C.all_orders),
  'Night AOV (Rs)': ratio('night_gmv','night_orders'),
  'Night variable margin per order (Rs)': ratio('night_cm','night_orders'),
  'Night variable margin per user (Rs)': diff(T.night_cm, C.night_cm),
  'Total variable margin per user (Rs)': diff(T.all_cm, C.all_cm)}}
n = P[P.night].assign(week=lambda d: (d.ts-pd.Timestamp('2026-09-28')).dt.days//7+1)
w = n.groupby(['week','customer_id']).size().unstack(0).reindex(u.index).fillna(0)
res['weekly'] = [dict(week=int(k), **diff(w.loc[T.index, k], w.loc[C.index, k])) for k in w.columns]
# novelty: per-user change in night orders, weeks 1-4 vs 5-8
chg = w[[5,6,7,8]].sum(axis=1) - w[[1,2,3,4]].sum(axis=1)
res['novelty_late_minus_early'] = diff(chg[T.index], chg[C.index])
json.dump(res, open('out/experiment.json','w'), indent=1, default=float)
print(json.dumps(res, default=float))
