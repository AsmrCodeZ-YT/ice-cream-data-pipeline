CREATE OR REPLACE VIEW iceberg.daily_sales.v_daily_sales AS
SELECT
    CAST(p.purchase_date AS DATE) AS sale_date,
    COUNT(DISTINCT p.id) AS num_purchases,
    COUNT(pi.id) AS num_line_items,
    SUM(pi.line_total) AS total_revenue,
    SUM(CASE WHEN pi.payment_type = 'cash' THEN pi.line_total ELSE 0 END) AS cash_revenue,
    SUM(CASE WHEN pi.payment_type = 'credit' THEN pi.line_total ELSE 0 END) AS credit_revenue,
    AVG(pi.line_total) AS avg_line_value
FROM iceberg.daily_sales.purchases p
JOIN iceberg.daily_sales.purchase_items pi
    ON pi.purchase_id = p.id
WHERE p.status = 'active'
GROUP BY 1;

CREATE OR REPLACE VIEW iceberg.daily_sales.v_sales_performance AS
SELECT
    sale_date,
    YEAR(sale_date) AS sale_year,
    MONTH(sale_date) AS sale_month,
    DATE_FORMAT(CAST(sale_date AS TIMESTAMP), '%Y-%m') AS year_month,
    DAY_OF_WEEK(sale_date) AS day_of_week,
    CASE DAY_OF_WEEK(sale_date)
        WHEN 1 THEN 'Monday'
        WHEN 2 THEN 'Tuesday'
        WHEN 3 THEN 'Wednesday'
        WHEN 4 THEN 'Thursday'
        WHEN 5 THEN 'Friday'
        WHEN 6 THEN 'Saturday'
        WHEN 7 THEN 'Sunday'
    END AS day_name,
    num_purchases,
    num_line_items,
    total_revenue,
    cash_revenue,
    credit_revenue,
    avg_line_value,
    CAST(total_revenue AS DOUBLE) / NULLIF(num_purchases, 0) AS average_order_value,
    CAST(num_line_items AS DOUBLE) / NULLIF(num_purchases, 0) AS items_per_order,
    100.0 * cash_revenue / NULLIF(total_revenue, 0) AS cash_percentage,
    100.0 * credit_revenue / NULLIF(total_revenue, 0) AS credit_percentage
FROM iceberg.daily_sales.v_daily_sales;
