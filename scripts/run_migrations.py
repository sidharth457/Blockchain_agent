"""Run SQL migration files from the migrations/ directory using db.get_connection().

Usage:
  python scripts/run_migrations.py

It will apply all `*.sql` files sorted by name.
"""
from __future__ import annotations

import os
import glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
import sys
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from db import get_connection


def run_migrations(migrations_dir: str = "migrations"):
    files = sorted(glob.glob(os.path.join(migrations_dir, "*.sql")))
    if not files:
        print("No migration files found")
        return
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        for f in files:
            print(f"Applying {f}...")
            sql = open(f, "r", encoding="utf-8").read()
            cur.execute(sql)
            conn.commit()
        cur.close()
        print("Migrations applied successfully")
    except Exception as e:
        print("Migration error:", e)
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    run_migrations()
