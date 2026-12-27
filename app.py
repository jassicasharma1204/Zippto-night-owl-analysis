import pandas as pd, streamlit as st, plotly.express as px
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
@st.cache_data
def load():
    d = pd.read_parquet("outputs/orders_clean.parquet")
    d["band"] = pd.cut(d.hr, [-1,3,5,11,17,21,23], labels=["00-04","04-06","06-12","12-18","18-22","22-24"]).astype(str)
    return d
d = load()
st.title("Zippto Night Owl")
def pick(label, col):
    opts = sorted(d[col].unique()); return st.sidebar.multiselect(label, opts, default=opts)
w = st.sidebar.slider("Week (launch = 9)", 1, 16, (9, 16))
f = d[d.city.isin(pick("City","city")) & d.band.isin(pick("Hour band","band")) & d.grp.isin(pick("Experiment group","grp")) & d.week.between(*w)]
if f.empty: st.info("No orders match these filters."); st.stop()
def metrics(g):
    n = g.customer_id.nunique()
    return pd.Series({"Orders": len(g), "GMV": g.gmv.sum(), "AOV": g.gmv.mean(), "Margin/order": (g.var_cm-g.store_cost).mean(),
                      "Repeat %": 100*(g.customer_id.value_counts() >= 2).sum()/n, "On-time %": 100*g.on_time.mean()})
m = metrics(f)
for c,(k,v) in zip(st.columns(6), m.items()):
    c.metric(k, f"{v:.1f}%" if "%" in k else f"₹{v/1e7:.2f} Cr" if k=="GMV" else f"{v:,.0f}" if k=="Orders" else f"₹{v:,.1f}")
st.caption("Margin/order = 22% of (GMV − discount) + fee − rider − packaging − night store cost; refunds not deducted. Repeat % = customers with 2+ orders within the current filters.")
kpi = st.selectbox("Chart metric", list(m.index), index=3)
def table(by): return pd.DataFrame({k: metrics(g) for k,g in f.groupby(by)}).T.rename_axis(by).reset_index()
a,b = st.columns(2)
a.plotly_chart(px.line(table("week"), x="week", y=kpi, markers=True, title=f"{kpi} by week"), width="stretch")
b.plotly_chart(px.bar(table("band"), x="band", y=kpi, title=f"{kpi} by hour band"), width="stretch")
st.subheader("Drill down: city → store → day")
ct = table("city"); st.dataframe(ct.round(1), hide_index=True, width="stretch")
city = st.selectbox("City", ct.city)
f = f[f.city==city]; st.dataframe(table("store_id").round(1), hide_index=True, width="stretch")
store = st.selectbox("Store", sorted(f.store_id.unique()))
f = f[f.store_id==store]; st.dataframe(table("date").round(1), hide_index=True, width="stretch")
