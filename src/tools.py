"""Tool implementations with optional RPC and Gemini LLM support.

Behavior:
- If an RPC URL is provided (or `RPC_URL` env var is set) the functions will
  attempt to call the JSON-RPC endpoint. On any error they fall back to
  deterministic data so unit tests remain offline-friendly.
- If `GEMINI_API_KEY` is set in the environment (and optionally
  `GEMINI_MODEL`, defaulting to `gemini-2.0-flash`) the `summarize_block`
  function will attempt to call the Google Generative API. On any failure it
  falls back to a simple local summary.

Notes / assumptions:
- The Gemini call uses the Generative API endpoint at
  `https://generativeai.googleapis.com/v1beta2/models/{model}:generate?key=API_KEY`.
  This implementation uses an API key in a query parameter (common for
  Google API keys that start with `AIza...`). If you prefer OAuth/Bearer tokens
  adjust the header accordingly.
- Do NOT commit API keys to the repository. The code reads `GEMINI_API_KEY`
  from the environment at runtime.
"""
from __future__ import annotations

import os
import datetime
from typing import Any, Dict, List, Optional

import requests
try:
    # web3 is optional at runtime; only used when RPC is explicitly opted in.
    from web3 import Web3  # type: ignore
except Exception:
    Web3 = None


def _fallback_block(block_number: int) -> Dict[str, Any]:
    return {
        "number": block_number,
        "timestamp": "2025-09-04T11:45:00Z",
        "miner": "0xabc123...",
        "transactions": [
            {"hash": "0xtx1", "from": "0xA", "to": "0xB", "value": 150},
            {"hash": "0xtx2", "from": "0xC", "to": "0xD", "value": 2},
        ],
    }


def get_latest_block(rpc_url: Optional[str] = None, use_env: bool = False) -> int:
    """Return latest block number from RPC or deterministic fallback.

    RPC is opt-in: a network call is only attempted when `rpc_url` is provided
    or when `use_env` is True (which will read `RPC_URL` from environment).
    This keeps unit tests deterministic and offline-friendly.

    Args:
        rpc_url: Optional RPC URL. If provided, a network call is attempted.
        use_env: If True and `rpc_url` is None, the `RPC_URL` env var is used.
    """
    chosen_rpc = None
    if rpc_url:
        chosen_rpc = rpc_url
    elif use_env:
        chosen_rpc = os.getenv("RPC_URL")

    if not chosen_rpc:
        # No RPC chosen -> deterministic fallback
        return 12345678

    # If web3 is available, prefer it for Ethereum RPCs
    if Web3 is not None:
        try:
            w3 = Web3(Web3.HTTPProvider(chosen_rpc))
            if w3.is_connected():
                return w3.eth.block_number
        except Exception:
            # fall back to lightweight JSON-RPC via requests
            pass

    try:
        payload = {"jsonrpc": "2.0", "method": "eth_blockNumber", "params": [], "id": 1}
        resp = requests.post(chosen_rpc, json=payload, timeout=6)
        resp.raise_for_status()
        data = resp.json()
        hex_num = data.get("result")
        if hex_num:
            return int(hex_num, 16)
    except Exception:
        # any error -> deterministic fallback
        return 12345678


def _hexify_block_number(block_number: int) -> str:
    return hex(block_number)


def _to_iso_timestamp(hex_ts: str) -> str:
    try:
        ts = int(hex_ts, 16)
        return datetime.datetime.utcfromtimestamp(ts).isoformat() + "Z"
    except Exception:
        return "1970-01-01T00:00:00Z"


