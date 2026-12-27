## Q1

```sql
SELECT count(*) AS delivered_orders FROM orders;
```

```
 delivered_orders
           316981
```

## Q2

```sql
SELECT city, round(sum(gmv-refund),2) AS net_gmv, rank() OVER (ORDER BY sum(gmv-refund) DESC) AS rnk FROM orders WHERE post GROUP BY city ORDER BY rnk;
```

```
     city     net_gmv  rnk
Bengaluru 32123771.74    1
   Mumbai 29164027.49    2
 Gurugram 17017372.66    3
Hyderabad 16815852.52    4
```

## Q3

```sql
SELECT round(100.0*avg((period='night')::INT),2) AS night_share_pct FROM orders WHERE post;
```

```
 night_share_pct
           16.89
```

## Q4

```sql
SELECT period, round(avg(gmv),2) AS aov FROM orders WHERE post GROUP BY period ORDER BY period;
```

```
period    aov
   day 575.30
 night 475.08
```

## Q5

```sql
SELECT period, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE post GROUP BY period ORDER BY period;
```

```
period  on_time_pct
   day        66.58
 night        80.31
```

## Q6

```sql
WITH v AS (SELECT period, count(*) n, sum(net_rev-rider_cost-packaging) c FROM orders WHERE post GROUP BY period)
SELECT period, round((c - CASE WHEN period='night' THEN (SELECT sum(cost) FROM store_nights) ELSE 0 END)/n,2) AS cm_per_order FROM v ORDER BY period;
```

```
period  cm_per_order
   day         97.17
 night        -21.52
```

## Q7

```sql
WITH v AS (SELECT city, count(*) n, sum(net_rev-rider_cost-packaging) c FROM orders WHERE post AND period='night' GROUP BY city),
s AS (SELECT city, sum(cost) store FROM store_nights GROUP BY city)
SELECT city, round((c-store)/n,2) AS night_cm_per_order FROM v JOIN s USING(city) ORDER BY 2;
```

```
     city  night_cm_per_order
Hyderabad              -52.14
 Gurugram              -50.65
   Mumbai               -9.41
Bengaluru               -1.77
```

## Q8

```sql
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct, count(*) AS night_customers FROM (SELECT customer_id, count(*) n FROM orders WHERE post AND period='night' GROUP BY 1);
```

```
 night_repeat_pct  night_customers
            85.72             8968
```

## Q9

```sql
SELECT period, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE post GROUP BY period ORDER BY period;
```

```
period  refund_rate_pct
   day            1.810
 night            2.719
```

## Q10

```sql
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM uniq) AS duplicate_rows_removed;
```

```
 duplicate_rows_removed
                   3702
```

## Q11

```sql
SELECT count(*) AS utc_raw_rows FROM raw WHERE created_at LIKE '%Z';
```

```
 utc_raw_rows
       102224
```

## Q12

```sql
WITH u AS (SELECT a.experiment_group grp, a.customer_id, count(o.order_id) n FROM assign a
  LEFT JOIN orders o ON o.customer_id=a.customer_id AND o.post AND o.period='night' GROUP BY ALL),
g AS (SELECT grp, count(*) users, sum(n) night_orders, avg(n) per_user FROM u GROUP BY grp)
SELECT *, round(100*(per_user/max(per_user) FILTER (WHERE grp='control') OVER ()-1),2) AS lift_pct FROM g ORDER BY grp;
```

```
          grp  users  night_orders  per_user  lift_pct
      control  20902       13589.0  0.650129      0.00
free_delivery  21098       15754.0  0.746706     14.85
```

