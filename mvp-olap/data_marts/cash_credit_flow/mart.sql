CREATE OR REPLACE VIEW iceberg.cash_credit_flow.v_cash_credit_flow AS
SELECT
    CAST(purchase_date AS DATE) AS day,
    SUM(cash_amount) AS cash,
    SUM(credit_amount) AS credit,
    SUM(total) AS total,
    ROUND(100.0 * SUM(credit_amount) / NULLIF(SUM(total), 0), 2) AS credit_pct
FROM iceberg.cash_credit_flow.purchases
WHERE status = 'active'
GROUP BY 1;
