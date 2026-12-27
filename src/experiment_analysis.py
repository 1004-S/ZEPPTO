"""Free delivery vs control: balance, significance, weekly novelty. Run after pipeline.py."""
import sqlite3
import numpy as np, pandas as pd
from scipy import stats
from pipeline import ROOT, OUT

db = sqlite3.connect(OUT/'zippto.db')
v = pd.read_sql('SELECT * FROM v', db)
u = pd.read_sql('SELECT e.customer_id, e.experiment_group g, c.city, c.signup_date FROM experiment e JOIN customers c USING(customer_id)', db).set_index('customer_id')
pre, post = v[v.since_launch==0], v[v.since_launch==1]
night, day = post[post.is_night==1], post[post.is_night==0]
def per_user(s): return s.reindex(u.index).fillna(0)          # keep users with zero orders
u['pre_orders'] = per_user(pre.groupby('customer_id').size())
u['night_orders'] = per_user(night.groupby('customer_id').size())
u['night_converted'] = (u.night_orders>0).astype(float)
u['day_orders'] = per_user(day.groupby('customer_id').size())
u['night_variable_cm'] = per_user(night.groupby('customer_id').variable_cm.sum())
u['all_variable_cm'] = per_user(post.groupby('customer_id').variable_cm.sum())
u['night_aov'] = night.groupby('customer_id').gmv.mean()        # only users who ordered
u['tenure_days'] = (pd.Timestamp('2026-09-28')-pd.to_datetime(u.signup_date)).dt.days
f, c = u[u.g=='free_delivery'], u[u.g=='control']

print('BALANCE (pre-launch)')
for m in ['pre_orders','tenure_days']:
    print(f'{m}: free {f[m].mean():.3f} control {c[m].mean():.3f} p={stats.ttest_ind(f[m],c[m],equal_var=False).pvalue:.3f}')
print('city mix p=%.3f' % stats.chi2_contingency(pd.crosstab(u.g,u.city))[1])
print('group size (SRM) p=%.3f' % stats.binomtest(len(f),len(u),0.5).pvalue)

rows=[]   # Welch t-test per user (the unit that was randomised)
for m in ['night_converted','night_orders','night_aov','day_orders','night_variable_cm','all_variable_cm']:
    a, b = f[m].dropna(), c[m].dropna()
    diff = a.mean()-b.mean(); se = np.sqrt(a.var()/len(a)+b.var()/len(b))
    rows.append([m, a.mean(), b.mean(), diff, diff-1.96*se, diff+1.96*se, 100*diff/b.mean(), stats.ttest_ind(a,b,equal_var=False).pvalue])
res = pd.DataFrame(rows, columns=['metric','free','control','diff','ci_low','ci_high','lift_pct','p_value'])
print(res.to_string(index=False, float_format=lambda x:f'{x:.4f}'))
res.to_csv(ROOT/'reports/experiment_results.csv', index=False)

week = ((pd.to_datetime(night.created_ist, format='ISO8601')-pd.Timestamp('2026-09-28')).dt.days//7+1).rename('week')
w = night.groupby([week, night.customer_id.map(u.g).rename('g')]).size().unstack()
w['free'] = w.free_delivery/len(f); w['ctrl'] = w.control/len(c); w['lift_pct'] = 100*(w.free/w.ctrl-1)
print(w[['free','ctrl','lift_pct']].round(4).to_string()); w.to_csv(ROOT/'reports/experiment_weekly.csv')

print('\nNIGHT PER ORDER BY GROUP'); print(night.groupby(night.customer_id.map(u.g))[['gmv','delivery_fee','variable_cm','refund']].mean().round(2))
sn = 16*56
print('orders per store-night', round(len(night)/sn,1), 'break-even', round(2300/night.variable_cm.mean(),1))
print('night CM', round(night.variable_cm.sum()-2300*sn), 'after deducting refunds', round(night.variable_cm.sum()-night.refund.sum()-2300*sn))
x = night.groupby('city').agg(orders=('gmv','size'), vcm=('variable_cm','mean'))
x['per_store_night']=x.orders/224; x['break_even']=2300/x.vcm; print(x.round(1))
nw = night.groupby(week).size(); print('night orders by week', nw.to_dict())
