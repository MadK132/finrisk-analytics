-- How much activity and turnover does each operation represent?
SELECT coalesce(type, 'ALL') AS operation, count(*) AS transactions,
       sum(amount) AS turnover, round(avg(amount), 2) AS mean_amount,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY amount))::numeric, 2) AS median_amount
FROM public.transactions
GROUP BY ROLLUP(type)
ORDER BY grouping(type) DESC, transactions DESC;

-- The last simulation day may have fewer than 24 hours.
CREATE OR REPLACE VIEW public.daily_transactions AS
SELECT day, count(DISTINCT step) AS hours_covered, count(*) AS transactions,
       sum(amount) AS turnover, sum(is_fraud) AS fraud_cases,
       sum(amount * is_fraud) AS fraud_amount
FROM public.transactions GROUP BY day;

SELECT day, hours_covered, transactions, turnover,
       sum(turnover) OVER (ORDER BY day) AS cumulative_turnover
FROM public.daily_transactions ORDER BY day;
