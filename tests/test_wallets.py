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


def test_a_telegram_bot_user_with_a_preset_buy_size_is_still_a_person():
    from collector.wallets import behavior
    trades = []
    for i in range(25):                                  # always 0.5 SOL, holds for hours
        trades += [t(f"P{i}", "buy", 0.5, 100, _ts(i * 9000)), t(f"P{i}", "sell", 0.6, 100, _ts(i * 9000 + 7200))]
    b = behavior(trades)
    assert not b["bot"] and b["also"] == ["every buy the same size"]


def test_machine_like_trading_is_a_bot_and_says_why():
    from collector.wallets import behavior
    snipe = []
    for i in range(30):                                  # same size every time, out within 20 s
        snipe += [t(f"S{i}", "buy", 1.0, 100, _ts(i * 600)), t(f"S{i}", "sell", 1.05, 100, _ts(i * 600 + 20))]
    b = behavior(snipe)
    assert b["bot"] and any("within 60 s" in r for r in b["reasons"]) and b["also"] == ["every buy the same size"]
    sandwich = []
    for i in range(4):                                   # buy and sell the same coin within 1 second
        sandwich += [t(f"W{i}", "buy", 2.0 + i, 100, _ts(i * 7200)), t(f"W{i}", "sell", 2.1 + i, 100, _ts(i * 7200 + 1))]
    sandwich += [t("X", "buy", 1.3, 100, _ts(40000)), t("X", "sell", 1.9, 100, _ts(52000))]
    assert any("within 2 s" in r for r in behavior(sandwich)["reasons"])
    many = [t(f"F{i}", "buy" if i % 2 == 0 else "sell", 0.2 + (i % 7) * 0.1, 10, _ts(i * 3600)) for i in range(40)]
    assert any("swaps a day" in r for r in behavior(many, est_swaps_per_day=450.0)["reasons"])


def test_a_short_window_cannot_make_a_long_holder_look_like_a_flipper():
    from collector.wallets import behavior
    # a 2-hour stretch of a wallet that holds for hours: the only round trips seen inside it are 2 quick ones,
    # the other buys were sold after the window ended (not seen)
    trades = [t(f"Q{i}", "buy", 0.4 + i * 0.1, 100, _ts(i * 600)) for i in range(10)]
    trades += [t("Q0", "sell", 0.5, 100, _ts(30)), t("Q1", "sell", 0.6, 100, _ts(640))]
    b = behavior(trades, windows=[(_ts(0), _ts(7200))])
    assert not b["bot"] and b["flip_share"] == 0.2


def test_qualifying_needs_trades_on_several_days():
    from collector.wallets import qualifies
    base = {"closed": 10, "win_rate": 0.5, "pnl_sol": 4.0, "best_share": 0.4, "days": 4}
    assert qualifies(base) and not qualifies({**base, "days": 1})        # one lucky afternoon


def test_seed_reads_stretches_spread_over_the_month():
    from collector.seed import spread_blocks, HISTORY_TX, BLOCKS
    assert spread_blocks(500) == [list(range(500))]
    bl = spread_blocks(20000)
    assert len(bl) == BLOCKS and sum(len(b) for b in bl) == HISTORY_TX
    assert bl[0][0] == 0 and bl[-1][-1] == 19999 and all(b == list(range(b[0], b[0] + len(b))) for b in bl)


