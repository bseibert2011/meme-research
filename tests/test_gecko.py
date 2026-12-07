from collector.gecko import pool_row
from collector.storage import write_rows, read_rows


def sample_pool(**overrides):
    attrs = {
        "address": "POOL1",
        "name": "DOGGO / SOL",
        "base_token_price_usd": "0.00012",
        "fdv_usd": "120000",
        "market_cap_usd": None,
        "reserve_in_usd": "15000.5",
        "pool_created_at": "2026-12-06T20:00:00Z",
        "price_change_percentage": {"m5": "3.1", "m15": "8", "m30": "12", "h1": "40", "h6": "120", "h24": "120"},
        "transactions": {
            "m5": {"buys": 30, "sells": 10, "buyers": 25, "sellers": 9},
            "m15": {"buys": 80, "sells": 30, "buyers": 60, "sellers": 25},
            "m30": {"buys": 150, "sells": 60, "buyers": 100, "sellers": 50},
            "h1": {"buys": 300, "sells": 120, "buyers": 180, "sellers": 90},
            "h6": {"buys": 500, "sells": 200, "buyers": 250, "sellers": 120},
            "h24": {"buys": 500, "sells": 200, "buyers": 250, "sellers": 120},
        },
        "volume_usd": {"m5": "2000", "m15": "6000", "m30": "11000", "h1": "25000", "h6": "60000", "h24": "60000"},
    }
    attrs.update(overrides)
    return {
        "id": "solana_POOL1",
        "type": "pool",
        "attributes": attrs,
        "relationships": {
            "base_token": {"data": {"id": "solana_MINT1", "type": "token"}},
            "quote_token": {"data": {"id": "solana_So11111111111111111111111111111111111111112", "type": "token"}},
            "dex": {"data": {"id": "pumpswap", "type": "dex"}},
        },
    }


def test_pool_row_flattens_windows():
    row = pool_row(sample_pool())
    assert row["pool"] == "POOL1"
    assert row["mint"] == "MINT1"
    assert row["dex"] == "pumpswap"
    assert row["price_usd"] == 0.00012
    assert row["liquidity_usd"] == 15000.5
    assert row["vol_h1"] == 25000.0
    assert row["vol_m5"] == 2000.0
    assert row["buys_h1"] == 300
    assert row["sellers_m5"] == 9
    assert row["chg_h1"] == 40.0
    assert row["created_at"] == "2026-12-06T20:00:00Z"


def test_pool_row_handles_nulls():
    row = pool_row(sample_pool(volume_usd=None, transactions={"h1": None}, market_cap_usd=None))
    assert row["vol_h1"] == ""
    assert row["buys_h1"] == ""
    assert row["mcap_usd"] == ""


def test_write_rows_roundtrip(tmp_path):
    p = tmp_path / "a" / "b.csv.gz"
    write_rows(p, [{"x": 1, "y": "a"}, {"x": 2, "y": ""}])
    rows = read_rows(p)
    assert rows == [{"x": "1", "y": "a"}, {"x": "2", "y": ""}]
