import streamlit as st, pandas as pd
from common import load, summarise
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
data = st.cache_resource(load)
o, sn = data()
st.title('Zippto Night Owl: do late-night orders make money?')
period = st.sidebar.radio('Period', ['Since launch', 'All 16 weeks', 'Before launch'])
if period != 'All 16 weeks': o = o[o.post == (period == 'Since launch')]
for label, col in [('City','city'), ('Hour band','band'), ('Week (Mon start)','week'), ('Experiment group','grp')]:
    pick = st.sidebar.multiselect(label, sorted(o[col].unique()))
    if pick: o = o[o[col].isin(pick)]
if o.empty: st.warning('No orders match these filters.'); st.stop()
k = st.columns(3) + st.columns(3)
rep = (o.customer_id.value_counts() >= 2).mean()
for c, (n, v) in zip(k, [('Orders', f'{len(o):,}'), ('GMV', f'Rs {o.gmv.sum()/1e6:.2f} M'), ('AOV', f'Rs {o.gmv.mean():.0f}'),
    ('Margin / order', f'Rs {o.cm.mean():.2f}'), ('Repeat rate', f'{rep:.1%}'), ('On-time', f'{o.on_time.mean():.1%}')]): c.metric(n, v)
st.caption('Margin includes night store cost, split over that store-night\'s orders (pro rata under hour/group filters). Repeat rate = customers in this selection with 2+ orders.')
w = summarise(o, sn, 'week').set_index('week')
a, b = st.columns(2)
for i, (col, title) in enumerate([('orders','Orders'), ('gmv','GMV (Rs)'), ('aov','AOV (Rs)'), ('margin_per_order','Margin per order (Rs)'), ('repeat_rate','Repeat rate %'), ('on_time','On-time %')]):
    box = a if i % 2 == 0 else b
    box.subheader(title); box.line_chart(w[col])
st.header('Drill-down')
city = st.selectbox('1. City', ['All cities'] + sorted(o.city.unique()))
if city == 'All cities': st.dataframe(summarise(o, sn, 'city'), hide_index=True)
else:
    d = o[o.city == city]
    store = st.selectbox('2. Store', ['All stores'] + sorted(d.store_id.unique()))
    if store == 'All stores': st.dataframe(summarise(d, sn, 'store_id'), hide_index=True)
    else:
        d = d[d.store_id == store]
        st.dataframe(summarise(d.assign(hour=d.ts.dt.hour), sn, 'hour'), hide_index=True)
