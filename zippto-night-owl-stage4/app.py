"""Zippto Night Owl dashboard. Run: streamlit run app.py"""
from pathlib import Path
import sys
import pandas as pd, plotly.express as px, streamlit as st

ROOT = Path(__file__).parent
sys.path.append(str(ROOT/'src'))
from ask import answer
from forecasting import daily_night, forecast
st.set_page_config(page_title='Zippto Night Owl', page_icon='🦉', layout='wide')
COL = {'Night':'#F2B134', 'Day':'#4CC9C0', 'free_delivery':'#F2B134', 'control':'#8C96D8'}

@st.cache_data
def load():
    d = pd.read_csv(ROOT/'data/dashboard.csv.gz', parse_dates=['created_ist'])
    d['date'] = d.created_ist.dt.date
    d['week'] = (d.created_ist.dt.normalize()-pd.Timestamp('2026-08-03')).dt.days//7+1
    d['period'] = d.is_night.map({1:'Night', 0:'Day'})
    d['hour_band'] = pd.cut(d.hour, [-1,3,7,11,15,19,23], labels=['00-04','04-08','08-12','12-16','16-20','20-24']).astype(str)
    return d

def report(name):
    return pd.read_csv(ROOT/'reports'/name)

if not (ROOT/'data/dashboard.csv.gz').exists():
    st.error('Data not found. Run  python src/pipeline.py  first.'); st.stop()
d = load()

sb = st.sidebar
sb.title('🦉 Night Owl')
page = sb.radio('Page', ['Executive Overview','Night vs Day','City Performance','Unit Economics',
                         'Customer Behaviour','Experiment Analysis','Data Quality','Forecast','Ask the Data'])
launch = sb.toggle('Since launch only (from 28 Sep)', True)
base = d[d.since_launch==1] if launch else d
first, last = base.date.min(), base.date.max()
dates = sb.date_input('Date range', (first, last), first, last, key=f'dates{launch}')
f = base
if len(dates)==2: f = f[f.date.between(*dates)]
for label, col in [('City','city'),('Hour band','hour_band'),('Week','week'),('Night or day','period'),('Experiment group','grp')]:
    pick = sb.multiselect(label, sorted(base[col].dropna().unique()))
    if pick: f = f[f[col].isin(pick)]
st.title('ZIPPTO NIGHT OWL – BUSINESS INTELLIGENCE DASHBOARD')
if f.empty: st.warning('No orders match these filters.'); st.stop()

def chart(fig):
    fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', margin=dict(t=50,b=10))
    st.plotly_chart(fig)
def bar(data, x, y, title, **kw): chart(px.bar(data, x=x, y=y, title=title, color_discrete_map=COL, **kw))
def summary(by):
    s = f.groupby(by).agg(orders=('order_id','size'), gmv=('gmv','sum'), refunds=('refund','sum'), aov=('gmv','mean'),
                          on_time=('on_time','mean'), cm=('cm','sum'), cm_per_order=('cm','mean')).reset_index()
    s['net_gmv'] = s.gmv-s.refunds; s['on_time'] *= 100; s['refund_rate'] = 100*s.refunds/s.gmv
    return s.round(2)

k = [('Total orders', f'{len(f):,}'), ('Total GMV', f'₹{f.gmv.sum()/1e7:.2f} Cr'),
     ('Net GMV', f'₹{(f.gmv-f.refund).sum()/1e7:.2f} Cr'), ('Average order value', f'₹{f.gmv.mean():.2f}'),
     ('Margin per order', f'₹{f.cm.mean():.2f}'), ('Night order share', f'{100*f.is_night.mean():.2f}%'),
     ('Repeat customers', f'{100*(f.customer_id.value_counts()>1).mean():.2f}%'), ('On-time delivery', f'{100*f.on_time.mean():.2f}%')]
for row in (k[:4], k[4:]):
    for c, (name, val) in zip(st.columns(4), row): c.metric(name, val, border=True)

if page=='Executive Overview':
    st.info('Recommendation (from the full post-launch data, not the filters): end free delivery, stop nights in '
            'Gurugram and Hyderabad, and trial Bengaluru and Mumbai with the delivery fee.')
    w = f.groupby(['week','period']).size().reset_index(name='orders')
    chart(px.line(w, x='week', y='orders', color='period', markers=True, title='Weekly orders', color_discrete_map=COL))
    bar(f.groupby(['hour','period']).size().reset_index(name='orders'), 'hour','orders','Orders by hour (IST)', color='period')
elif page=='Night vs Day':
    s = summary('period'); a, b = st.columns(2)
    with a: bar(s,'period','aov','Average order value (₹)', color='period')
    with b: bar(s,'period','cm_per_order','Contribution margin per order (₹)', color='period')
    with a: bar(s,'period','on_time','On-time delivery (%)', color='period')
    with b: bar(s,'period','refund_rate','Refund rate (% of GMV)', color='period')
    st.dataframe(s, hide_index=True)
