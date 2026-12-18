-- IDs represent simulated accounts. Group incoming TRANSFER operations by recipient.
WITH recipients AS (
    SELECT recipient_id, count(*) AS transfers, count(DISTINCT sender_id) AS senders,
           sum(amount) AS received, sum(is_fraud) AS fraud_cases
    FROM public.transactions WHERE type = 'TRANSFER'
    GROUP BY recipient_id
)
SELECT rank() OVER (ORDER BY transfers DESC) AS volume_rank, *
FROM recipients ORDER BY transfers DESC, received DESC, recipient_id LIMIT 10;

-- Do fraud-labelled operations repeatedly target the same recipient?
WITH repeated AS (
    SELECT recipient_id, count(*) AS fraud_cases, sum(amount) AS fraud_amount
    FROM public.transactions WHERE is_fraud = 1
    GROUP BY recipient_id HAVING count(*) > 1
)
SELECT count(*) AS repeated_recipients, coalesce(sum(fraud_cases), 0) AS cases,
       coalesce(sum(fraud_amount), 0) AS fraud_amount FROM repeated;

-- Compare full-balance activity with other transactions of the same type.
-- Exclude zero opening balances from the full-balance definition.
WITH activity AS (
    SELECT type, is_fraud, CASE
        WHEN sender_balance_before = 0 THEN 'Zero opening balance'
        WHEN amount = sender_balance_before THEN 'Full balance'
        ELSE 'Other' END AS behavior
    FROM public.transactions WHERE type IN ('TRANSFER', 'CASH_OUT')
)
SELECT type, behavior, count(*) AS transactions, sum(is_fraud) AS fraud_cases,
       round(100 * avg(is_fraud), 4) AS fraud_rate_pct
FROM activity GROUP BY type, behavior ORDER BY type, behavior;
