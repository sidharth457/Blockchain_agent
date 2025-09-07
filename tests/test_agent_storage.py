from src.agent import create_default_agent


def test_agent_store_db_calls(monkeypatch):
    agent = create_default_agent()

    called = {"block": False, "txs": False}

    def fake_store_block(b):
        called["block"] = True

    def fake_store_transactions(bn, txs):
        called["txs"] = True

    monkeypatch.setattr("storage.store_block", fake_store_block)
    monkeypatch.setattr("storage.store_transactions", fake_store_transactions)

    # Create an agent and force store_db True
    agent = create_default_agent()
    agent.store_db = True
    out = agent.get_latest_block_summary()
    assert called["block"] is True
    assert called["txs"] is True
