from collector.wallets import score_wallet, qualifies


def t(mint, side, sol, tokens, ts):
    return {"mint": mint, "side": side, "sol": sol, "tokens": tokens, "ts": ts}


def test_score_counts_closed_round_trips_only():
    trades = [
        t("A", "buy", 1.0, 100, "2026-12-01T00:00:00+00:00"),
        t("A", "sell", 3.0, 100, "2026-12-01T01:00:00+00:00"),   # +2, held 60 min
        t("B", "buy", 1.0, 100, "2026-12-02T00:00:00+00:00"),
        t("B", "sell", 0.5, 95, "2026-12-02T00:30:00+00:00"),    # -0.5 (95% sold = closed), 30 min
        t("C", "buy", 1.0, 100, "2026-12-03T00:00:00+00:00"),    # still open -> ignored
    ]
    s = score_wallet(trades)
    assert s["closed"] == 2 and s["wins"] == 1
    assert s["win_rate"] == 0.5
    assert s["pnl_sol"] == 1.5
    assert s["best_share"] == 1.0
    assert s["median_hold_min"] == 45.0


def test_sells_without_recorded_buy_are_ignored():
    s = score_wallet([t("A", "sell", 5.0, 100, "2026-12-01T00:00:00+00:00")])
    assert s["closed"] == 0 and s["pnl_sol"] == 0.0


def test_qualifies_rules():
    base = {"closed": 10, "win_rate": 0.5, "pnl_sol": 4.0, "best_share": 0.4}
    assert qualifies(base)
    assert not qualifies({**base, "closed": 7})          # too few coins
    assert not qualifies({**base, "win_rate": 0.4})
    assert not qualifies({**base, "pnl_sol": -1})
    assert not qualifies({**base, "best_share": 0.8})    # one lucky hit


def test_run_wallets_stops_at_deadline_and_keeps_cursor(tmp_path, monkeypatch):
    import time
    from datetime import datetime, timezone
    from collector import wallets, storage
    monkeypatch.setattr(storage, "STATE_DIR", tmp_path / "state")
    monkeypatch.setattr(wallets, "DATA_DIR", tmp_path / "data")
    storage.save_state("wallets", {"wallets": [{"address": "W1"}, {"address": "W2"}]})
    storage.save_state("wallet_cursor", {"W2": "OLD"})

    class FakeHelius:
        blocked = False
        def call(self, method, params):
            return [{"signature": "NEW", "err": None}]

    s = wallets.run_wallets(FakeHelius(), datetime(2026, 12, 7, tzinfo=timezone.utc), deadline=time.time() - 1)
    assert s["skipped_for_time"] == 2
    assert storage.load_state("wallet_cursor", {}) == {"W2": "OLD"}


def _ts(sec):
    from datetime import datetime, timedelta, timezone
    return (datetime(2026, 12, 1, 14, tzinfo=timezone.utc) + timedelta(seconds=sec)).isoformat()


def test_a_person_with_a_busy_wallet_is_not_a_bot():
    from collector.wallets import behavior
    trades = []
    for i in range(12):                                  # 12 coins over 4 days, held 20 min to 5 h, varied sizes
        start = i * 8 * 3600
        trades += [t(f"M{i}", "buy", 0.5 + 0.37 * i, 100, _ts(start)),
                   t(f"M{i}", "sell", 0.9 + 0.3 * i, 100, _ts(start + 1200 + 1500 * i))]
    b = behavior(trades)
    assert not b["bot"] and b["reasons"] == []


def test_machine_like_trading_is_a_bot_and_says_why():
    from collector.wallets import behavior
    snipe = []
    for i in range(30):                                  # same size every time, out within 20 s
        snipe += [t(f"S{i}", "buy", 1.0, 100, _ts(i * 600)), t(f"S{i}", "sell", 1.05, 100, _ts(i * 600 + 20))]
    b = behavior(snipe)
    assert b["bot"] and any("median hold" in r for r in b["reasons"]) and any("same size" in r for r in b["reasons"])
    sandwich = []
    for i in range(4):                                   # buy and sell the same coin within 1 second
        sandwich += [t(f"W{i}", "buy", 2.0 + i, 100, _ts(i * 7200)), t(f"W{i}", "sell", 2.1 + i, 100, _ts(i * 7200 + 1))]
    sandwich += [t("X", "buy", 1.3, 100, _ts(40000)), t("X", "sell", 1.9, 100, _ts(52000))]
    assert any("within 2 s" in r for r in behavior(sandwich)["reasons"])
    fast = [t(f"F{i}", "buy" if i % 2 == 0 else "sell", 0.2 + (i % 7) * 0.1, 10, _ts(i * 120)) for i in range(400)]
    assert any("swaps a day" in r for r in behavior(fast)["reasons"])


def test_seed_history_pages_back_and_stops_at_enough_swaps(monkeypatch):
    from datetime import datetime, timezone
    from collector import seed

    now = datetime(2026, 12, 13, tzinfo=timezone.utc)

    class FakeHelius:
        blocked = False
        def __init__(self):
            self.calls = []
        def call(self, method, params):
            self.calls.append(method)
            if method == "getSignaturesForAddress":
                n = len([c for c in self.calls if c == method])
                if n > 2:
                    return []
                base = int(now.timestamp()) - (n - 1) * 1000 * 60
                return [{"signature": f"s{n}-{i}", "blockTime": base - i * 60, "err": None} for i in range(1000)]
            return {"sig": params[0]}

    def fake_parse(tx, wallet):                           # every 5th transaction is a swap, the rest is spam
        i = int(tx["sig"].split("-")[1])
        if i % 5:
            return None
        return {"ts": datetime.fromtimestamp(now.timestamp() - i * 60, timezone.utc).isoformat(), "mint": f"M{i % 7}",
                "side": "buy" if i % 10 == 0 else "sell", "sol": 1.0 + (i % 13) * 0.1, "tokens": 100}

    monkeypatch.setattr(seed, "parse_swap", fake_parse)
    h = FakeHelius()
    out = seed.wallet_history(h, "W", now)
    assert out["signatures"] == 2000 and out["opened"] <= seed.HISTORY_TX
    assert len(out["swaps"]) == seed.HISTORY_SWAPS and "behavior" in out
