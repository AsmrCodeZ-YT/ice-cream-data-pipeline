CREATE OR REPLACE VIEW iceberg.sales_star_schema.v_purchase_ledger AS
SELECT
    f.order_id,
    f.order_line,
    d.full_date,
    p.product_name,
    p.category,
    f.quantity,
    f.unit_price,
    f.gross_amount,
    f.discount_amount,
    f.net_amount,
    f.profit_amount,
    c.full_name AS customer_name,
    c.loyalty_tier,
    e.full_name AS employee_name,
    m.method_name AS payment_method,
    f.created_at
FROM iceberg.sales_star_schema.fact_sales f
JOIN iceberg.sales_star_schema.dim_date d
    ON f.date_key = d.date_key
JOIN iceberg.sales_star_schema.dim_product p
    ON f.product_key = p.product_key
LEFT JOIN iceberg.sales_star_schema.dim_customer c
    ON f.customer_key = c.customer_key
JOIN iceberg.sales_star_schema.dim_employee e
    ON f.employee_key = e.employee_key
JOIN iceberg.sales_star_schema.dim_payment_method m
    ON f.payment_key = m.payment_key;

CREATE OR REPLACE VIEW iceberg.sales_star_schema.v_daily_sales AS
SELECT
    d.full_date,
    COUNT(DISTINCT f.order_id) AS orders,
    SUM(f.quantity) AS units,
    SUM(f.net_amount) AS revenue,
    SUM(f.profit_amount) AS profit
FROM iceberg.sales_star_schema.fact_sales f
JOIN iceberg.sales_star_schema.dim_date d
    ON f.date_key = d.date_key
GROUP BY d.full_date;

CREATE OR REPLACE VIEW iceberg.sales_star_schema.v_product_performance AS
SELECT
    p.product_name,
    p.category,
    SUM(f.quantity) AS units_sold,
    SUM(f.net_amount) AS revenue,
    SUM(f.profit_amount) AS profit
FROM iceberg.sales_star_schema.fact_sales f
JOIN iceberg.sales_star_schema.dim_product p
    ON f.product_key = p.product_key
GROUP BY p.product_name, p.category;
