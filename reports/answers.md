# Zippto Night Owl: 12 answers

## Q1 Delivered orders, all 16 weeks
```
 delivered_orders
           316981
```
```sql
SELECT COUNT(*) AS delivered_orders FROM v;
```

## Q2 Net GMV by city since launch
```
     city     net_gmv
Bengaluru 32123771.74
   Mumbai 29164027.49
 Gurugram 17017372.66
Hyderabad 16815852.52
```
```sql
SELECT city, ROUND(SUM(gmv-refund),2) AS net_gmv FROM v WHERE since_launch=1 GROUP BY city ORDER BY net_gmv DESC;
```

## Q3 Night share since launch
```
 night_share_pct  night_orders  orders
           16.89         29343  173726
```
```sql
SELECT ROUND(100.0*AVG(is_night),2) AS night_share_pct, SUM(is_night) AS night_orders, COUNT(*) AS orders FROM v WHERE since_launch=1;
```

## Q4 AOV
```
 is_night    aov
        0 575.30
        1 475.08
```
```sql
SELECT is_night, ROUND(AVG(gmv),2) AS aov FROM v WHERE since_launch=1 GROUP BY is_night;
```

## Q5 On-time %
```
 is_night  on_time_pct
        0        66.58
        1        80.31
```
```sql
SELECT is_night, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM v WHERE since_launch=1 GROUP BY is_night;
```

## Q6 Contribution margin per order (night includes all store-night cost)
```
 is_night  cm_per_order  before_store_cost
        0         97.17              97.17
        1        -21.52              48.71
```
```sql
SELECT is_night, ROUND((SUM(variable_cm) - CASE WHEN is_night=1 THEN (SELECT SUM(cost) FROM store_cost) ELSE 0 END)/COUNT(*),2) AS cm_per_order,
  ROUND(AVG(variable_cm),2) AS before_store_cost
FROM v WHERE since_launch=1 GROUP BY is_night;
```

## Q7 Night CM per order by city
```
     city  night_cm_per_order  night_orders  total_night_cm
Hyderabad              -52.14          5061       -263896.0
 Gurugram              -50.65          5239       -265380.0
   Mumbai               -9.41          8973        -84422.0
Bengaluru               -1.77         10070        -17816.0
```
```sql
SELECT v.city, ROUND((SUM(variable_cm)-s.cost)/COUNT(*),2) AS night_cm_per_order, COUNT(*) AS night_orders,
  ROUND(SUM(variable_cm)-s.cost,0) AS total_night_cm
FROM v JOIN store_cost s ON s.city=v.city WHERE since_launch=1 AND is_night=1 GROUP BY v.city ORDER BY night_cm_per_order;
```

## Q8 Night repeat rate
```
 repeat_pct  repeaters  night_customers
      85.72       7687             8968
```
```sql
SELECT ROUND(100.0*SUM(n>=2)/COUNT(*),2) AS repeat_pct, SUM(n>=2) AS repeaters, COUNT(*) AS night_customers
FROM (SELECT customer_id, COUNT(*) n FROM v WHERE since_launch=1 AND is_night=1 GROUP BY customer_id);
```

## Q9 Refund rate (by the ORIGINAL order's time)
```
 is_night  refund_rate_pct
        0            1.810
        1            2.719
```
```sql
SELECT is_night, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM v WHERE since_launch=1 GROUP BY is_night;
```

## Q10 Duplicate rows removed (from pipeline log)
```
 rows
 3702
```
```sql
SELECT rows FROM cleaning_log WHERE step='duplicate rows removed';
```

## Q11 Raw UTC rows
```
  rows
102224
```
```sql
SELECT rows FROM cleaning_log WHERE step='rows stamped in UTC';
```

## Q12 Night orders per ASSIGNED user (users with zero orders stay in the denominator)
```
            g  users  orders  night_orders_per_user  lift_pct
      control  20902   13589                 0.6501      0.00
free_delivery  21098   15754                 0.7467     14.85
```
```sql
WITH u AS (SELECT e.experiment_group g, e.customer_id, COUNT(v.order_id) n FROM experiment e
  LEFT JOIN v ON v.customer_id=e.customer_id AND v.is_night=1 AND v.since_launch=1 GROUP BY 1,2),
m AS (SELECT g, AVG(n) per_user, COUNT(*) users, SUM(n) orders FROM u GROUP BY g)
SELECT g, users, orders, ROUND(per_user,4) AS night_orders_per_user,
  ROUND(100.0*(per_user/(SELECT per_user FROM m WHERE g='control')-1),2) AS lift_pct FROM m;
```