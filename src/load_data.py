"""Stream Parquet to psql. Commit the replacement only after reconciliation."""
import subprocess

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.csv as csv
import pyarrow.parquet as pq

from local_db import ROOT, connection_env

COLUMNS = """step type amount sender_id sender_balance_before sender_balance_after
recipient_id recipient_balance_before recipient_balance_after is_fraud is_flagged_fraud
day hour amount_category balance_change amount_to_balance_ratio""".split()


def load():
    source = pq.ParquetFile(ROOT / "data/processed/transactions.parquet")
    if set(source.schema_arrow.names) != set(COLUMNS) or not source.metadata.num_rows:
        raise ValueError("Check the Parquet schema and row count")
    schema = (ROOT / "sql/01_create_tables.sql").read_bytes()
    options = csv.WriteOptions(include_header=False)
    amount = fraud = flagged = 0
    with subprocess.Popen(["psql", "-Xw", "-v", "ON_ERROR_STOP=1"],
                          stdin=subprocess.PIPE, env=connection_env()) as client:
        stream = client.stdin
        stream.write(b"BEGIN;\nSELECT pg_advisory_xact_lock(731884);\n")
        stream.write(schema + b"\nTRUNCATE public.transactions RESTART IDENTITY;\n")
        stream.write(f"COPY public.transactions ({', '.join(COLUMNS)}) FROM STDIN (FORMAT CSV);\n".encode())
        for batch in source.iter_batches(batch_size=65536, columns=COLUMNS):
            amount += pc.sum(batch.column("amount")).as_py()
            fraud += pc.sum(batch.column("is_fraud")).as_py()
            flagged += pc.sum(batch.column("is_flagged_fraud")).as_py()
            buffer = pa.BufferOutputStream()
            csv.write_csv(batch, buffer, write_options=options)
            stream.write(buffer.getvalue())
        stream.write(b"\\.\n")
        stream.write(f"""
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM public.transactions
        HAVING count(*) <> {source.metadata.num_rows} OR sum(amount) <> {amount}
            OR sum(is_fraud) <> {fraud} OR sum(is_flagged_fraud) <> {flagged}
    ) THEN
        RAISE EXCEPTION 'Parquet reconciliation failed';
    END IF;
END $$;
CREATE INDEX IF NOT EXISTS transactions_step_idx ON public.transactions USING brin(step);
CREATE INDEX IF NOT EXISTS transactions_fraud_idx ON public.transactions(step) WHERE is_fraud = 1;
CREATE INDEX IF NOT EXISTS transactions_recipient_idx ON public.transactions(recipient_id, step);
ANALYZE public.transactions;
COMMIT;
""".encode())
        stream.close()
        if client.wait():
            raise RuntimeError("PostgreSQL import failed")
    print(f"Verified {source.metadata.num_rows:,} rows, {amount:,} total, {fraud:,} fraud, {flagged} flagged")


if __name__ == "__main__":
    load()
