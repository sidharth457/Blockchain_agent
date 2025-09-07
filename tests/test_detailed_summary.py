from src.tools import detailed_summarize_block


def test_detailed_summarize_block_basic():
    block_data = {
        "number": 100,
        "timestamp": "2025-09-05T12:00:00Z",
        "miner": "0xMiner",
        "transactions": [
            {"hash": "0x1", "from": "0xA", "to": "0xB", "value": str(150 * 10**18)},
            {"hash": "0x2", "from": "0xC", "to": "0xD", "value": str(2 * 10**18)},
            {"hash": "0x3", "from": "0xE", "to": "0xF", "value": 5 * 10**17},
        ],
    }

    out = detailed_summarize_block(block_data)
    assert out["block_number"] == 100
    assert out["transactions"] == 3
    assert "summary" in out and isinstance(out["summary"], str)
    assert len(out["top_transfers"]) == 3
    # top transfer should be the 150 ETH one
    assert out["top_transfers"][0]["value_eth"] == 150.0