def test_seed_history_lists_the_whole_month_and_opens_spread_stretches(monkeypatch):
    from datetime import datetime, timezone
    from collector import seed

    now = datetime(2026, 12, 13, tzinfo=timezone.utc)

    class FakeHelius:
        blocked = False
        def __init__(self):
            self.calls = []
        def call(self, method, params):
            self.calls.append((method, params[0]))
            if method == "getSignaturesForAddress":
                n = len([c for c in self.calls if c[0] == method])
                if n > 3:
                    return []
                return [{"signature": f"s-{(n - 1) * 1000 + i}", "blockTime": int(now.timestamp()) - ((n - 1) * 1000 + i) * 600,
                         "err": None} for i in range(1000)]
            return {"sig": params[0]}

    def fake_parse(tx, wallet):                           # every 5th transaction is a swap, the rest is spam
        i = int(tx["sig"].split("-")[1])
        if i % 5:
            return None
        return {"ts": datetime.fromtimestamp(now.timestamp() - i * 600, timezone.utc).isoformat(), "mint": f"M{i % 7}",
                "side": "buy" if i % 10 == 0 else "sell", "sol": 1.0 + (i % 13) * 0.1, "tokens": 100}

    monkeypatch.setattr(seed, "parse_swap", fake_parse)
    out = seed.wallet_history(FakeHelius(), "W", now)
    assert out["signatures"] == 3000 * 0 + len([1 for k in range(3000) if k * 600 <= 30 * 86400])
    assert out["opened"] == seed.HISTORY_TX and out["windows"] == seed.BLOCKS
    ts = sorted(x["ts"] for x in out["swaps"])
    assert (datetime.fromisoformat(ts[-1]) - datetime.fromisoformat(ts[0])).days >= 18      # spread over the month


def test_parallel_workers_share_one_pace(monkeypatch, tmp_path):
    import threading, time
    from collector import helius as hmod
    monkeypatch.setattr(hmod, "STATE_DIR", tmp_path)
    monkeypatch.setattr(hmod, "MIN_GAP", 0.02)

    class S:
        times = []
        def post(self, *a, **k):
            S.times.append(time.time())
            class R:
                status_code = 200
                def json(self):
                    return {"result": 1}
            return R()

    h = hmod.Helius("k", session=S())
    th = [threading.Thread(target=lambda: [h.call("getTransaction", ["x"]) for _ in range(10)]) for _ in range(4)]
    [t.start() for t in th]
    [t.join() for t in th]
    ts = sorted(S.times)
    assert h.used == 40 and len(ts) == 40
    assert min(b - a for a, b in zip(ts, ts[1:])) > 0.015            # never faster than the pace, even with 4 workers


def test_held_rugs_count_as_losses():
    """The desk's example: 9 winners sold, 11 coins held to zero. It used to score 100%."""
    from collector.wallets import score_wallet, unsold_mints
    trades = []
    for i in range(20):
        trades.append(t(f"C{i}", "buy", 1.0, 1000, _ts(i * 20000)))
        if i < 9:
            trades.append(t(f"C{i}", "sell", 1.5, 1000, _ts(i * 20000 + 3600)))
    old = score_wallet(trades)
    assert old["win_rate"] == 1.0 and old["trades_counted"] == 9          # the blind spot
    held = {f"C{i}": 1000.0 for i in range(9, 20)}
    s = score_wallet(trades, held, {})                                     # dead coins: no price
    assert s["held_bags"] == 11 and s["closed"] == 9 and s["trades_counted"] == 20
    assert s["win_rate"] == 0.45 and s["pnl_sol"] == round(9 * 0.5 - 11 * 1.0, 6) and s["never_sold_share"] == 0.55
    assert sorted(unsold_mints(trades)) == sorted(held)


def test_a_held_coin_that_is_still_alive_counts_at_todays_price():
    from collector.wallets import score_wallet
    trades = [t("A", "buy", 1.0, 1000, _ts(0)), t("A", "sell", 0.6, 400, _ts(600))]   # sold 40%, still holds 600
    s = score_wallet(trades, {"A": 600.0}, {"A": 0.002})                   # 600 x 0.002 = 1.2 SOL left
    assert s["held_bags"] == 1 and s["pnl_sol"] == round(0.6 + 1.2 - 1.0, 6) and s["wins"] == 1
    assert score_wallet(trades, {"A": 5000.0}, {"A": 0.002})["held_value_sol"] == 1.2   # never more than it bought


