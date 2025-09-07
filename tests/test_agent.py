import os
import sys

# Ensure project root is on sys.path so `src` imports work when running pytest
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent import create_default_agent


def test_get_latest_block_summary_structure():
    agent = create_default_agent()
    out = agent.get_latest_block_summary()
    assert isinstance(out, dict)
    assert out["block_number"] == 12345678
    assert out["transactions"] == 2
    assert "largest" not in out
    assert "summary" in out and isinstance(out["summary"], str)