def get_block_details(block_number: int, rpc_url: Optional[str] = None, use_env: bool = False) -> Dict[str, Any]:
    """Fetch block details from RPC; fall back to deterministic data on error.

    RPC is opt-in: a network call is only attempted when `rpc_url` is provided
    or when `use_env` is True (which will read `RPC_URL` from environment).
    """
    chosen_rpc = None
    if rpc_url:
        chosen_rpc = rpc_url
    elif use_env:
        chosen_rpc = os.getenv("RPC_URL")

    if not chosen_rpc:
        return _fallback_block(block_number)

    # Prefer web3 if available
    if Web3 is not None:
        try:
            w3 = Web3(Web3.HTTPProvider(chosen_rpc))
            if w3.is_connected():
                blk = w3.eth.get_block(block_number, full_transactions=True)
                number = int(blk.number)
                timestamp = datetime.datetime.utcfromtimestamp(int(blk.timestamp)).isoformat() + "Z"
                miner = getattr(blk, "miner", "") or getattr(blk, "coinbase", "")
                txs: List[Dict[str, Any]] = []
                for tx in blk.transactions:
                    # web3 transaction objects provide attributes
                    try:
                        value = int(tx.value)
                    except Exception:
                        value = getattr(tx, "value", 0)
                    txs.append({
                        "hash": getattr(tx, "hash", None) and getattr(tx, "hash").hex(),
                        "from": getattr(tx, "from", None) or getattr(tx, "sender", None),
                        "to": getattr(tx, "to", None),
                        "value": value,
                    })
                return {"number": number, "timestamp": timestamp, "miner": miner, "transactions": txs}
        except Exception:
            # fall back to JSON-RPC requests
            pass

    try:
        hex_bn = _hexify_block_number(block_number)
        payload = {
            "jsonrpc": "2.0",
            "method": "eth_getBlockByNumber",
            "params": [hex_bn, True],
            "id": 1,
        }
        resp = requests.post(chosen_rpc, json=payload, timeout=8)
        resp.raise_for_status()
        data = resp.json()
        blk = data.get("result")
        if not blk:
            return _fallback_block(block_number)

        # Normalize fields
        number = int(blk.get("number", hex(block_number)), 16)
        timestamp = _to_iso_timestamp(blk.get("timestamp", "0x0"))
        miner = blk.get("miner") or blk.get("coinbase") or ""
        txs_raw: List[Dict[str, Any]] = blk.get("transactions", []) or []

        txs: List[Dict[str, Any]] = []
        for tx in txs_raw:
            # tx may be either hash (string) or full tx object
            if isinstance(tx, str):
                txs.append({"hash": tx})
            else:
                value_hex = tx.get("value")
                try:
                    value = int(value_hex, 16) if isinstance(value_hex, str) else int(value_hex or 0)
                except Exception:
                    # leave value as-is
                    value = tx.get("value")
                txs.append({
                    "hash": tx.get("hash"),
                    "from": tx.get("from"),
                    "to": tx.get("to"),
                    "value": value,
                })

        return {"number": number, "timestamp": timestamp, "miner": miner, "transactions": txs}

    except Exception:
        return _fallback_block(block_number)


def _call_gemini(prompt: str, model: Optional[str] = None, api_key: Optional[str] = None) -> Optional[str]:
    """Call Gemini (Generative API) using an API key; returns generated text or None.

    Assumption: This uses the Google Generative API endpoint with the API key
    supplied as a query parameter. If your account uses OAuth/Bearer tokens,
    update this helper to set the Authorization header instead.
    """
    api_key = api_key or os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    model = model or os.getenv("GEMINI_MODEL") or "gemini-2.0-flash"
    endpoint = f"https://generativeai.googleapis.com/v1beta2/models/{model}:generate"
    try:
        body = {
            # lightweight prompt wrapper; adjust according to the exact API shape
            "prompt": {"text": prompt},
            "temperature": 0.2,
            "maxOutputTokens": 256,
        }
        resp = requests.post(f"{endpoint}?key={api_key}", json=body, timeout=12)
        resp.raise_for_status()
        data = resp.json()
        # Try to extract generated text from likely response shapes.
        if isinstance(data, dict):
            # v1beta2 may include 'candidates' or 'output' depending on model
            if "candidates" in data and isinstance(data["candidates"], list):
                text = data["candidates"][0].get("content") or data["candidates"][0].get("output")
                if text:
                    return text if isinstance(text, str) else str(text)
            # fallback: try 'output' -> list of dicts with 'content'
            if "output" in data and isinstance(data["output"], list):
                parts = []
                for o in data["output"]:
                    if isinstance(o, dict):
                        parts.append(o.get("content", ""))
                    else:
                        parts.append(str(o))
                return "\n".join([p for p in parts if p])
            # sometimes a simple 'text' field exists
            if "text" in data:
                return data["text"]
        return None
    except Exception:
        return None


