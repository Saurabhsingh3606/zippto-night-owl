
-- ZIPPTO NIGHT OWL ANALYSIS
-- Source table: orders

-- 1. Total records and unique orders
SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT order_id) AS unique_orders
FROM orders;


-- 2. Orders by city
SELECT
    city,
    COUNT(*) AS total_orders,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM orders
WHERE status = 'DELIVERED'
  AND is_test = FALSE
GROUP BY city
ORDER BY total_gmv DESC;


-- 3. Order status distribution
SELECT
    status,
    COUNT(*) AS order_count
FROM orders
GROUP BY status
ORDER BY order_count DESC;


-- 4. Average delivery time by city
SELECT
    city,
    ROUND(AVG(delivered_minutes), 2) AS avg_delivery_minutes,
    ROUND(AVG(promised_minutes), 2) AS avg_promised_minutes
FROM orders
WHERE status = 'DELIVERED'
  AND is_test = FALSE
GROUP BY city
ORDER BY avg_delivery_minutes;


-- 5. On-time delivery percentage by city
SELECT
    city,
    COUNT(*) AS delivered_orders,
    ROUND(
        100.0 * SUM(
            CASE
                WHEN delivered_minutes <= promised_minutes THEN 1
                ELSE 0
            END
        ) / COUNT(*), 2
    ) AS on_time_percentage
FROM orders
WHERE status = 'DELIVERED'
  AND is_test = FALSE
GROUP BY city
ORDER BY on_time_percentage DESC;


-- 6. Discount and delivery fee analysis
SELECT
    city,
    ROUND(SUM(discount), 2) AS total_discount,
    ROUND(SUM(delivery_fee), 2) AS total_delivery_fee,
    COUNT(*) AS total_orders
FROM orders
WHERE status = 'DELIVERED'
  AND is_test = FALSE
GROUP BY city
ORDER BY total_discount DESC;


-- 7. Day vs Night performance
-- Night: 00:00 to 03:59 IST
-- Day: 04:00 to 23:59 IST
-- App timestamps are IST; legacy POS timestamps are UTC.

WITH cleaned_orders AS (
    SELECT
        order_id,
        city,
        status,
        gmv,
        discount,
        delivery_fee,
        is_test,
        CASE
            WHEN source_system = 'legacy_pos'
                THEN CONVERT_TZ(
                    STR_TO_DATE(
                        LEFT(created_at, 19),
                        '%Y-%m-%dT%H:%i:%s'
                    ),
                    '+00:00',
                    '+05:30'
                )
            ELSE STR_TO_DATE(
                LEFT(created_at, 19),
                '%Y-%m-%dT%H:%i:%s'
            )
        END AS ist_time
    FROM orders
),
classified_orders AS (
    SELECT *,
        CASE
            WHEN HOUR(ist_time) < 4 THEN 'Night'
            ELSE 'Day'
        END AS hour_band
    FROM cleaned_orders
    WHERE status = 'DELIVERED'
      AND is_test = FALSE
)
SELECT
    hour_band,
    COUNT(*) AS total_orders,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 2) AS average_order_value,
    ROUND(AVG(delivery_fee), 2) AS average_delivery_fee
FROM classified_orders
GROUP BY hour_band
ORDER BY hour_band;

-- 8. Experiment performance: Control vs Free Delivery
-- Requires experiment_assignment table.

WITH customer_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS total_orders,
        SUM(gmv) AS total_gmv,
        SUM(discount) AS total_discount,
        SUM(delivery_fee) AS total_delivery_fee
    FROM orders
    WHERE status = 'DELIVERED'
      AND is_test = FALSE
    GROUP BY customer_id
)
SELECT
    ea.experiment_group,
    COUNT(DISTINCT ea.customer_id) AS assigned_users,
    COUNT(DISTINCT co.customer_id) AS converted_users,
    COALESCE(SUM(co.total_orders), 0) AS total_orders,
    ROUND(COALESCE(SUM(co.total_gmv), 0), 2) AS total_gmv,
    ROUND(
        100.0 * COUNT(DISTINCT co.customer_id)
        / COUNT(DISTINCT ea.customer_id), 2
    ) AS conversion_percentage,
    ROUND(
        COALESCE(SUM(co.total_gmv), 0)
        / NULLIF(COALESCE(SUM(co.total_orders), 0), 0), 2
    ) AS average_order_value
FROM experiment_assignment ea
LEFT JOIN customer_orders co
    ON ea.customer_id = co.customer_id
GROUP BY ea.experiment_group
ORDER BY ea.experiment_group;

-- 9. Customer repeat-order analysis

SELECT
    CASE
        WHEN order_count = 1 THEN 'One-time Customer'
        WHEN order_count BETWEEN 2 AND 3 THEN 'Repeat Customer'
        ELSE 'Frequent Customer'
    END AS customer_segment,
    COUNT(*) AS number_of_customers
FROM (
    SELECT
        customer_id,
        COUNT(DISTINCT order_id) AS order_count
    FROM orders
    WHERE status = 'DELIVERED'
      AND is_test = FALSE
    GROUP BY customer_id
) customer_summary
GROUP BY customer_segment
ORDER BY number_of_customers DESC;

