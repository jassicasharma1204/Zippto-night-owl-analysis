import pandas as pd, streamlit as st, plotly.express as px, plotly.graph_objects as go
st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")
NIGHT, DAY = "#6C5CE7", "#F2A516"
COL = {"night": NIGHT, "day": DAY}
CITIES = {"Bengaluru": "#1F9E89", "Mumbai": "#3B82C4", "Gurugram": "#D1495B", "Hyderabad": "#8D6A9F"}

@st.cache_data
def load():
    d = pd.read_parquet("outputs/orders_clean.parquet")
    d["cm"] = d.var_cm - d.store_cost
    return d

def rupees(v): return f"{'−' if v < 0 else ''}₹{abs(v):,.1f}"

def summary(g):
    c = g.customer_id.value_counts()
    return {"Orders": len(g), "GMV (₹)": g.gmv.sum(), "Average order (₹)": g.gmv.mean(), "Margin per order (₹)": g.cm.mean(),
            "On-time (%)": 100*g.on_time.mean(), "Repeat (%)": 100*(c >= 2).mean()}

def table(f, by):
    return pd.DataFrame([{by: k, **summary(g)} for k, g in f.groupby(by)])

def show(fig, height=340):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=48, b=8), legend_title_text="", legend=dict(orientation="h", y=1.12, x=1, xanchor="right"))
    st.plotly_chart(fig, width="stretch")

d = load()
with st.sidebar:
    st.header("Filters")
    weeks = st.slider("Weeks (night delivery starts in week 9)", 1, 16, (9, 16))
    city_pick = st.selectbox("City", ["All cities", *CITIES])
    bands = {"00–04 (night)": (0,3), "06–12": (6,11), "12–18": (12,17), "18–22": (18,21), "22–24": (22,23)}
    band_pick = st.selectbox("Hour of day", ["All hours", *bands])
    group_pick = st.selectbox("Experiment group", ["All customers", "Free delivery", "Control", "Unassigned"])
cities = list(CITIES) if city_pick == "All cities" else [city_pick]
picked = list(bands) if band_pick == "All hours" else [band_pick]
groups = ["free_delivery","control","unassigned"] if group_pick == "All customers" else [group_pick.lower().replace(" ","_")]
hours = [h for b in picked for h in range(bands[b][0], bands[b][1]+1)]
f = d[d.week.between(*weeks) & d.city.isin(cities) & d.hr.isin(hours) & d.grp.isin(groups)]

st.title("🦉 Zippto Night Owl")
st.write("Does delivering between midnight and 4 AM pay for itself?")
if f.empty:
    st.info("No orders match these filters. Try a wider week range or a different filter."); st.stop()

# night versus day, side by side
for period, col in zip(["night","day"], st.columns(2)):
    g = f[f.period == period]
    with col.container(border=True):
        st.markdown(f"#### {'🌙 Night, 00–04' if period=='night' else '☀️ Day, 04–24'}")
        if g.empty: st.caption("No orders in this selection."); continue
        s = summary(g); a,b,c = st.columns(3)
        a.metric("Margin per order", rupees(s["Margin per order (₹)"])); b.metric("Orders", f"{s['Orders']:,}"); c.metric("Average order", f"₹{s['Average order (₹)']:,.0f}")
        a.metric("GMV", f"₹{s['GMV (₹)']/1e7:.2f} Cr"); b.metric("On-time", f"{s['On-time (%)']:.1f}%"); c.metric("Repeat rate", f"{s['Repeat (%)']:.1f}%")

# signature chart: the 24-hour clock of margin
h = f.groupby("hr").agg(cm=("cm","mean")).reset_index()
fig = go.Figure(go.Bar(x=h.hr, y=h.cm, marker_color=[NIGHT if x<4 else DAY for x in h.hr], hovertemplate="%{x}:00<br>₹%{y:.1f} per order<extra></extra>"))
fig.update_layout(title="Margin per order through the day", xaxis=dict(title="Hour (IST)", dtick=2), yaxis=dict(tickprefix="₹"))
fig.add_hline(y=0, line_color="gray"); show(fig)

trend, cityt, exp, drill = st.tabs(["Weekly trend", "Cities", "Free delivery test", "Drill down"])
with trend:
    m = st.segmented_control("Measure", list(summary(f)), default="Orders") or "Orders"
    t = pd.DataFrame([{"Week": w, "period": p, **summary(g)} for (w,p), g in f.groupby(["week","period"])])
    if m == "Orders": fig = px.line(t, x="Week", y=m, color="period", color_discrete_map=COL, markers=True, facet_row="period").update_yaxes(matches=None)
    else: fig = px.line(t, x="Week", y=m, color="period", color_discrete_map=COL, markers=True)
    show(fig, 420)
with cityt:
    t = table(f, "city")
    for m, col in zip(["Margin per order (₹)", "Orders"], st.columns(2)):
        with col:
            fig = px.bar(t.sort_values(m), x=m, y="city", orientation="h", color="city", color_discrete_map=CITIES, title=m, text_auto=",.1f" if "Margin" in m else ",")
            fig.update_layout(showlegend=False, yaxis_title=None, xaxis_title=None); show(fig)
    st.dataframe(t, hide_index=True, width="stretch", column_config={k: st.column_config.NumberColumn(format="%.1f") for k in t.columns[3:]})
with exp:
    st.caption("Full experiment since launch. The sidebar filters do not apply to this tab.")
    w = pd.read_csv("outputs/weekly_lift.csv").rename(columns={"metric":"Week"})
    fig = px.line(w, x="Week", y="lift_pct", markers=True, title="Extra night orders from free delivery, by week (%)")
    fig.update_traces(line_color=NIGHT, error_y=dict(array=100*(w.ci_high-w["diff"])/w.control, arrayminus=100*(w["diff"]-w.ci_low)/w.control))
    fig.add_hline(y=0, line_dash="dot"); fig.update_layout(yaxis_title="Lift (%)"); show(fig)
    st.dataframe(pd.read_csv("outputs/experiment.csv"), hide_index=True, width="stretch")
with drill:
    a,b = st.columns(2)
    city = a.selectbox("City", sorted(f.city.unique()))
    fc = f[f.city == city]
    store = b.selectbox("Store", sorted(fc.store_id.unique()))
    st.markdown("**Stores in this city**"); st.dataframe(table(fc,"store_id").round(1), hide_index=True, width="stretch")
    st.markdown("**Daily results for this store**"); st.dataframe(table(fc[fc.store_id==store],"date").round(1), hide_index=True, width="stretch")

st.caption("Margin = 22% of (GMV − discount) + delivery fee − rider − packaging − night store cost. Refunds are not deducted. Repeat = share of customers with 2 or more orders in the selection.")
