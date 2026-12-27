"""Run from repo root: python analysis.py  (builds outputs/ tables used by the report and dashboard)"""
import duckdb, json, numpy as np, pandas as pd, os
from scipy import stats
os.makedirs('outputs',exist_ok=True)
c=duckdb.connect(); c.execute(open('sql/01_clean.sql').read())
q=lambda s:c.sql(s).df()
ans=[]
for block in open('sql/02_questions.sql').read().split('-- Q')[1:]:
    n,sql=block.split('\n',1); df=q(sql); ans.append((int(n),sql.strip(),df))
    print('Q'+n); print(df.to_string(index=False))
with open('outputs/answers.md','w') as f:
    for n,sql,df in ans:
        f.write(f"## Q{n}\n\n```sql\n{sql}\n```\n\n```\n{df.to_string(index=False)}\n```\n\n")
# unit economics: store cost spread over that store-night's orders; empty store-nights kept
ue=q("""WITH o AS (SELECT store_id,city,created_at::DATE night,hr,net_rev,rider_cost,packaging,period,post FROM orders WHERE post),
 n AS (SELECT store_id,night,count(*) k FROM o WHERE period='night' GROUP BY ALL)
 SELECT o.city, CASE WHEN hr<4 THEN '00-04' WHEN hr<6 THEN '04-06' WHEN hr<12 THEN '06-12' WHEN hr<18 THEN '12-18' WHEN hr<22 THEN '18-22' ELSE '22-24' END band,
 count(*) orders, avg(net_rev) net_rev, avg(rider_cost) rider, avg(packaging) packaging,
 avg(CASE WHEN period='night' THEN 2300.0/n.k ELSE 0 END) store
 FROM o LEFT JOIN n ON n.store_id=o.store_id AND n.night=o.night GROUP BY ALL ORDER BY band,city""")
# add cost of store-nights with no orders
empty=q("""SELECT s.city,count(*) empty_nights,sum(cost) AS cost FROM store_nights s LEFT JOIN
 (SELECT DISTINCT store_id,created_at::DATE night FROM orders WHERE period='night') o USING(store_id,night) WHERE o.store_id IS NULL GROUP BY 1""")
for _,r in empty.iterrows():
    m=(ue.city==r.city)&(ue.band=='00-04'); ue.loc[m,'store']+=r.cost/ue.loc[m,'orders']
ue['cm']=ue.net_rev-ue.rider-ue.packaging-ue.store
ue.to_csv('outputs/unit_economics.csv',index=False); print(ue.round(2).to_string()); print('empty',empty)
print(q("SELECT week,period,count(*) n,count(DISTINCT customer_id) u,avg(gmv) FROM orders WHERE post GROUP BY ALL ORDER BY period DESC,week").to_string())
# experiment
u=q("""SELECT a.customer_id,a.experiment_group grp,cu.city,date_diff('day',cu.signup_date,DATE '2026-09-28') tenure,
 count(*) FILTER (WHERE post AND period='night') night_n, count(*) FILTER (WHERE post AND period='day') day_n,
 count(*) FILTER (WHERE post) all_n, count(*) FILTER (WHERE NOT post) pre_n,
 coalesce(sum(gmv) FILTER (WHERE post AND period='night'),0) night_gmv,
 coalesce(sum(net_rev-rider_cost-packaging) FILTER (WHERE post AND period='night'),0) night_cm,
 coalesce(sum(net_rev-rider_cost-packaging) FILTER (WHERE post),0) all_cm,
 coalesce(sum(net_rev-rider_cost-packaging-refund) FILTER (WHERE post),0) all_cm_ref
 FROM assign a JOIN customers cu USING(customer_id) LEFT JOIN orders o USING(customer_id) GROUP BY ALL""")
u['conv']=(u.night_n>0).astype(float)
T,C=u[u.grp=='free_delivery'],u[u.grp=='control']
rows=[]
def test(name,a,b):
    a,b=np.asarray(a,float),np.asarray(b,float); d=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    rows.append((name,a.mean(),b.mean(),d,d-1.96*se,d+1.96*se,100*d/b.mean(),2*stats.norm.sf(abs(d/se))))
for n,k in [('Night conversion (share of users)','conv'),('Night orders per user','night_n'),('Day orders per user','day_n'),('All orders per user','all_n'),
  ('Night variable CM per user (Rs)','night_cm'),('All variable CM per user (Rs)','all_cm'),('All CM per user after refunds (Rs)','all_cm_ref')]: test(n,T[k],C[k])
# AOV: ratio metric, delta method clustered by user
def ratio(g):
    x,y=g.night_gmv.values,g.night_n.values; r=x.sum()/y.sum(); return r,np.var(x-r*y,ddof=1)/len(x)/y.mean()**2
