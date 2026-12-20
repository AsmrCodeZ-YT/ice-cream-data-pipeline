
CREATE OR REPLACE VIEW iceberg.reporting.vw_sales_performance AS

SELECT
    -- Date dimensions
    sale_date,
    YEAR(sale_date) AS sale_year,
    MONTH(sale_date) AS sale_month,

    DATE_FORMAT(
        CAST(sale_date AS TIMESTAMP),
        '%Y-%m'
    ) AS year_month,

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

    -- Sales metrics
    num_purchases,
    num_line_items,
    total_revenue,
    cash_revenue,
    credit_revenue,
    avg_line_value,

    -- Derived metrics
    CAST(total_revenue AS DOUBLE)
        / NULLIF(num_purchases, 0)
        AS average_order_value,

    CAST(num_line_items AS DOUBLE)
        / NULLIF(num_purchases, 0)
        AS items_per_order,

    -- Payment distribution
    100.0 * cash_revenue
        / NULLIF(total_revenue, 0)
        AS cash_percentage,

    100.0 * credit_revenue
        / NULLIF(total_revenue, 0)
        AS credit_percentage

FROM iceberg.mart.daily_sales;
