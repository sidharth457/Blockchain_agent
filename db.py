"""Database connection helper for PostgreSQL.

Reads configuration from environment variables with sensible defaults.

Defaults used:
- POSTGRES_DB=blockchain_db
- POSTGRES_USER=postgres
- POSTGRES_PASSWORD=4444
- POSTGRES_HOST=localhost
- POSTGRES_PORT=5432

Make sure `psycopg2` or `psycopg2-binary` is installed in your environment.
"""
from __future__ import annotations

import os
import psycopg2
from psycopg2.extensions import connection as _connection


def get_connection() -> _connection:
    """Return a new psycopg2 connection using env vars or defaults.

    Raises psycopg2.OperationalError if connection fails.
    """
    dbname = os.getenv("POSTGRES_DB", "blockchain_db")
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "4444")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = int(os.getenv("POSTGRES_PORT", "5432"))

    return psycopg2.connect(dbname=dbname, user=user, password=password, host=host, port=port)


def test_connection() -> bool:
    """Quick helper to test DB connectivity; returns True on success."""
    conn = None
    try:
        conn = get_connection()
        conn.close()
        return True
    except Exception:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        return False
"""Database connection helper for PostgreSQL.

Reads connection settings from environment variables with sensible defaults.
"""
import os
import psycopg2
from psycopg2.extras import RealDictCursor


def get_connection():
    return psycopg2.connect(
        dbname=os.getenv("PG_DB", "postgres"),
        user=os.getenv("PG_USER", "postgres"),
        password=os.getenv("PG_PASSWORD", "4444"),
        host=os.getenv("PG_HOST", "localhost"),
        port=os.getenv("PG_PORT", "5432"),
    )


def get_dict_cursor(conn=None):
    """Convenience to get a connection and a RealDictCursor."""
    close_conn = False
    if conn is None:
        conn = get_connection()
        close_conn = True
    cur = conn.cursor(cursor_factory=RealDictCursor)
    return conn, cur, close_conn
