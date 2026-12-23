"""Apply the initial database migration to an empty PostgreSQL database."""
import os
from pathlib import Path
import psycopg

url = os.environ.get("DATABASE_URL")
if not url:
    raise SystemExit("Set DATABASE_URL before running migrations.")
path = Path(__file__).resolve().parents[1] / "database/migrations/001_initial.sql"
with psycopg.connect(url, autocommit=True) as conn:
    exists = conn.execute("SELECT to_regclass('public.schema_migrations')").fetchone()[0]
    if exists and conn.execute("SELECT 1 FROM schema_migrations WHERE version = %s", ("001_initial",)).fetchone():
        print("001_initial is already applied.")
    else:
        conn.execute(path.read_text(encoding="utf-8"))
        print("Applied 001_initial.")

