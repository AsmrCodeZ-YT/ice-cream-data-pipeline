CREATE OR REPLACE VIEW iceberg.item_performance.v_dim_items AS
SELECT
    id AS item_id,
    name,
    unit,
    current_stock,
    avg_cost,
    last_price,
    sale_price,
    is_active,
    created_at
FROM iceberg.item_performance.items;

CREATE OR REPLACE VIEW iceberg.item_performance.v_item_performance AS
SELECT
    pi.item_id,
    MAX(pi.item_name) AS item_name,
    MAX(pi.unit) AS unit,
    COUNT(DISTINCT pi.purchase_id) AS num_purchases,
    SUM(pi.quantity) AS total_qty,
    SUM(pi.line_total) AS total_cost,
    AVG(pi.unit_price) AS avg_unit_price,
    MIN(pi.unit_price) AS min_unit_price,
    MAX(pi.unit_price) AS max_unit_price,
    MAX(CAST(p.purchase_date AS DATE)) AS last_purchase_date
FROM iceberg.item_performance.purchase_items pi
JOIN iceberg.item_performance.purchases p
    ON p.id = pi.purchase_id
WHERE p.status = 'active'
GROUP BY pi.item_id;