(a,va),(b,vb)=ratio(T),ratio(C); d=a-b; se=np.sqrt(va+vb)
rows.append(('Night AOV (Rs)',a,b,d,d-1.96*se,d+1.96*se,100*d/b,2*stats.norm.sf(abs(d/se))))
bal=[]
for n,k in [('Pre-launch orders per user','pre_n'),('Tenure (days)','tenure')]+[(f'Share {x}',None) for x in sorted(u.city.unique())]:
    if k: test(n,T[k],C[k])
    else: test(n,T.city==n[6:],C.city==n[6:])
    bal.append(rows.pop())
cols=['metric','free','control','diff','ci_low','ci_high','lift_pct','p']
pd.DataFrame(rows,columns=cols).to_csv('outputs/experiment.csv',index=False); pd.DataFrame(bal,columns=cols).to_csv('outputs/balance.csv',index=False)
print(pd.DataFrame(rows,columns=cols).to_string()); print(pd.DataFrame(bal,columns=cols).to_string())
print('SRM',len(T),len(C),stats.chisquare([len(T),len(C)]).pvalue)
wk=[]
for w in range(9,17):
    x=q(f"""SELECT a.customer_id,a.experiment_group grp,count(o.order_id) n FROM assign a LEFT JOIN orders o ON o.customer_id=a.customer_id AND week={w} AND period='night' GROUP BY ALL""")
    rows=[]; test(f'{w}',x[x.grp=='free_delivery'].n,x[x.grp=='control'].n); wk.append(rows[0])
wk=pd.DataFrame(wk,columns=cols); wk.to_csv('outputs/weekly_lift.csv',index=False); print(wk.to_string())
s=stats.linregress(wk.metric.astype(int),wk.lift_pct); print('trend slope',s.slope,s.pvalue)
# habit check: day orders pre vs post, night adopters vs others (not causal: self-selected)
u['adopter']=u.night_n>0
h=u.groupby('adopter')[['pre_n','day_n','night_n']].mean(); h['users']=u.groupby('adopter').size(); h.to_csv('outputs/habit.csv'); print(h)
# compact order file for the dashboard
c.execute("""COPY (SELECT customer_id,city,week,hr,period,coalesce(grp,'unassigned') grp,created_at::DATE date,store_id,gmv,refund,
 (delivered_minutes<=promised_minutes)::INT on_time, net_rev-rider_cost-packaging var_cm,
 CASE WHEN post AND period='night' THEN 2300.0/count(*) OVER (PARTITION BY store_id,created_at::DATE,period) ELSE 0 END store_cost FROM orders) TO 'outputs/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)""")
c.execute("COPY store_nights TO 'outputs/store_nights.csv' (HEADER)")

# scenario: everyone pays the Rs 25 night fee, demand = control group's last 4 weeks (13-16)
sc=q("""WITH ctl AS (SELECT city,count(*) k,avg(net_rev-rider_cost-packaging) m FROM orders WHERE period='night' AND grp='control' AND week>=13 GROUP BY 1),
 n AS (SELECT count(*) FILTER (WHERE experiment_group='control') nc, count(*) na FROM assign)
 SELECT city, k*na*1.0/nc/28/4 orders_per_store_night, m var_cm, 2300/m breakeven_orders,
 k*na*1.0/nc/28/4*m-2300 profit_per_store_night_4stores, k*na*1.0/nc/28/2*m-2300 profit_per_store_night_2stores FROM ctl,n ORDER BY city""")
sc.to_csv('outputs/scenario.csv',index=False); print(sc.round(1).to_string())
# 4-week night forecast: city x weekday mean of control-rate demand (fee restored); holdout = weeks 15-16
d=q("""SELECT city,created_at::DATE d,week,count(*) FILTER (WHERE grp='control') *(SELECT count(*)*1.0/count(*) FILTER (WHERE experiment_group='control') FROM assign) y
 FROM orders WHERE post AND period='night' GROUP BY ALL""")
d['d']=pd.to_datetime(d.d); d['dow']=d.d.dt.dayofweek
m=d[d.week.between(11,14)].groupby(['city','dow']).y.mean(); h=d[d.week>=15].join(m.rename('f'),on=['city','dow'])
t=h.groupby('d')[['y','f']].sum(); mape=float((abs(t.y-t.f)/t.y).mean()*100)
m=d[d.week>=13].groupby(['city','dow']).y.mean()
fut=pd.DataFrame([(x,c_,m[(c_,x.dayofweek)]) for x in pd.date_range('2026-11-23',periods=28) for c_ in sorted(d.city.unique())],columns=['date','city','night_orders'])
fut.to_csv('outputs/night_forecast.csv',index=False)
print('mape',mape); print(fut.groupby('city').night_orders.sum())
json.dump({'forecast_mape':mape},open('outputs/meta.json','w'))
