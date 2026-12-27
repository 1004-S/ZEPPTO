-- One row per delivered order with refund and variable contribution margin
DROP VIEW IF EXISTS v;
CREATE VIEW v AS
SELECT o.*, COALESCE(r.amt,0) AS refund,
  c.gross_margin_on_goods*(o.gmv-o.discount) + o.delivery_fee AS net_revenue,
  c.gross_margin_on_goods*(o.gmv-o.discount) + o.delivery_fee
    - rc.rider_cost_per_order - c.packaging_cost_per_order AS variable_cm
FROM orders o
JOIN rider_cost rc ON rc.hour=o.hour
CROSS JOIN costs c
LEFT JOIN (SELECT order_id, SUM(refund_amount) amt FROM refunds GROUP BY order_id) r USING(order_id);
-- Night store cost: every night-enabled store, every night since launch, even with zero orders
DROP VIEW IF EXISTS store_cost;
CREATE VIEW store_cost AS
SELECT s.city, COUNT(*) AS stores, n.nights,
  COUNT(*)*n.nights*c.night_store_cost_per_store_per_night_inr AS cost
FROM stores s
CROSS JOIN (SELECT COUNT(DISTINCT date(created_ist)) nights FROM orders WHERE since_launch=1) n
CROSS JOIN costs c
WHERE s.night_enabled=1 GROUP BY s.city;
