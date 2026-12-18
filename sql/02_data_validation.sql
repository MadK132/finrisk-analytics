-- Reconcile against the notebook and check derived fields.
SELECT count(*) AS rows_loaded, sum(amount) AS turnover,
       sum(is_fraud) AS fraud_cases, sum(is_flagged_fraud) AS alerts,
       min(step) AS first_step, max(step) AS last_step, count(DISTINCT step) AS steps,
       count(*) FILTER (WHERE amount = 0) AS zero_amount,
       count(*) FILTER (WHERE amount_to_balance_ratio IS NULL) AS undefined_ratios,
       count(*) FILTER (WHERE amount_category <> CASE
           WHEN amount < 10000 THEN '<10k'
           WHEN amount < 100000 THEN '10k to <100k'
           WHEN amount < 1000000 THEN '100k to <1M'
           ELSE '1M+' END) AS invalid_bands
FROM public.transactions;
