-- Waiting time between consecutive steps (window function)
CREATE OR REPLACE TABLE bottlenecks AS
WITH steps AS (
    SELECT e.activity, e.ts,
           lead(e.activity) OVER w AS next_activity,
           lead(e.ts)       OVER w AS next_ts
    FROM events e
    JOIN scope s USING (case_id)
    WHERE e.activity <> 'Vendor creates invoice'  -- vendor's document date, not a system step
    WINDOW w AS (PARTITION BY e.case_id ORDER BY e.seq)
)
SELECT activity AS from_step, next_activity AS to_step, count(*) AS times,
       round(median(date_diff('hour', ts, next_ts)) / 24.0, 1) AS median_days,
       round(sum(date_diff('hour', ts, next_ts)) / 24.0)       AS total_waiting_days
FROM steps
WHERE next_activity IS NOT NULL
GROUP BY 1, 2
HAVING count(*) >= 500
ORDER BY total_waiting_days DESC
LIMIT 10;

-- Median days in each of the three main stages (paid items only)
CREATE OR REPLACE TABLE stages AS
SELECT '1. Order to goods receipt' AS stage, median(date_diff('day', created_at, goods_at)) AS median_days
FROM scope WHERE paid_at IS NOT NULL
UNION ALL
SELECT '2. Goods receipt to invoice receipt', median(date_diff('day', goods_at, invoice_at))
FROM scope WHERE paid_at IS NOT NULL
UNION ALL
SELECT '3. Invoice receipt to payment', median(date_diff('day', invoice_at, paid_at))
FROM scope WHERE paid_at IS NOT NULL
ORDER BY stage;

-- Do items with changes or blocks take longer? (association, not proof of cause)
CREATE OR REPLACE TABLE rework AS
WITH flags AS (
    SELECT 'Price changed' AS issue, price_changes > 0 AS has_issue, days_to_pay FROM scope
    UNION ALL SELECT 'Quantity changed', quantity_changes > 0, days_to_pay FROM scope
    UNION ALL SELECT 'Payment block removed', blocks_removed > 0, days_to_pay FROM scope
    UNION ALL SELECT 'Invoice receipt cancelled', invoice_cancellations > 0, days_to_pay FROM scope
)
SELECT issue,
       count(*) FILTER (WHERE has_issue)                     AS items_affected,
       median(days_to_pay) FILTER (WHERE has_issue)          AS median_days_with,
       median(days_to_pay) FILTER (WHERE NOT has_issue)      AS median_days_without
FROM flags
GROUP BY issue
ORDER BY items_affected DESC;

-- Process variants: the distinct paths that items follow
CREATE OR REPLACE TABLE case_paths AS
SELECT e.case_id, string_agg(e.activity, ' > ' ORDER BY e.seq) AS path
FROM events e JOIN scope s USING (case_id)
WHERE e.activity <> 'Vendor creates invoice'
GROUP BY e.case_id;

CREATE OR REPLACE TABLE variants AS
SELECT path, count(*) AS items, round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS percent
FROM case_paths GROUP BY path ORDER BY items DESC, path LIMIT 6;
