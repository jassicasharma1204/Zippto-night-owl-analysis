-- Run with DuckDB from a folder containing data/*.csv
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', header=true,
  types={'created_at':'VARCHAR','promo_code':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS FROM read_csv('data/stores.csv');
CREATE OR REPLACE TABLE customers AS FROM read_csv('data/customers.csv');
CREATE OR REPLACE TABLE assign AS FROM read_csv('data/experiment_assignment.csv');
CREATE OR REPLACE TABLE rider_cost AS FROM read_csv('data/cost_rider_by_hour.csv');

-- 1. timestamps -> IST (legacy_pos is UTC, trailing Z); 2. city spellings; refund id suffix
CREATE OR REPLACE TABLE std AS
SELECT * REPLACE (
  CASE WHEN created_at LIKE '%Z'
       THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
       ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS created_at,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city),
  regexp_replace(order_id,'-R$','') AS base_id
FROM raw;

-- 3. one row per order_id (refunds carry '<id>-R', so they stay separate); 4. drop test orders
CREATE OR REPLACE TABLE uniq AS SELECT * FROM std
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system) = 1;
CREATE OR REPLACE TABLE dedup AS SELECT * FROM uniq WHERE NOT is_test;

-- 5. one row per delivered order, refunds attached to the original order's time
CREATE OR REPLACE TABLE orders AS
WITH r AS (SELECT base_id, -sum(gmv) AS refund FROM dedup WHERE status='REFUNDED' GROUP BY 1)
SELECT d.order_id, d.customer_id, d.store_id, d.city, d.created_at, d.gmv, d.discount, d.delivery_fee,
  d.promo_code, d.promised_minutes, d.delivered_minutes,
  coalesce(r.refund,0) AS refund,
  hour(d.created_at) AS hr,
  CASE WHEN hour(d.created_at) < 4 THEN 'night' ELSE 'day' END AS period,
  d.created_at >= TIMESTAMP '2026-09-28' AS post,
  1 + date_diff('day', DATE '2026-08-03', d.created_at::DATE)//7 AS week,
  a.experiment_group AS grp,
  0.22*(d.gmv-d.discount) + d.delivery_fee AS net_rev,
  c.rider_cost_per_order AS rider_cost,
  7.0 AS packaging
FROM dedup d
LEFT JOIN r ON r.base_id = d.order_id
LEFT JOIN assign a USING (customer_id)
LEFT JOIN rider_cost c ON c.hour = hour(d.created_at)
WHERE d.status='DELIVERED';

-- 6. night store cost: every night-enabled store, every night since launch
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, t.d::DATE AS night, 2300.0 AS cost
FROM stores s, range(TIMESTAMP '2026-09-28',
   (SELECT max(created_at)::DATE FROM orders)::TIMESTAMP + INTERVAL 1 DAY, INTERVAL 1 DAY) t(d)
WHERE s.night_enabled;
