"""Run the SQL reports in order against one consistent snapshot."""
import subprocess

from local_db import ROOT, connection_env


if __name__ == "__main__":
    command = ["psql", "-Xw", "-v", "ON_ERROR_STOP=1", "-P", "pager=off",
               "-1", "-c", "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"]
    for filename in ["02_data_validation.sql", "03_transaction_analysis.sql",
                     "04_fraud_analysis.sql", "05_customer_analysis.sql"]:
        command.extend(["-f", ROOT / "sql" / filename])
    subprocess.run(command, env=connection_env(), check=True)
