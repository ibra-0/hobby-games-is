"""Serve the built shop and its API on one port with a private, fresh PostgreSQL database."""
import argparse
import os
import subprocess
from getpass import getpass
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from fastapi.staticfiles import StaticFiles
from psycopg.conninfo import make_conninfo

from app.auth.store import connect_db
from app.crm.integration import app
from app.inventory.demo import initialize

DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


def run(*args):
    subprocess.run(args, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5173)
    args = parser.parse_args()
    if not (DIST / "index.html").is_file():
        raise SystemExit("Build the shop first with npm run build --prefix frontend")
    password = getpass("Choose a demo password for all three roles (12-256 characters): ")
    if not 12 <= len(password) <= 256:
        raise SystemExit("Use 12-256 characters.")
    # No TCP listener and no connection to an existing database, even if DATABASE_URL is set.
    with TemporaryDirectory(prefix="hobby-games-", dir="/tmp") as folder:
        data = Path(folder) / "data"
        run("initdb", "-D", data, "--locale=C", "-E", "UTF8", "-U", "demo", "-A", "trust")
        run("pg_ctl", "-D", data, "-l", Path(folder) / "postgres.log",
            "-o", f"-h '' -k {folder} -p 5432", "-w", "start")
        try:
            os.environ["DATABASE_URL"] = make_conninfo(host=folder, dbname="postgres", user="demo", port=5432)
            with connect_db() as db:
                initialize(db, password)
            app.mount("/", StaticFiles(directory=DIST, html=True), name="store")
            print("Fresh demo ready. Use customer, employee or manager @example.test.")
            print("Press Ctrl+C to stop. The temporary demo database will be discarded.")
            uvicorn.run(app, host=args.host, port=args.port)
        finally:
            run("pg_ctl", "-D", data, "-m", "fast", "-w", "stop")


if __name__ == "__main__":
    main()
