"""Fetch latest block, store to DB, and print stored rows for verification.

Usage:
  set environment variable RPC_URL or pass via agent if you modify the script.
  python scripts/store_and_check.py
"""
from __future__ import annotations

import os
import sys
import json

# Ensure project root is on sys.path so `src` imports work when running this script
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent import create_default_agent
import storage
from db import get_connection
import argparse
import time


def main():
    parser = argparse.ArgumentParser(description="Fetch latest block, store to DB, and print stored rows for verification.")
    parser.add_argument("--tx-limit", type=int, default=None, help="Limit how many transactions to store (default: all)")
    parser.add_argument("--loop", action="store_true", help="Run in a loop, polling latest block repeatedly")
    parser.add_argument("--interval", type=int, default=15, help="Polling interval in seconds when --loop is used (default: 15)")
    parser.add_argument("--dry-run", action="store_true", help="Print JSON payload (blocks+txs+top_transfers) but do not write to DB")
    args = parser.parse_args()

    # Respect RPC_URL env var via create_default_agent(use_env=True)
    agent = create_default_agent(use_env=True)

    def fetch_and_store():
        # Use detailed summarizer to generate top_transfers and a richer summary
        try:
            from src import tools
            # Determine block number: if RPC is available, ask for latest block, otherwise fallback
            if agent.rpc_url or agent.use_env:
                bn = tools.get_latest_block(agent.rpc_url, use_env=agent.use_env)
            else:
                bn = agent.get_latest_block_summary().get("block_number")
            blk = tools.get_block_details(bn, agent.rpc_url, use_env=agent.use_env)
        except Exception as e:
            print(f"Block fetch error: {e}")
            blk = None

        if blk:
            detailed = tools.detailed_summarize_block(blk)
            # Build the block_data to store, matching storage expectations
            block_data = {
                "block_number": detailed.get("block_number") or blk.get("number"),
                "timestamp": detailed.get("timestamp") or blk.get("timestamp"),
                "miner": detailed.get("miner") or blk.get("miner"),
                "transactions": detailed.get("transactions") or len(blk.get("transactions", [])),
                "summary": detailed.get("summary"),
                "top_transfers": detailed.get("top_transfers"),
            }
        else:
            # Fall back to agent summary
            result = agent.get_latest_block_summary()
            print("Fetched result summary:")
            print(json.dumps(result, indent=2))
            block_data = {
                "block_number": result.get("block_number"),
                "timestamp": result.get("timestamp"),
                "miner": result.get("miner"),
                "transactions": result.get("transactions"),
                "summary": result.get("summary"),
                "top_transfers": None,
            }

        # debug: show what we'll store
        print(f"Storing block: {block_data.get('block_number')}, txs: {block_data.get('transactions')}")

        # If dry-run requested, print the payload and skip DB writes
        txs = blk.get("transactions", []) if blk else []
        # Normalize transactions for printing (include value_eth when possible)
        printable_txs = []
        for tx in txs[: args.tx_limit or None]:
            # attempt to get normalized ETH value using storage helper
            value_eth = None
            try:
                value_eth = storage._wei_to_eth(tx.get("value") if isinstance(tx, dict) else tx)
            except Exception:
                value_eth = None
            printable_txs.append({
                "hash": tx.get("hash") if isinstance(tx, dict) else tx,
                "from": tx.get("from") if isinstance(tx, dict) else None,
                "to": tx.get("to") if isinstance(tx, dict) else None,
                "value_eth": value_eth,
            })

        payload = {
            "block": block_data,
            "transactions": printable_txs,
        }

        if args.dry_run:
            print("DRY RUN - payload:")
            print(json.dumps(payload, indent=2))
            return
        else:
            # Store block and transactions using storage helpers with tx_limit
            try:
                storage.store_block(block_data)
                storage.store_transactions(block_data["block_number"], txs, tx_limit=args.tx_limit)
            except Exception as e:
                print(f"Storage error: {e}")

        # Now query the DB to show stored block and transactions
        conn = get_connection()
        try:
            cur = conn.cursor()
            # Query the specific block we just stored so the output reflects the latest run
            cur.execute("SELECT block_number, timestamp, miner, transaction_count, summary FROM blocks WHERE block_number = %s LIMIT 1;", (block_data["block_number"],))
            row = cur.fetchone()
            print("\nLatest stored block row:")
            print(row)

            cur.execute("SELECT tx_hash, from_address, to_address, value_eth FROM transactions WHERE block_number = %s LIMIT 5;", (block_data["block_number"],))
            tx_rows = cur.fetchall()
            print("\nSample transactions:")
            for tr in tx_rows:
                print(tr)
            cur.close()
        finally:
            conn.close()

    # Single run or loop
    if args.loop:
        print(f"Starting loop mode, polling every {args.interval} seconds. Press Ctrl+C to stop.")
        try:
            while True:
                fetch_and_store()
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("Loop stopped by user.")
    else:
        fetch_and_store()


if __name__ == "__main__":
    main()
