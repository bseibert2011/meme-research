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
    assert update_death(e, None) is True   # missing from API counts as low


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
