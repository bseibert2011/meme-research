from solders.keypair import Keypair
from solders.pubkey import Pubkey

from collector import helius as H

WALLET_A = str(Keypair().pubkey())
WALLET_B = str(Keypair().pubkey())
POOL_PDA = str(Pubkey.find_program_address([b"pool"], Pubkey.from_string("11111111111111111111111111111111"))[0])


class FakeHelius(H.Helius):
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def call(self, method, params):
        self.calls.append(method)
        return self.responses[method]


def test_top10_excludes_off_curve_owners():
    resp = {
        "getTokenLargestAccounts": {"value": [
            {"address": "acc_pool", "uiAmount": 600.0},
            {"address": "acc_a", "uiAmount": 100.0},
            {"address": "acc_b", "uiAmount": 50.0},
        ]},
        "getTokenSupply": {"value": {"uiAmount": 1000.0}},
        "getMultipleAccounts": {"value": [
            {"data": {"parsed": {"info": {"owner": POOL_PDA}}}},
            {"data": {"parsed": {"info": {"owner": WALLET_A}}}},
            {"data": {"parsed": {"info": {"owner": WALLET_B}}}},
        ]},
    }
    s = H.holder_stats(FakeHelius(resp), "MINT")
    assert s["top1_pct"] == 10.0
    assert s["top10_pct"] == 15.0
    assert s["pool_held_pct"] == 60.0


def test_holder_stats_empty_when_rpc_fails():
    resp = {"getTokenLargestAccounts": None, "getTokenSupply": None, "getMultipleAccounts": None}
    s = H.holder_stats(FakeHelius(resp), "MINT")
    assert s == {"top1_pct": "", "top10_pct": "", "pool_held_pct": ""}


def test_mint_info_flags_authorities():
    resp = {"getAccountInfo": {"value": {"data": {"parsed": {"info": {
        "mintAuthority": None, "freezeAuthority": WALLET_A, "decimals": 6, "supply": "1000000000"}}}}}}
    m = H.mint_info(FakeHelius(resp), "MINT")
    assert m == {"mint_authority": False, "freeze_authority": True}


def test_credit_guard_blocks_over_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(H, "credits_path", lambda: tmp_path / "credits.json")
    h = H.Helius("KEY", session=None)
    h.used = H.CREDIT_LIMIT
    assert h.call("getHealth", []) is None
    assert h.blocked


def test_credits_from_all_jobs_count_toward_limit(tmp_path, monkeypatch):
    import json
    monkeypatch.setattr(H, "credits_path", lambda: tmp_path / "credits.json")
    month = H._month()
    (tmp_path / "credits_seed.json").write_text(json.dumps({"month": month, "used": 300}))
    (tmp_path / "credits.json").write_text(json.dumps({"month": month, "used": 200}))
    h = H.Helius("KEY")
    assert h.used == 500
    h.used += 10
    h.save_credits()
    assert json.loads((tmp_path / "credits.json").read_text())["used"] == 210


class _Resp:
    status_code = 200

    def __init__(self, body):
        self.body = body

    def json(self):
        return self.body


class _Session:
    """Answers each POST with the next canned body and remembers what was asked."""
    def __init__(self, bodies):
        self.bodies = list(bodies)
        self.sent = []

    def post(self, url, json, timeout):
        self.sent.append(json)
        return _Resp(self.bodies.pop(0))


VERSION_1_ERROR = {"code": -32015, "message": "Transaction version (1) is not supported by the requesting client. "
                   "Please try the request again with the following configuration parameter: "
                   "\"maxSupportedTransactionVersion\": 1"}


def test_newer_transaction_version_is_asked_for_again(tmp_path, monkeypatch):
    # Nightly review 2026-12-24: from Dec 22 most of 2TM8's transactions came back with this error, every time, so the
    # retries could never load them and its trades were dropped.
    monkeypatch.setattr(H, "credits_path", lambda: tmp_path / "credits.json")
    monkeypatch.setattr(H, "MIN_GAP", 0)
    s = _Session([{"error": VERSION_1_ERROR}, {"result": {"slot": 5}}])
    h = H.Helius("KEY", session=s)
    opts = {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}
    assert h.call("getTransaction", ["SIG", opts]) == {"slot": 5}
    assert [b["params"][1]["maxSupportedTransactionVersion"] for b in s.sent] == [0, 1]
    assert opts["maxSupportedTransactionVersion"] == 0          # the shared options are not changed
    assert h.errors == 0 and h.used == 2                         # both calls are counted as credits


def test_other_rpc_errors_are_still_not_retried(tmp_path, monkeypatch):
    monkeypatch.setattr(H, "credits_path", lambda: tmp_path / "credits.json")
    monkeypatch.setattr(H, "MIN_GAP", 0)
    s = _Session([{"error": {"code": -32009, "message": "Slot skipped"}}])
    h = H.Helius("KEY", session=s)
    assert h.call("getTransaction", ["SIG", {"maxSupportedTransactionVersion": 0}]) is None
    assert len(s.sent) == 1 and h.errors == 1