def summarize_block(block_data: Dict[str, Any]) -> str:
    """Summarize the block using Gemini if available; otherwise use a local summary."""
    # Create a compact textual description to send to the LLM
    num = block_data.get("number")
    timestamp = block_data.get("timestamp")
    txs = block_data.get("transactions", [])
    tx_count = len(txs)
    largest = None
    try:
        largest = max(txs, key=lambda t: (t.get("value") or 0)) if txs else None
    except Exception:
        largest = None

    prompt_lines = [f"Summarize the following blockchain block in one short paragraph:", f"Block: {num}", f"Timestamp: {timestamp}", f"Transactions: {tx_count}"]
    if largest:
        largest_str = f"largest transfer {largest.get('value')} from {largest.get('from')} to {largest.get('to')}"
        prompt_lines.append(largest_str)
    # include a few tx hashes (up to 5)
    sample_hashes = [t.get("hash") for t in txs[:5] if t.get("hash")]
    if sample_hashes:
        prompt_lines.append("Sample txs: " + ", ".join(sample_hashes))

    prompt = "\n".join(prompt_lines)

    generated = _call_gemini(prompt)
    if generated:
        return generated.strip()

    # Local fallback deterministic summary
    largest_tx_str = "N/A"
    if largest:
        lv = largest.get("value")
        lf = largest.get("from")
        lt = largest.get("to")
        largest_tx_str = f"{lv} (from {lf} to {lt})"
    return f"Block {num} contained {tx_count} transactions. The largest transfer was {largest_tx_str}."


def _wei_to_eth(value_wei: Any) -> float:
    """Convert wei-like value to ETH as float; safe for strings and ints."""
    try:
        if isinstance(value_wei, str):
            # hex or decimal
            if value_wei.startswith("0x"):
                wei = int(value_wei, 16)
            else:
                wei = int(value_wei)
        else:
            wei = int(value_wei or 0)
        return float(wei) / 1e18
    except Exception:
        return 0.0


def detailed_summarize_block(block_data: Dict[str, Any]) -> Dict[str, Any]:
    """Return a detailed structured summary similar to the attached example.

    Output shape:
    {
      "block_number": int,
      "timestamp": str,
      "miner": str,
      "transactions": int,
      "top_transfers": [ {"from":..., "to":..., "value_eth": float }, ... ],
      "summary": str
    }
    """
    block_number = block_data.get("number")
    timestamp = block_data.get("timestamp")
    miner = block_data.get("miner", "Unknown")
    transactions = block_data.get("transactions", []) or []

    transfers = []
    for tx in transactions:
        try:
            value = tx.get("value")
            value_eth = _wei_to_eth(value)
            transfers.append({
                "from": tx.get("from"),
                "to": tx.get("to"),
                "value_eth": value_eth,
            })
        except Exception:
            continue

    top_transfers = sorted(transfers, key=lambda x: x.get("value_eth", 0.0), reverse=True)[:5]

    summary_lines = [
        f"Block {block_number} (timestamp: {timestamp}) contained {len(transactions)} transactions.",
        f"Miner: {miner}",
        "Top 5 transfers by value (in ETH):",
    ]

    for i, t in enumerate(top_transfers, start=1):
        summary_lines.append(f"{i}. {t['value_eth']} ETH from {t['from']} to {t['to']}")

    return {
        "block_number": block_number,
        "timestamp": timestamp,
        "miner": miner,
        "transactions": len(transactions),
        "top_transfers": top_transfers,
        "summary": "\n".join(summary_lines),
    }

