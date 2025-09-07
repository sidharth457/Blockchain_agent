r"""Export transactions table to CSV or JSON.

Usage examples (PowerShell):
$env:PGPASSWORD="<pw>"; .venv\Scripts\python.exe scripts\export_transactions.py --format csv --out C:\\Users\\rahul\\Desktop\\transactions.csv
$env:PGPASSWORD="<pw>"; .venv\Scripts\python.exe scripts\export_transactions.py --format json --out C:\\Users\\rahul\\Desktop\\transactions.json

The script supports streaming large tables by fetching rows in batches.
"""
from __future__ import annotations
import argparse
import os
import csv
import json
import getpass
import psycopg2
from psycopg2.extras import RealDictCursor

# Try to reuse project's db.get_connection() if present so defaults match
try:
    from db import get_connection as project_get_connection
except Exception:
    project_get_connection = None


def get_conn_from_env(args):
    host = args.host or os.getenv('PGHOST', 'localhost')
    port = args.port or int(os.getenv('PGPORT', 5432))
    dbname = args.db or os.getenv('PGDATABASE')
    user = args.user or os.getenv('PGUSER')
    # Support both PGPASSWORD and POSTGRES_PASSWORD environment variable names
    password = args.password or os.getenv('PGPASSWORD') or os.getenv('POSTGRES_PASSWORD')
    if not password:
        # Prompt interactively for password if not provided via CLI or env
        prompt_user = user or input('Postgres user (leave blank for current OS user): ')
        if prompt_user:
            user = prompt_user
        password = getpass.getpass(prompt=f'Password for {user}: ')

    # Show resolved connection info (without password) to aid debugging
    print(f"Connecting to Postgres host={host!r} port={port!r} dbname={dbname!r} user={user!r}")

    return psycopg2.connect(
        host=host,
        port=port,
        dbname=dbname,
        user=user,
        password=password,
    )


def stream_to_csv(cur, out_path):
    first = True
    with open(out_path, 'w', newline='', encoding='utf-8') as f:
        writer = None
        while True:
            rows = cur.fetchmany(1000)
            if not rows:
                break
            if first:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                first = False
            for r in rows:
                # convert any JSON/dict fields to JSON string
                out = {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in r.items()}
                writer.writerow(out)


def stream_to_json(cur, out_path):
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('[')
        first = True
        while True:
            rows = cur.fetchmany(1000)
            if not rows:
                break
            for r in rows:
                if not first:
                    f.write(',\n')
                f.write(json.dumps(r, ensure_ascii=False))
                first = False
        f.write(']')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--host')
    p.add_argument('--port', type=int)
    p.add_argument('--db')
    p.add_argument('--user')
    p.add_argument('--password')
    p.add_argument('--format', choices=['csv', 'json'], default='csv')
    p.add_argument('--out', required=True)
    p.add_argument('--batch', type=int, default=1000)
    p.add_argument('--where', default=None, help='Optional SQL WHERE clause (no leading WHERE)')
    args = p.parse_args()

    # If the project exposes a DB helper and the user didn't override connection
    # parameters on the CLI, use that helper to preserve POSTGRES_* env var names
    if project_get_connection and not (args.host or args.db or args.user or args.password):
        conn = project_get_connection()
    else:
        conn = get_conn_from_env(args)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            sql = 'SELECT * FROM transactions'
            if args.where:
                sql += f' WHERE {args.where}'
            sql += ' ORDER BY block_number DESC'
            cur.execute(sql)
            # set fetch size by using fetchmany in loop; psycopg2 will fetch on demand
            if args.format == 'csv':
                stream_to_csv(cur, args.out)
            else:
                stream_to_json(cur, args.out)
    finally:
        conn.close()


if __name__ == '__main__':
    main()
