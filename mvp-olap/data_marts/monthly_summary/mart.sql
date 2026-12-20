CREATE OR REPLACE VIEW iceberg.monthly_summary.v_monthly_summary AS
SELECT
    DATE_TRUNC('month', CAST(p.purchase_date AS DATE)) AS month,
    COUNT(DISTINCT p.id) AS num_purchases,
    SUM(pi.line_total) AS total_revenue,
    SUM(CASE WHEN pi.payment_type = 'cash' THEN pi.line_total ELSE 0 END) AS cash_revenue,
    SUM(CASE WHEN pi.payment_type = 'credit' THEN pi.line_total ELSE 0 END) AS credit_revenue,
    AVG(pi.line_total) AS avg_line_value
FROM iceberg.monthly_summary.purchases p
JOIN iceberg.monthly_summary.purchase_items pi
    ON pi.purchase_id = p.id
WHERE p.status = 'active'
GROUP BY 1;