def test_coins_moved_out_or_sold_unseen_stay_out_of_the_score():
    from collector.wallets import score_wallet
    trades = [t("A", "buy", 1.0, 1000, _ts(0)), t("B", "buy", 1.0, 1000, _ts(10)), t("B", "sell", 2.0, 1000, _ts(900))]
    s = score_wallet(trades, {}, {})
    assert s["unknown_exits"] == 1 and s["trades_counted"] == 1 and s["win_rate"] == 1.0
    assert score_wallet(trades)["unknown_exits"] == ""                    # holdings unknown: same as before


def test_holdings_reads_both_token_programs():
    from collector.wallets import TOKEN_PROGRAMS, holdings

    def acc(mint, ui):
        return {"account": {"data": {"parsed": {"info": {"mint": mint, "tokenAmount": {"uiAmount": ui, "amount": "0", "decimals": 6}}}}}}

    class H:
        calls = []
        def call(self, method, params):
            H.calls.append(params[1]["programId"])
            return {"value": [acc("OLD", 5.0), acc("ZERO", 0.0)]} if params[1]["programId"] == TOKEN_PROGRAMS[0] \
                else {"value": [acc("NEW", 7.0)]}
    assert holdings(H(), "W") == {"OLD": 5.0, "NEW": 7.0} and H.calls == list(TOKEN_PROGRAMS)

    class Down:
        def call(self, method, params):
            return None
    assert holdings(Down(), "W") is None


def test_token_prices_skip_dead_coins():
    from collector.gecko import Gecko
    g = Gecko(min_gap=0)
    g.get = lambda path, params=None: {"data": {"attributes": {"token_prices": {"A": "0.5", "B": None, "C": "0"}}}}
    assert g.token_prices_usd(["A", "B", "C"]) == {"A": 0.5}


def test_quick_screen_spots_machines_from_one_page():
    from collector.seed import machine_rate
    fast = [{"blockTime": 1_000_000 - i * 4} for i in range(1000)]            # 1,000 tx in ~67 minutes
    slow = [{"blockTime": 1_000_000 - i * 600} for i in range(1000)]          # 1,000 tx over ~7 days
    assert machine_rate(fast) > 20000 and machine_rate(slow) == 0
    assert machine_rate(fast[:400]) == 0                                       # fewer than 1,000: a quieter wallet


def test_quietest_4h_share_is_diagnostic_only():
    from collector.wallets import behavior
    day = [{"ts": f"2026-12-{d:02d}T{h:02d}:30:00+00:00", "mint": f"M{d}{h}", "side": "buy", "sol": 0.1 + h / 100}
           for d in range(1, 11) for h in range(8, 24)]            # trades 08:00-23:59 UTC every day, sleeps 00-08
    b = behavior(day)
    assert b["quietest_4h_share"] == 0.0 and not b["bot"]
    even = [{"ts": f"2026-12-{d:02d}T{h:02d}:30:00+00:00", "mint": f"M{d}{h}", "side": "buy", "sol": 0.1 + h / 100}
            for d in range(1, 11) for h in range(24)]
    assert behavior(even)["quietest_4h_share"] == round(4 / 24, 3)


def test_unknown_exits_show_their_worst_case():
    """Nightly review 2026-12-19: in the Dec 19 seed, 3 of the 7 kept wallets had 28-41% of their coins as unknown
    exits (F3qp: 82 unknown vs 117 sold), which stay out of the score. A coin dumped or burned in a stretch we didn't
    read is a loss we can't see, so the scores file now shows what was spent on them and the result if all were lost."""
    from collector.wallets import score_wallet
    trades = [t("A", "buy", 1.0, 1000, _ts(0)),                                   # bought, gone, never seen sold
              t("C", "buy", 1.0, 1000, _ts(5)), t("C", "sell", 0.3, 300, _ts(50)),  # 30% sold, rest gone
              t("B", "buy", 1.0, 1000, _ts(10)), t("B", "sell", 2.0, 1000, _ts(900))]
    s = score_wallet(trades, {}, {})
    assert s["unknown_exits"] == 2 and s["pnl_sol"] == 1.0
    assert s["unknown_cost_sol"] == round(1.0 + 0.7, 6)
    assert s["pnl_sol_if_unknown_lost"] == round(1.0 - 1.7, 6)
    assert score_wallet(trades)["unknown_cost_sol"] == ""                 # holdings unknown: can't tell