elif page=='City Performance':
    s = summary(['city','period'])
    bar(s,'city','net_gmv','Net GMV by city (₹)', color='period')
    bar(s,'city','cm_per_order','Margin per order by city (₹)', color='period', barmode='group')
    st.dataframe(s, hide_index=True)
elif page=='Unit Economics':
    gross = 0.22*(f.gmv-f.discount).sum(); fee = f.delivery_fee.sum()
    parts = pd.DataFrame({'item':['Goods margin','Delivery fees','Rider and packaging','Night store cost','Contribution margin'],
        'amount':[gross, fee, -(gross+fee-f.variable_cm.sum()), -f.store_cost.sum(), f.cm.sum()]})
    bar(parts,'item','amount','From goods margin to contribution margin (₹)')
    bar(summary(['hour','period']),'hour','cm_per_order','Margin per order by hour (₹)', color='period')
    st.caption('Each city-night’s store cost is shared equally over its night orders. Refunds are not deducted.')
elif page=='Customer Behaviour':
    n = f.customer_id.value_counts().clip(upper=10).value_counts().sort_index()
    bar(n.rename_axis('orders per customer (10 = 10+)').reset_index(name='customers'), 'orders per customer (10 = 10+)','customers','Repeat purchases')
    st.subheader('Do night customers also order more in the daytime?')
    night_ids = d[(d.is_night==1)&(d.since_launch==1)].customer_id.unique()
    day = d[d.is_night==0].assign(type=lambda x: x.customer_id.isin(night_ids).map({True:'Night users', False:'Others'}),
                                  time=lambda x: x.since_launch.map({0:'Before launch', 1:'After launch'}))
    size = day.groupby('type').customer_id.nunique()
    r = day.groupby(['type','time']).size().reset_index(name='orders')
    r['day_orders_per_user_week'] = r.orders/r['type'].map(size)/8
    bar(r,'time','day_orders_per_user_week','Day orders per customer per week', color='type', barmode='group',
        category_orders={'time':['Before launch','After launch']})
    st.caption('All data, not filtered. Per-customer figures use customers with at least one day order. This is a comparison of self-selected groups, not proof that night delivery causes more day orders.')
elif page=='Experiment Analysis':
    st.caption('Randomised test results cover all assigned users after launch. Sidebar filters do not change them.')
    st.dataframe(report('experiment_results.csv').round(4), hide_index=True)
    w = report('experiment_weekly.csv')
    chart(px.line(w, x='week', y='lift_pct', markers=True, title='Night-order lift from free delivery, by week (%)'))
    st.subheader('Order economics for the filtered selection')
    st.dataframe(f.groupby('grp')[['gmv','delivery_fee','variable_cm']].mean().round(2))
elif page=='Data Quality':
    st.caption('Counts for the full raw file. Sidebar filters do not change them.')
    st.dataframe(report('cleaning_log.csv'), hide_index=True)
elif page=='Forecast':
    city = st.selectbox('Forecast city', ['All cities']+sorted(d.city.unique()))
    hist = daily_night(d, None if city=='All cities' else city)
    out, method, err = forecast(hist)
    c1, c2 = st.columns(2)
    c1.metric('Night orders, next 4 weeks', f'{out.forecast.sum():,.0f}', border=True)
    c2.metric('Test error on last 14 days', f'{err:.1f}%', border=True)
    line = pd.concat([hist.rename('actual'), out], axis=1)
    chart(px.line(line, title=f'Daily night orders: {method} (low/high is an approximate 95% range)'))
    st.caption('Uses 8 weeks of history and ignores the sidebar filters. It assumes current offers and stores continue; '
               'ending free delivery would probably lower demand. It cannot see holidays or long-term change.')
else:
    st.caption('Rule-based search over the cleaned data (not an AI model). It ignores the sidebar filters. '
               'Figures cover the period since launch unless you say "all data".')
    q = st.text_input('Your question', placeholder='What is the refund rate for night and day?')
    st.caption('Try: orders by city · night margin by city · average order value night vs day · on-time % in Mumbai at night')
    if q:
        table, meaning = answer(q, d)
        if table is None:
            st.warning('I cannot answer that. Ask about orders, GMV, average order value, margin, refunds, on-time or customers, '
                       'by city, hour, week, night/day or experiment group.')
        else:
            st.write('**Understood as:** '+meaning)
            st.dataframe(table, hide_index=True)
            if len(table)>1: bar(table, table.columns[0], table.columns[1], meaning)

with st.expander('Drill down to individual orders (first 500 of the selection)'):
    st.dataframe(f.head(500)[['order_id','customer_id','city','store_id','created_ist','gmv','refund','delivery_fee','cm','grp']], hide_index=True)
