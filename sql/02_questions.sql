-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv, rank() OVER (ORDER BY sum(gmv-refund) DESC) AS rnk FROM orders WHERE post GROUP BY city ORDER BY rnk;
-- Q3
SELECT round(100.0*avg((period='night')::INT),2) AS night_share_pct FROM orders WHERE post;
-- Q4
SELECT period, round(avg(gmv),2) AS aov FROM orders WHERE post GROUP BY period ORDER BY period;
-- Q5
SELECT period, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE post GROUP BY period ORDER BY period;
-- Q6
WITH v AS (SELECT period, count(*) n, sum(net_rev-rider_cost-packaging) c FROM orders WHERE post GROUP BY period)
SELECT period, round((c - CASE WHEN period='night' THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) AS cm_per_order FROM v ORDER BY period;
-- Q7
WITH v AS (SELECT city, count(*) n, sum(net_rev-rider_cost-packaging) c FROM orders WHERE post AND period='night' GROUP BY city),
s AS (SELECT city, sum(cost) store FROM store_nights GROUP BY city)
SELECT city, round((c-store)/n,2) AS night_cm_per_order FROM v JOIN s USING(city) ORDER BY 2;
-- Q8
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct, count(*) AS night_customers FROM (SELECT customer_id, count(*) n FROM orders WHERE post AND period='night' GROUP BY 1);
-- Q9
SELECT period, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE post GROUP BY period ORDER BY period;
-- Q10
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM uniq) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS utc_raw_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT a.experiment_group grp, a.customer_id, count(o.order_id) n FROM assign a
  LEFT JOIN orders o ON o.customer_id=a.customer_id AND o.post AND o.period='night' GROUP BY ALL),
g AS (SELECT grp, count(*) users, sum(n) night_orders, avg(n) per_user FROM u GROUP BY grp)
SELECT *, round(100*(per_user/max(per_user) FILTER (WHERE grp='control') OVER ()-1),2) AS lift_pct FROM g ORDER BY grp;
