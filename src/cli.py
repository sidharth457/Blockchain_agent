"""Simple CLI for the Blockchain End-Block AI Agent.

Usage:
  python -m src.cli --rpc-url <RPC_URL>
  python -m src.cli --use-env
  python -m src.cli --serve  # run FastAPI server
"""
from __future__ import annotations

import argparse
import os
from typing import Optional

from src.agent import create_default_agent


def main(argv: Optional[list[str]] = None) -> None:
    p = argparse.ArgumentParser(prog="agent-cli")
    p.add_argument("--rpc-url", type=str, help="RPC URL to use for blockchain queries")
    p.add_argument("--use-env", action="store_true", help="Read RPC_URL from environment")
    p.add_argument("--serve", action="store_true", help="Run the FastAPI server instead of one-off query")
    args = p.parse_args(argv)

    if args.serve:
        # import here to avoid requiring FastAPI for tests that don't use it
        from src.server import run_server

        run_server()
        return

    rpc = args.rpc_url
    if args.use_env and not rpc:
        rpc = os.getenv("RPC_URL")

    agent = create_default_agent(rpc_url=rpc, use_env=bool(args.use_env))
    out = agent.get_latest_block_summary()
    print(out)


if __name__ == "__main__":
    main()