def _live_setup(tmp_path, monkeypatch):
    from collector import wallets, storage
    monkeypatch.setattr(storage, "STATE_DIR", tmp_path / "state")
    monkeypatch.setattr(wallets, "DATA_DIR", tmp_path / "data")
    storage.save_state("wallets", {"wallets": [{"address": "W1"}]})
    storage.save_state("wallet_cursor", {"W1": "OLD"})
    monkeypatch.setattr(wallets, "parse_swap", lambda tx, w: {"sig": tx["sig"], "ts": "2026-12-22T11:00:00+00:00",
                                                              "wallet": w, "mint": "M", "side": "buy", "sol": 1.0,
                                                              "tokens": 10.0, "price_sol": 0.1} if tx else None)
    return wallets, storage


def test_live_failed_transaction_is_retried_next_run_not_lost(tmp_path, monkeypatch):
    # Nightly review 2026-12-23: since Dec 22 10:30 UTC most of 2TM8's new transactions failed to load (277 Helius errors
    # in 90 runs, 14 swaps kept vs 208 on Dec 21), and the cursor moved past them, so those trades were lost for good.
    from datetime import datetime, timezone
    wallets, storage = _live_setup(tmp_path, monkeypatch)
    now = datetime(2026, 12, 22, 11, 15, tzinfo=timezone.utc)

    class FlakyHelius:
        blocked = False
        def __init__(self, sigs, down):
            self.sigs, self.down = sigs, down
        def call(self, method, params):
            if method == "getSignaturesForAddress":
                return [{"signature": s, "err": None} for s in self.sigs]
            return None if params[0] in self.down else {"sig": params[0]}

    got = []
    monkeypatch.setattr(wallets, "write_rows", lambda path, rows: got.append(list(rows)))
    s1 = wallets.run_wallets(FlakyHelius(["S2", "S1"], down={"S1"}), now)
    assert [r["sig"] for r in got[-1]] == ["S2"] and s1["tx_failed"] == 1
    assert storage.load_state("wallet_cursor", {}) == {"W1": "S2"}
    s2 = wallets.run_wallets(FlakyHelius([], down=set()), now)            # no new signatures; S1 loads now
    assert [r["sig"] for r in got[-1]] == ["S1"] and s2["recovered"] == 1 and s2["retry_waiting"] == 0
    assert storage.load_state("wallet_retry", {}) == {}


def test_live_failed_transaction_given_up_after_a_few_runs(tmp_path, monkeypatch):
    from datetime import datetime, timezone
    wallets, storage = _live_setup(tmp_path, monkeypatch)
    now = datetime(2026, 12, 22, 11, 15, tzinfo=timezone.utc)

    class DownHelius:
        blocked = False
        def __init__(self, sigs):
            self.sigs = sigs
        def call(self, method, params):
            if method == "getSignaturesForAddress":
                return [{"signature": s, "err": None} for s in self.sigs]
            return None

    wallets.run_wallets(DownHelius(["S1"]), now)
    for _ in range(wallets.RETRY_RUNS - 2):          # runs 2-3: still waiting; run 4 is the last try
        s = wallets.run_wallets(DownHelius([]), now)
        assert s["given_up"] == 0 and s["retry_waiting"] == 1
    s = wallets.run_wallets(DownHelius([]), now)
    assert s["given_up"] == 1 and s["retry_waiting"] == 0
    assert storage.load_state("wallet_retry", {}) == {}


def test_helius_records_what_kind_of_error(monkeypatch, tmp_path):
    from collector import helius as hmod
    monkeypatch.setattr(hmod, "credits_path", lambda: tmp_path / "credits.json")

    class R:
        status_code = 200
        def json(self):
            return {"jsonrpc": "2.0", "id": 1, "error": {"code": -32009, "message": "Slot 5 was skipped"}}

    class S:
        def post(self, *a, **k):
            return R()

    h = hmod.Helius("KEY", session=S())
    h._last = 0
    monkeypatch.setattr(hmod, "MIN_GAP", 0)
    assert h.call("getTransaction", ["sig"]) is None
    assert h.errors == 1 and h.error_kinds == {"getTransaction -32009: Slot 5 was skipped": 1}


