-- Compare case frequency with the fraud share of turnover.
CREATE OR REPLACE VIEW public.fraud_by_segment AS
SELECT type, amount_category, count(*) AS transactions, sum(amount) AS turnover,
       sum(is_fraud) AS fraud_cases, sum(amount * is_fraud) AS fraud_amount,
       round(100 * avg(is_fraud), 4) AS fraud_rate_pct,
       round(100 * sum(amount * is_fraud) / nullif(sum(amount), 0), 4) AS fraud_turnover_pct
FROM public.transactions GROUP BY type, amount_category;

SELECT * FROM public.fraud_by_segment ORDER BY fraud_amount DESC, type, amount_category;

SELECT type, sum(transactions) AS transactions, sum(fraud_cases) AS fraud_cases,
       round(100 * sum(fraud_cases) / sum(transactions), 4) AS fraud_rate_pct,
       sum(fraud_amount) AS fraud_amount
FROM public.fraud_by_segment GROUP BY type ORDER BY fraud_amount DESC, type;

-- The flag is a signal. Flagged amounts are not measured savings.
WITH results AS (
    SELECT count(*) FILTER (WHERE is_fraud = 1 AND is_flagged_fraud = 1) AS tp,
           count(*) FILTER (WHERE is_fraud = 0 AND is_flagged_fraud = 1) AS fp,
           count(*) FILTER (WHERE is_fraud = 1 AND is_flagged_fraud = 0) AS fn,
           count(*) FILTER (WHERE is_fraud = 0 AND is_flagged_fraud = 0) AS tn,
           sum(amount * is_fraud) AS fraud_amount,
           sum(amount * is_fraud * is_flagged_fraud) AS flagged_fraud_amount
    FROM public.transactions
)
SELECT *, round(100.0 * tp / nullif(tp + fp, 0), 4) AS precision_pct,
       round(100.0 * tp / nullif(tp + fn, 0), 4) AS recall_pct,
       round(100 * flagged_fraud_amount / nullif(fraud_amount, 0), 4) AS amount_recall_pct
FROM results;

-- Compare volumes alongside rates for low-traffic simulation hours.
SELECT hour, count(*) AS transactions, sum(is_fraud) AS fraud_cases,
       round(100 * avg(is_fraud), 4) AS fraud_rate_pct, sum(amount * is_fraud) AS fraud_amount
FROM public.transactions GROUP BY hour ORDER BY fraud_rate_pct DESC, hour;
