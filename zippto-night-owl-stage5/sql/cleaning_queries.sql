-- Checks to run on data/processed/zippto.db after cleaning. Each should return 0.
SELECT COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_orders FROM orders;
SELECT COUNT(*) AS test_orders FROM orders WHERE is_test = 1;
SELECT COUNT(*) AS bad_city FROM orders WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad');
SELECT COUNT(*) AS refunds_without_order FROM refunds WHERE order_id NOT IN (SELECT order_id FROM orders);
