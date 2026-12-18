# PaySim · PostgreSQL analysis

The project uses PostgreSQL 18 command-line tools on PATH and the Python environment from requirements.txt. Run these commands in PowerShell from the repository root after notebook 02 has produced data/processed/transactions.parquet.

```powershell
.\.venv\Scripts\python.exe src/local_db.py start
.\.venv\Scripts\python.exe src/load_data.py
.\.venv\Scripts\python.exe src/run_analysis.py
```

On first startup the script creates a local cluster and generates a private `.env` from `.env.example` if needed. Use the five values in `.env` for pgAdmin. Keep `.env` and `.postgres/` private. For an existing cluster, supply its current credentials. Editing the file alone does not change the PostgreSQL password.

Stop the instance with `.\.venv\Scripts\python.exe src/local_db.py stop`. After a restart, run only the start command to reopen the saved database.

The loader applies 01_create_tables.sql and replaces the project transactions in one transaction. It compares row count, turnover and both label totals against Parquet before committing. The generated transaction_id is a row key for this load. It cannot establish the sequence of events within an hour.

Run files 02 through 05 in order in pgAdmin or use run_analysis.py. The reports create two reusable views, public.daily_transactions and public.fraud_by_segment. For combined rates, divide summed fraud counts by summed transaction counts.

## Findings from the full simulation

| Metric | Result |
|---|---:|
| Transactions | 6,362,620 |
| Turnover | 1,144,392,944,759.77 |
| Median amount | 74,871.94 |
| Fraud-labelled operations | 8,213 |
| Amount across fraud-labelled operations | 12,056,415,427.84 |

- **Transaction mix.** CASH_OUT had the most transactions (2,237,500). TRANSFER had the highest turnover (485,291,987,263.17). Day 31 covers only 23 simulation hours.
- **Exposure.** TRANSFER had 4,097 fraud cases (0.7688%) and CASH_OUT had 4,116 (0.1840%). Among 1,648 cash-outs of at least one million, 1,345 carried the fraud label.
- **Time.** Simulation hour 4 had the highest case rate (366 of 1,641). Low traffic raises the sensitivity of this rate to changes in case counts.
- **Existing flag.** All 16 alerts matched fraud labels. The flag missed 8,197 cases and captured 0.6452% of labelled amount. Multiple operations can represent movement of the same funds. Transaction totals cannot establish net losses or savings.
- **Recipients.** The ten most frequent TRANSFER recipients had zero fraud-labelled transfers. Across all types, 44 recipients appeared in multiple fraud-labelled operations.
- **Balance pattern.** In TRANSFER and CASH_OUT, all 8,018 operations equal to the sender's positive opening balance carried the fraud label. This covers 97.63% of labelled cases. Treat this as a simulation-specific hypothesis. The full dataset informed the observation, so independent data would be needed to establish generalization.
