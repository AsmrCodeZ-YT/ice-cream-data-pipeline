CREATE OR REPLACE VIEW iceberg.stock_balance.v_stock_balance AS
SELECT
    item_id,
    SUM(CASE WHEN type = 'purchase' THEN quantity ELSE 0 END) AS total_purchased,
    SUM(CASE WHEN type = 'reversal' THEN -quantity ELSE 0 END) AS total_reversed,
    SUM(quantity) AS net_movement,
    COUNT(*) AS num_movements
FROM iceberg.stock_balance.stock_movements
GROUP BY item_id;
