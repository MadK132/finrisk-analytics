"""Start or stop the project's private PostgreSQL instance."""
import argparse
import os
from pathlib import Path
import re
import secrets
import subprocess
from tempfile import NamedTemporaryFile

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / ".postgres"
DATA = LOCAL / "cluster"
ENV_FILE = ROOT / ".env"


def connection_env():
    config = dotenv_values(ENV_FILE, interpolate=False, encoding="utf-8-sig")
    keys = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"]
    missing = [key for key in keys if not config.get(key)]
    if missing:
        raise ValueError(f"Missing settings in .env: {', '.join(missing)}")
    if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]{0,62}", config["DB_NAME"]):
        raise ValueError("Invalid DB_NAME in .env")
    port = int(config["DB_PORT"])
    if not 1 <= port <= 65535:
        raise ValueError("Invalid DB_PORT in .env")
    return dict(os.environ, PGHOST=config["DB_HOST"], PGPORT=str(port),
                PGUSER=config["DB_USER"], PGDATABASE=config["DB_NAME"],
                PGPASSWORD=config["DB_PASSWORD"])


def start():
    LOCAL.mkdir(exist_ok=True)
    if not ENV_FILE.exists() and not DATA.exists():
        template = (ROOT / ".env.example").read_text(encoding="utf-8")
        with ENV_FILE.open("x", encoding="utf-8") as settings:
            settings.write(template.replace("DB_PASSWORD=", "DB_PASSWORD=" + secrets.token_urlsafe(32)))
    env = connection_env()
    host, port, database = env["PGHOST"], env["PGPORT"], env["PGDATABASE"]
    if host not in ("127.0.0.1", "localhost"):
        raise ValueError("Local startup requires a loopback DB_HOST")
    if not DATA.exists():
        with NamedTemporaryFile(dir=LOCAL, delete_on_close=False) as password_file:
            password_file.write(env["PGPASSWORD"].encode("utf-8"))
            password_file.close()
            subprocess.run(["initdb", "-D", DATA, "-U", env["PGUSER"], "-A", "scram-sha-256",
                            "--pwfile", password_file.name, "--locale=C", "-E", "UTF8"], check=True)
    if subprocess.run(["pg_ctl", "-D", DATA, "status"], stdout=subprocess.DEVNULL).returncode:
        subprocess.run(["pg_ctl", "-D", DATA, "-l", LOCAL / "server.log",
                        "-o", f"-h {host} -p {port}", "-w", "start"], check=True)
    exists = subprocess.check_output(
        ["psql", "-XAtw", "-d", "postgres", "-c",
         f"SELECT 1 FROM pg_database WHERE datname = '{database}'"], env=env)
    if not exists.strip():
        subprocess.run(["createdb", "-w", database], env=env, check=True)
    print(f"{database} ready on {host}:{port}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["start", "stop"])
    if parser.parse_args().action == "start":
        start()
    else:
        subprocess.run(["pg_ctl", "-D", DATA, "-w", "stop"], check=True)
