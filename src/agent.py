"""Minimal agent orchestration for Blockchain End-Block AI Agent.

This module provides a simple Agent class that uses tool functions to fetch
the latest block and produce a summarized response. Tools are kept in
`src.tools` and are simple to replace with real implementations.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from src import tools
import storage


@dataclass
class Agent:
    """Simple agent that orchestrates tool calls."""

    rpc_url: str | None = None
    use_env: bool = False

    store_db: bool = False

    def get_latest_block_summary(self) -> Dict[str, Any]:
        """Fetch latest block and return structured + natural language summary."""
        block_number = tools.get_latest_block(self.rpc_url, use_env=self.use_env)
        block_data = tools.get_block_details(block_number, self.rpc_url, use_env=self.use_env)
        summary = tools.summarize_block(block_data)

        result = {
            "block_number": block_number,
            "timestamp": block_data.get("timestamp"),
            "transactions": len(block_data.get("transactions", [])),
            "miner": block_data.get("miner"),
            "summary": summary,
        }

        if self.store_db:
            # prepare transactions: ensure value_eth present
            txs = []
            for tx in block_data.get("transactions", []):
                txs.append({
                    "hash": tx.get("hash"),
                    "from": tx.get("from"),
                    "to": tx.get("to"),
                    "value_eth": tx.get("value") if isinstance(tx.get("value"), (int, float)) else None,
                })
            try:
                storage.store_block(result)
                storage.store_transactions(block_number, txs)
            except Exception:
                # storage failures should not break the agent; log or ignore
                pass

        return result

    def get_latest_transaction_wallets(self) -> Dict[str, str | None]:
        """Return the latest transaction's wallet ids for quick compliance checks.

        Returns a dict: {"tx_hash": str, "from": str | None, "to": str | None}
        If no transactions are available, values will be None.
        """
        block_number = tools.get_latest_block(self.rpc_url, use_env=self.use_env)
        block_data = tools.get_block_details(block_number, self.rpc_url, use_env=self.use_env)
        txs = block_data.get("transactions", []) or []
        if not txs:
            return {"tx_hash": None, "from": None, "to": None}
        # assume transactions are ordered; take the first full tx or last element
        latest = txs[0] if isinstance(txs, list) and txs else None
        # If tx is a hash string, we can't extract wallets here
        if isinstance(latest, str):
            return {"tx_hash": latest, "from": None, "to": None}

        return {
            "tx_hash": latest.get("hash"),
            "from": latest.get("from"),
            "to": latest.get("to"),
        }


def create_default_agent(rpc_url: str | None = None, use_env: bool = False) -> Agent:
    return Agent(rpc_url=rpc_url, use_env=use_env)


if __name__ == "__main__":
    # quick CLI: respect RPC_URL env if present
    import os

    rpc = os.getenv("RPC_URL")
    use_env_flag = False
    # if RPC_URL present in env, default to using it
    if rpc:
        use_env_flag = True
    agent = create_default_agent(rpc_url=rpc, use_env=use_env_flag)
    out = agent.get_latest_block_summary()
    print(out)
