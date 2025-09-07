r"""Quickly print latest transactions from the project's DB (pretty JSON).

Usage:
$env:POSTGRES_PASSWORD="4444"; .venv\Scripts\python.exe scripts\peek_transactions.py --limit 20

This script imports the project's `db.get_connection` so it will use the same defaults (`blockchain_db`, `postgres`, `4444`) if you haven't overridden env vars.
"""
from __future__ import annotations

import sys
import os
import argparse
import json
from psycopg2.extras import RealDictCursor

# Ensure project root is on sys.path when invoked from scripts/ so `import db` works
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from db import get_connection


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--limit', type=int, default=20, help='How many latest rows to show')
    p.add_argument('--where', default=None, help='Optional SQL WHERE clause (no leading WHERE)')
    args = p.parse_args()

    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            sql = 'SELECT * FROM transactions'
            if args.where:
                sql += f' WHERE {args.where}'
            sql += ' ORDER BY block_number DESC NULLS LAST'
            sql += f' LIMIT {int(args.limit)}'
            cur.execute(sql)
            rows = cur.fetchall()
            # Normalize rows to make them JSON serializable (Decimal, datetime, UUID, bytes)
            def normalize_value(v):
                try:
                    from decimal import Decimal
                    from datetime import date, datetime, time
                    import uuid
                except Exception:
                    pass
                if v is None:
                    return None
                if isinstance(v, Decimal):
                    # convert Decimal to float but preserve integers exactly when possible
                    try:
                        return int(v) if v == v.to_integral() else float(v)
                    except Exception:
                        return float(v)
                if isinstance(v, (datetime, date, time)):
                    return v.isoformat()
                if isinstance(v, bytes):
                    return v.hex()
                if isinstance(v, uuid.UUID):
                    return str(v)
                # lists/dicts may contain nested Decimals; handle recursively
                if isinstance(v, list):
                    return [normalize_value(x) for x in v]
                if isinstance(v, dict):
                    return {k: normalize_value(val) for k, val in v.items()}
                return v

            normalized = []
            for r in rows:
                normalized.append({k: normalize_value(v) for k, v in r.items()})
            print(json.dumps(normalized, ensure_ascii=False, indent=2))
    finally:
        conn.close()


if __name__ == '__main__':
    main()
