-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE post GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT round(100.0*avg(night::INT),2) AS night_share_pct FROM orders WHERE post;
-- Q4
SELECT night, round(avg(gmv),2) AS aov FROM orders WHERE post GROUP BY night ORDER BY night DESC;
-- Q5
SELECT night, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE post GROUP BY night ORDER BY night DESC;
-- Q6
WITH m AS (SELECT night, count(*) n, sum(net_revenue-rider_cost-packaging) cm FROM orders WHERE post GROUP BY night)
SELECT night, round((cm - CASE WHEN night THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/n,2) AS cm_per_order FROM m ORDER BY night DESC;
-- Q7
WITH o AS (SELECT city, count(*) n, sum(net_revenue-rider_cost-packaging) cm FROM orders WHERE post AND night GROUP BY city),
     s AS (SELECT city, sum(store_cost) sc FROM store_nights GROUP BY city)
SELECT city, round((cm-sc)/n,2) AS night_cm_per_order FROM o JOIN s USING (city) ORDER BY 2;
-- Q8
WITH c AS (SELECT customer_id, count(*) n FROM orders WHERE post AND night GROUP BY 1)
SELECT round(100.0*avg((n>=2)::INT),2) AS night_repeat_pct FROM c;
-- Q9
SELECT night, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE post GROUP BY night ORDER BY night DESC;
-- Q10
SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE source_system='legacy_pos';
-- Q12
WITH u AS (SELECT experiment_group grp, count(*) users FROM read_csv('data/experiment_assignment.csv') GROUP BY 1),
     n AS (SELECT grp, count(*) orders FROM orders WHERE post AND night GROUP BY 1),
     r AS (SELECT grp, orders*1.0/users AS per_user FROM u JOIN n USING (grp))
SELECT grp, round(per_user,4) AS night_orders_per_user,
  round(100*(per_user/(SELECT per_user FROM r WHERE grp='control')-1),2) AS lift_pct FROM r ORDER BY grp;
