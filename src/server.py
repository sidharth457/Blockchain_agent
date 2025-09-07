"""Small FastAPI server exposing the agent endpoints."""
from __future__ import annotations

from typing import Optional

from fastapi import FastAPI, Query

from src.agent import create_default_agent


app = FastAPI(title="Blockchain End-Block AI Agent")


@app.get("/latest-block-summary")
def latest_block_summary(rpc_url: Optional[str] = Query(None), use_env: bool = Query(False)):
    agent = create_default_agent(rpc_url=rpc_url, use_env=use_env)
    return agent.get_latest_block_summary()


@app.get("/latest-transaction-wallets")
def latest_transaction_wallets(rpc_url: Optional[str] = Query(None), use_env: bool = Query(False)):
    """Return the latest transaction's `tx_hash`, `from`, and `to` for compliance checks."""
    agent = create_default_agent(rpc_url=rpc_url, use_env=use_env)
    return agent.get_latest_transaction_wallets()


def run_server(host: str = "127.0.0.1", port: int = 8000) -> None:
    import uvicorn

    uvicorn.run(app, host=host, port=port)
