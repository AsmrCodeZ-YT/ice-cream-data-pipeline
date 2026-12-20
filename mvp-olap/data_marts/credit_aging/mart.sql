CREATE OR REPLACE VIEW iceberg.credit_aging.v_credit_aging AS
SELECT
    p.id AS purchase_id,
    CAST(p.purchase_date AS DATE) AS purchase_date,
    p.credit_amount,
    COALESCE(s.settled, 0) AS settled_amount,
    p.credit_amount - COALESCE(s.settled, 0) AS outstanding,
    DATE_DIFF('day', CAST(p.purchase_date AS DATE), CURRENT_DATE) AS aging_days,
    CASE
        WHEN DATE_DIFF('day', CAST(p.purchase_date AS DATE), CURRENT_DATE) <= 30 THEN '0-30'
        WHEN DATE_DIFF('day', CAST(p.purchase_date AS DATE), CURRENT_DATE) <= 60 THEN '31-60'
        WHEN DATE_DIFF('day', CAST(p.purchase_date AS DATE), CURRENT_DATE) <= 90 THEN '61-90'
        ELSE '90+'
    END AS aging_bucket
FROM iceberg.credit_aging.purchases p
LEFT JOIN (
    SELECT purchase_id, SUM(amount) AS settled
    FROM iceberg.credit_aging.credit_settlements
    GROUP BY purchase_id
) s ON s.purchase_id = p.id
WHERE p.status = 'active' AND p.credit_amount > 0;
