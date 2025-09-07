"""Storage functions for blocks and transactions.

This module uses `db.get_connection()` and performs simple inserts. It is
intentionally minimal — adapt schemas and types to match your DB.
"""
from __future__ import annotations

from typing import Dict, List, Optional
import json

from db import get_connection

try:
    from web3 import Web3  # type: ignore
except Exception:
    Web3 = None


def _wei_to_eth(value: Optional[object]) -> Optional[float]:
    """Convert a wei-like value (int, Decimal, str, hex) to ETH float rounded to 8 decimals.

    Returns None if value is None or cannot be parsed.
    """
    if value is None:
        return None
    try:
        # handle bytes/hex strings
        if isinstance(value, str) and value.startswith("0x"):
            wei = int(value, 16)
        else:
            wei = int(value)

        if Web3 is not None:
            eth = float(Web3.from_wei(wei, "ether"))
        else:
            eth = float(wei) / 1e18
        # round to 8 decimals
        return round(eth, 8)
    except Exception:
        return None


def store_block(block_data: Dict) -> None:
    conn = get_connection()
    cur = conn.cursor()
    try:
        # Ensure `top_transfers` JSONB column exists (idempotent)
        try:
            cur.execute("ALTER TABLE blocks ADD COLUMN IF NOT EXISTS top_transfers JSONB;")
        except Exception:
            # If ALTER fails for permissions or other reasons, continue without failing the whole operation
            pass

        top_transfers = block_data.get("top_transfers")
        # Normalize top_transfers items to have 'from','to','value_eth' and round values to 3 decimals
        if top_transfers is not None:
            norm_tt = []
            try:
                for t in top_transfers:
                    fv = t.get("value_eth")
                    if fv is None:
                        rv = None
                    else:
                        try:
                            rv = round(float(fv), 3)
                        except Exception:
                            rv = None
                    norm_tt.append({"from": t.get("from"), "to": t.get("to"), "value_eth": rv})
            except Exception:
                norm_tt = top_transfers
            top_transfers_json = json.dumps(norm_tt)
        else:
            top_transfers_json = None

        # Upsert so we keep stored summary and top_transfers in sync
        cur.execute(
            """
            INSERT INTO blocks (block_number, timestamp, miner, transaction_count, summary, top_transfers)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (block_number) DO UPDATE
            SET timestamp = EXCLUDED.timestamp,
                miner = EXCLUDED.miner,
                transaction_count = EXCLUDED.transaction_count,
                summary = EXCLUDED.summary,
                top_transfers = EXCLUDED.top_transfers;
            """,
            (
                block_data.get("block_number"),
                block_data.get("timestamp"),
                block_data.get("miner"),
                block_data.get("transactions"),
                block_data.get("summary"),
                top_transfers_json,
            ),
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()


def store_transactions(block_number: int, transactions: List[Dict], tx_limit: Optional[int] = None) -> None:
    """Store transactions for the given block. Optionally limit how many to insert."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        to_store = transactions[:tx_limit] if tx_limit else transactions
        for tx in to_store:
            value_eth = _wei_to_eth(tx.get("value") or tx.get("value_eth") or tx.get("valueWei"))
            cur.execute(
                """
                INSERT INTO transactions (block_number, tx_hash, from_address, to_address, value_eth)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT DO NOTHING;
                """,
                (
                    block_number,
                    tx.get("hash") or tx.get("tx_hash"),
                    tx.get("from") or tx.get("from_address"),
                    tx.get("to") or tx.get("to_address"),
                    value_eth,
                ),
            )
        conn.commit()
    finally:
        cur.close()
        conn.close()
