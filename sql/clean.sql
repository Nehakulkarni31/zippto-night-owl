CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', header=true,
  types={'created_at':'VARCHAR','promo_code':'VARCHAR'});

-- 1. one timezone: legacy_pos stamps UTC ('...Z'), app stamps IST. 2. one spelling per city
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  replace(replace(created_at,'T',' '),'Z','')::TIMESTAMP
    + CASE WHEN source_system='legacy_pos' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts
FROM raw;

-- 3. duplicates: same order_id + status (also catches app/legacy copies of one order)
CREATE OR REPLACE TABLE dedup AS SELECT * FROM std
QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system)=1;

-- 4. test orders
CREATE OR REPLACE TABLE valid AS SELECT * FROM dedup WHERE NOT is_test;

-- 5. refunds are negative rows 'ID-R': roll them up onto the original order
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, sum(-gmv) AS refund
FROM valid WHERE status='REFUNDED' GROUP BY 1;

CREATE OR REPLACE TABLE orders AS
SELECT v.order_id, customer_id, store_id, city, ts, gmv, discount, delivery_fee,
  promised_minutes, delivered_minutes, coalesce(refund,0) AS refund,
  hour(ts)<4 AS night, ts>=TIMESTAMP '2026-09-28' AS post,
  e.experiment_group AS grp,
  (0.22*(gmv-discount)+delivery_fee)::DOUBLE AS net_revenue,
  r.rider_cost_per_order::DOUBLE AS rider_cost, 7.0::DOUBLE AS packaging
FROM valid v
LEFT JOIN refunds USING (order_id)
LEFT JOIN read_csv('data/experiment_assignment.csv') e USING (customer_id)
LEFT JOIN read_csv('data/cost_rider_by_hour.csv') r ON r.hour=hour(v.ts)
WHERE status='DELIVERED';

-- every night-enabled store x every night since launch, so empty nights are still charged
CREATE OR REPLACE TABLE store_nights AS
SELECT store_id, city, d::DATE AS night_date, 2300.0::DOUBLE AS store_cost
FROM read_csv('data/stores.csv'),
  generate_series(DATE '2026-09-28', (SELECT max(ts)::DATE FROM orders), INTERVAL 1 DAY) t(d)
WHERE night_enabled;