def test_sell_of_tokens_we_never_saw_bought_counts_only_the_seen_part():
    # Nightly review 2026-12-26: 2TM8 live bought 71,950 FeR8 for 30.35 SOL, then sold 93,410 (more than it bought:
    # the other buys were in transactions we lost) for 38.86 SOL. The full 38.86 counted, a "+8.5 SOL win" sold at a
    # lower price than it paid. Only the proceeds of the tokens we saw bought may count.
    trades = [
        t("A", "buy", 1.0, 100, "2026-12-01T00:00:00+00:00"),     # seen: 100 tokens for 1 SOL
        t("A", "sell", 4.0, 400, "2026-12-01T01:00:00+00:00"),    # sells 400 at the same price (300 bought unseen)
    ]
    s = score_wallet(trades)
    assert s["closed"] == 1
    assert s["pnl_sol"] == 0.0 and s["wins"] == 0


def test_sells_after_the_seen_tokens_are_gone_add_nothing():
    trades = [
        t("A", "buy", 1.0, 100, "2026-12-01T00:00:00+00:00"),
        t("A", "sell", 0.5, 100, "2026-12-01T01:00:00+00:00"),    # -0.5 on the seen tokens
        t("A", "sell", 9.0, 100, "2026-12-01T02:00:00+00:00"),    # tokens from an unseen buy or a transfer in
    ]
    s = score_wallet(trades)
    assert s["closed"] == 1 and s["pnl_sol"] == -0.5


def test_dollar_stablecoins_are_not_scored_as_trades():
    # Nightly review 2026-12-23/26: 2TM8 parks money in USDC (29 SOL<->USDC swaps in 4.5 days). A trip to dollars and
    # back is not a meme-coin trade, but it counted as one that won or lost with SOL's price.
    usdc = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
    trades = [
        t(usdc, "buy", 10.0, 1000, "2026-12-01T00:00:00+00:00"),
        t(usdc, "sell", 12.0, 1000, "2026-12-02T00:00:00+00:00"),
        t("A", "buy", 1.0, 100, "2026-12-01T00:00:00+00:00"),
        t("A", "sell", 0.5, 100, "2026-12-01T01:00:00+00:00"),
    ]
    s = score_wallet(trades)
    assert s["closed"] == 1 and s["pnl_sol"] == -0.5 and s["coins_traded"] == 1


def test_a_wallet_whose_holdings_could_not_be_read_does_not_qualify_on_its_sold_winners_alone():
    """Nightly review 2026-12-30: when the holdings read fails (Helius error), held is None and every coin bought and
    never sold (usually a rug held to zero) drops out of the score: the Dec 13 blind spot comes back. The desk's example
    (9 winners sold, 11 held to zero) then scored 100% and qualified. It must not qualify on an unread holdings list."""
    from collector.wallets import score_wallet, qualifies
    trades = []
    for i in range(20):
        trades.append(t(f"C{i}", "buy", 1.0, 1000, _ts(i * 100000)))
        if i < 9:
            trades.append(t(f"C{i}", "sell", 1.5, 1000, _ts(i * 100000 + 3600)))
    s = score_wallet(trades)                                               # holdings read failed
    assert s["unread_unsold"] == 11
    assert not qualifies(s)
    sold_only = [x for x in trades if x["mint"] in {f"C{i}" for i in range(9)}]
    ok = score_wallet(sold_only)                                           # nothing unsold: no holdings read needed
    assert ok["unread_unsold"] == 0 and qualifies(ok)
    assert score_wallet(trades, {f"C{i}": 1000.0 for i in range(9, 20)}, {})["unread_unsold"] == 0
