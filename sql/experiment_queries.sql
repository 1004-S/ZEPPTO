-- Night orders, order value and variable margin by experiment group, since launch
SELECT e.experiment_group, COUNT(*) AS night_orders, ROUND(AVG(v.gmv),2) AS aov,
       ROUND(AVG(v.variable_cm),2) AS variable_cm_per_order
FROM v JOIN experiment e USING(customer_id)
WHERE v.is_night=1 AND v.since_launch=1 GROUP BY 1;
-- Weekly night orders by group (week 1 starts 28 Sep)
SELECT CAST((julianday(date(v.created_ist)) - julianday('2026-09-28'))/7 AS INT)+1 AS week,
       e.experiment_group, COUNT(*) AS night_orders
FROM v JOIN experiment e USING(customer_id)
WHERE v.is_night=1 AND v.since_launch=1 GROUP BY 1,2;
