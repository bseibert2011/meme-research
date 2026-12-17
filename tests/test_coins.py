from datetime import datetime, timedelta, timezone

from collector.coins import passes_traction, update_death, expired, WSOL

NOW = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)


def row(liq=6000, vol=6000, age_h=2, quote=WSOL):
    return {"liquidity_usd": liq, "vol_h1": vol, "quote": quote,
            "created_at": (NOW - timedelta(hours=age_h)).strftime("%Y-%m-%dT%H:%M:%SZ")}


def test_traction_bar():
    assert passes_traction(row(), NOW)
    assert not passes_traction(row(liq=4999), NOW)
    assert not passes_traction(row(vol=4999), NOW)
    assert not passes_traction(row(age_h=25), NOW)
    assert not passes_traction(row(quote="USDCMINT"), NOW)
    assert not passes_traction(row(liq=""), NOW)
    assert not passes_traction({**row(), "created_at": ""}, NOW)


def test_dead_after_two_low_runs_and_reset_on_recovery():
    e = {"low_runs": 0}
    assert update_death(e, {"vol_h1": 50}) is False
    assert update_death(e, {"vol_h1": 500}) is False
    assert e["low_runs"] == 0
    assert update_death(e, {"vol_h1": 50}) is False
    assert update_death(e, None) is True   # missing from a reply that worked counts as low (failed calls: see below)


def test_expired_after_48h():
    e = {"first_seen": (NOW - timedelta(hours=47)).isoformat()}
    assert not expired(e, NOW)
    e = {"first_seen": (NOW - timedelta(hours=48, minutes=1)).isoformat()}
    assert expired(e, NOW)


def test_run_coins_end_to_end(tmp_path, monkeypatch):
    from collector import coins, storage
    from tests.test_gecko import sample_pool
    monkeypatch.setattr(storage, "STATE_DIR", tmp_path / "state")
    monkeypatch.setattr(coins, "DATA_DIR", tmp_path / "data")
    created = (NOW - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    good = sample_pool(pool_created_at=created)
    good["relationships"]["quote_token"]["data"]["id"] = "solana_" + WSOL

    class FakeGecko:
        def new_pools(self, pages): return [good]
        def trending_pools(self, d, pages): return []
        def pools_multi(self, addrs): return [good] if "POOL1" in addrs else []

    s = coins.run_coins(FakeGecko(), None, NOW)
    assert s == {"candidates": 1, "new": 1, "snapshots": 1, "ended": 0, "tracked": 1}
    assert (tmp_path / "data" / "snapshots" / "2026-12-07" / "1200.csv.gz").exists()
    # second run: already tracked, not re-added
    s = coins.run_coins(FakeGecko(), None, NOW + timedelta(minutes=15))
    assert s["new"] == 0 and s["tracked"] == 1


def test_failed_api_call_does_not_mark_live_coins_dead(tmp_path, monkeypatch):
    """2026-12-17 00:30-00:45 UTC: GeckoTerminal calls failed (5 and 4 errors), whole chunks of 30 pools came back
    empty, and 38 pools were ended as "dead", some of which had just traded $1.2M an hour. A pool missing because
    its call failed is no data, not a sign of death; a pool missing from a reply that worked still counts as low."""
    from collector import coins, storage
    from tests.test_gecko import sample_pool
    monkeypatch.setattr(storage, "STATE_DIR", tmp_path / "state")
    monkeypatch.setattr(coins, "DATA_DIR", tmp_path / "data")
    created = (NOW - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    good = sample_pool(pool_created_at=created)
    good["relationships"]["quote_token"]["data"]["id"] = "solana_" + WSOL

    class FakeGecko:
        down = False
        multi_failed = set()
        def new_pools(self, pages): return [] if self.down else [good]
        def trending_pools(self, d, pages): return []
        def pools_multi(self, addrs):
            if self.down:
                self.multi_failed = set(addrs)
                return []
            self.multi_failed = set()
            return [good] if "POOL1" in addrs else []

    g = FakeGecko()
    assert coins.run_coins(g, None, NOW)["tracked"] == 1
    g.down = True
    for k in (1, 2, 3):
        s = coins.run_coins(g, None, NOW + timedelta(minutes=15 * k))
        assert s["ended"] == 0 and s["tracked"] == 1
