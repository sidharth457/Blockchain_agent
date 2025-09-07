"""Export a stored block and its transactions to a JSON file.

Usage:
  python scripts/export_block_json.py <block_number> [out_file]

If no out_file is provided, defaults to `block_<block_number>.json`.
"""
from __future__ import annotations

import sys
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from db import get_connection
import datetime


def export_block(block_number: int, out_file: str | None = None):
    if out_file is None:
        out_file = f"block_{block_number}.json"

    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT block_number, timestamp, miner, transaction_count, summary, top_transfers FROM blocks WHERE block_number = %s", (block_number,))
        block_row = cur.fetchone()
        if not block_row:
            print(f"Block {block_number} not found in DB")
            return

        # map block row to dict using the selected columns
        # format timestamp as ISO Z (e.g. 2025-09-04T18:28:47Z)
        ts = None
        if block_row[1]:
            if isinstance(block_row[1], datetime.datetime):
                if block_row[1].tzinfo is None:
                    ts = block_row[1].isoformat() + "Z"
                else:
                    ts = block_row[1].astimezone(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z"
            else:
                ts = str(block_row[1])

        # Normalize/round top_transfers values to 3 decimals if present
        raw_top = block_row[5]
        top_transfers = None
        if raw_top:
            top_transfers = []
            try:
                for t in raw_top:
                    val = t.get("value_eth")
                    if val is None:
                        rounded = None
                    else:
                        try:
                            rounded = round(float(val), 3)
                        except Exception:
                            rounded = None
                    top_transfers.append({
                        "from": t.get("from"),
                        "to": t.get("to"),
                        "value_eth": rounded,
                    })
            except Exception:
                top_transfers = raw_top

        block = {
            "block_number": block_row[0],
            "timestamp": ts,
            "miner": block_row[2],
            "transactions": block_row[3],
            "summary": block_row[4],
            "top_transfers": top_transfers,
        }

        cur.execute("SELECT tx_hash, from_address, to_address, value_eth FROM transactions WHERE block_number = %s ORDER BY id ASC", (block_number,))
        tx_rows = cur.fetchall()
        transactions = []
        for r in tx_rows:
            transactions.append({
                "tx_hash": r[0],
                "from": r[1],
                "to": r[2],
                "value_eth": float(r[3]) if r[3] is not None else None,
            })

        payload = {"block": block, "transactions": transactions}
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

        print(f"✅ Exported block {block_number} to {out_file}")
    except Exception as e:
        print("Export error:", e)
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/export_block_json.py <block_number> [out_file]")
        sys.exit(1)
    bn = int(sys.argv[1])
    of = sys.argv[2] if len(sys.argv) > 2 else None
    export_block(bn, of)
