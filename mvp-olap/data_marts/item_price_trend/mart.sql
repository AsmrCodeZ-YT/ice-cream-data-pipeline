CREATE OR REPLACE VIEW iceberg.item_price_trend.v_item_price_trend AS
SELECT
    item_id,
    CAST(DATE_TRUNC('month', CAST(recorded_at AS TIMESTAMP(6))) AS TIMESTAMP(6)) AS month,
    AVG(price) AS avg_price,
    MIN(price) AS min_price,
    MAX(price) AS max_price,
    COUNT(*) AS num_purchases
FROM iceberg.item_price_trend.price_history
GROUP BY 1, 2;
