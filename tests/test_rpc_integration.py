import types


def test_web3_path_monkeypatch(monkeypatch):
    """Mock Web3 so tools will use the web3 path without network calls."""
    # Create a fake Web3 with the attributes used in tools.py
    class FakeTx:
        def __init__(self, h, fr, to, value):
            self.hash = h
            self.from_ = fr
            self.to = to
            self.value = value

    class FakeBlock:
        def __init__(self):
            self.number = 999
            self.timestamp = 1700000000
            # simple list-like transactions
            tx1 = types.SimpleNamespace(hash=bytes.fromhex('00'*32), from_='0xA', to='0xB', value=150)
            tx2 = types.SimpleNamespace(hash=bytes.fromhex('01'*32), from_='0xC', to='0xD', value=2)
            self.transactions = [tx1, tx2]

    class FakeEth:
        def __init__(self):
            self.block_number = 999

        def get_block(self, block_number, full_transactions=True):
            return FakeBlock()

    class FakeWeb3:
        def __init__(self):
            self.eth = FakeEth()

        def is_connected(self):
            return True

    # monkeypatch Web3 in the src.tools module
    import src.tools as tools

    class FakeWeb3Factory:
        # Provide an HTTPProvider attribute (ignored by our fake)
        @staticmethod
        def HTTPProvider(url=None):
            return None

        def __call__(self, provider=None):
            return FakeWeb3()

    monkeypatch.setattr(tools, "Web3", FakeWeb3Factory())

    # call get_latest_block with a fake rpc_url and ensure it returns our fake number
    bn = tools.get_latest_block(rpc_url="http://fake", use_env=False)
    assert bn == 999

    bd = tools.get_block_details(999, rpc_url="http://fake", use_env=False)
    assert bd["number"] == 999
    assert bd["transactions"] and len(bd["transactions"]) == 2
