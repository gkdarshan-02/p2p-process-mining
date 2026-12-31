-- One row per purchase order item with its key milestones
CREATE OR REPLACE VIEW milestones AS
SELECT case_id,
       min(ts) FILTER (WHERE activity = 'Create Purchase Order Item') AS created_at,
       min(ts) FILTER (WHERE activity = 'Record Goods Receipt')       AS goods_at,
       min(ts) FILTER (WHERE activity = 'Record Invoice Receipt')     AS invoice_at,
       min(ts) FILTER (WHERE activity = 'Clear Invoice')              AS paid_at,
       count(*) FILTER (WHERE activity = 'Delete Purchase Order Item') AS deletions,
       count(*) FILTER (WHERE activity = 'Change Price')              AS price_changes,
       count(*) FILTER (WHERE activity = 'Change Quantity')           AS quantity_changes,
       count(*) FILTER (WHERE activity = 'Remove Payment Block')      AS blocks_removed,
       count(*) FILTER (WHERE activity = 'Cancel Invoice Receipt')    AS invoice_cancellations,
       arg_min(net_worth_eur, seq) AS value_eur,
       arg_min("user", seq)        AS first_user
FROM events
GROUP BY case_id;

-- Items created Jan-Sep 2018, so each one has at least 90 days of data after it.
-- "slow" = not paid (invoice not cleared) within 90 days of the order.
CREATE OR REPLACE TABLE scope AS
SELECT m.*, c.* EXCLUDE (case_id),
       date_diff('day', created_at, paid_at) AS days_to_pay,
       coalesce(date_diff('day', created_at, paid_at) > 90, TRUE) AS slow,
       count(*) OVER (PARTITION BY c.purchasing_document ORDER BY created_at) AS items_in_order
FROM milestones m
JOIN cases c USING (case_id)
WHERE created_at >= TIMESTAMPTZ '2018-01-01 00:00:00+00'
  AND created_at <  TIMESTAMPTZ '2018-10-01 00:00:00+00'
  AND deletions = 0
  AND c.item_category <> 'Consignment';
