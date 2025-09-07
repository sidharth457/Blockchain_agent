"""Simple DB checker to show latest stored block and sample transactions."""
from __future__ import annotations

import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from db import get_connection
import json


def main():
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT block_number, timestamp, miner, transaction_count, summary FROM blocks WHERE block_number IS NOT NULL ORDER BY block_number DESC LIMIT 1;")
        row = cur.fetchone()
        if not row:
            print('No blocks found in DB')
            return
        print('Latest stored block row:')
        print(row)
        # Try to print top_transfers if present (JSONB) as pretty JSON
        try:
            cur.execute("SELECT top_transfers FROM blocks WHERE block_number = %s LIMIT 1;", (row[0],))
            top = cur.fetchone()
            if top and top[0]:
                print('\nTop transfers:')
                print(json.dumps(top[0], indent=2))
        except Exception:
            pass
        block_number = row[0]
        cur.execute("SELECT tx_hash, from_address, to_address, value_eth FROM transactions WHERE block_number = %s LIMIT 10;", (block_number,))
        txs = cur.fetchall()
        print('\nSample transactions for block {0}:'.format(block_number))
        for t in txs:
            print(t)
        cur.close()
    except Exception as e:
        print('DB check error:', e)
    finally:
        if conn:
            conn.close()


if __name__ == '__main__':
    main()
