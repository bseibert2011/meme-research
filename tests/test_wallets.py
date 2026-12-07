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
