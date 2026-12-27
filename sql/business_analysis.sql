-- Q1 Delivered orders, all 16 weeks
SELECT COUNT(*) AS delivered_orders FROM v;
-- Q2 Net GMV by city since launch
SELECT city, ROUND(SUM(gmv-refund),2) AS net_gmv FROM v WHERE since_launch=1 GROUP BY city ORDER BY net_gmv DESC;
-- Q3 Night share since launch
SELECT ROUND(100.0*AVG(is_night),2) AS night_share_pct, SUM(is_night) AS night_orders, COUNT(*) AS orders FROM v WHERE since_launch=1;
-- Q4 AOV
SELECT is_night, ROUND(AVG(gmv),2) AS aov FROM v WHERE since_launch=1 GROUP BY is_night;
-- Q5 On-time %
SELECT is_night, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM v WHERE since_launch=1 GROUP BY is_night;
-- Q6 Contribution margin per order (night includes all store-night cost)
SELECT is_night, ROUND((SUM(variable_cm) - CASE WHEN is_night=1 THEN (SELECT SUM(cost) FROM store_cost) ELSE 0 END)/COUNT(*),2) AS cm_per_order,
  ROUND(AVG(variable_cm),2) AS before_store_cost
FROM v WHERE since_launch=1 GROUP BY is_night;
-- Q7 Night CM per order by city
SELECT v.city, ROUND((SUM(variable_cm)-s.cost)/COUNT(*),2) AS night_cm_per_order, COUNT(*) AS night_orders,
  ROUND(SUM(variable_cm)-s.cost,0) AS total_night_cm
FROM v JOIN store_cost s ON s.city=v.city WHERE since_launch=1 AND is_night=1 GROUP BY v.city ORDER BY night_cm_per_order;
-- Q8 Night repeat rate
SELECT ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS repeat_pct, SUM(n>=2) AS repeaters, COUNT(*) AS night_customers
FROM (SELECT customer_id, COUNT(*) n FROM v WHERE since_launch=1 AND is_night=1 GROUP BY customer_id);
-- Q9 Refund rate (by the ORIGINAL order's time)
SELECT is_night, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM v WHERE since_launch=1 GROUP BY is_night;
-- Q10 Duplicate rows removed (from pipeline log)
SELECT rows FROM cleaning_log WHERE step='duplicate rows removed';
-- Q11 Raw UTC rows
SELECT rows FROM cleaning_log WHERE step='rows stamped in UTC';
-- Q12 Night orders per ASSIGNED user (users with zero orders stay in the denominator)
WITH u AS (SELECT e.experiment_group g, e.customer_id, COUNT(v.order_id) n FROM experiment e
  LEFT JOIN v ON v.customer_id=e.customer_id AND v.is_night=1 AND v.since_launch=1 GROUP BY 1,2),
m AS (SELECT g, AVG(n) per_user, COUNT(*) users, SUM(n) orders FROM u GROUP BY g)
SELECT g, users, orders, ROUND(per_user,4) AS night_orders_per_user,
  ROUND(100.0*(per_user/(SELECT per_user FROM m WHERE g='control')-1),2) AS lift_pct FROM m;
