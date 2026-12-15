from collector.seed import find_pump

H = 3600


def bars(prices, start=1_000_000):
    # GeckoTerminal returns newest first: [ts, o, h, l, c, v]
    out = [[start + i * H, p, p, p, p, 1.0] for i, p in enumerate(prices)]
    return list(reversed(out))


def test_finds_3x_within_24h():
    r = find_pump(bars([1, 1, 1.2, 2, 3.5, 2]))
    assert r is not None
    start, peak, mult = r
    assert mult == 3.5 and start == 1_000_000 and peak == 1_000_000 + 4 * H


def test_ignores_slow_climb_over_more_than_24h():
    prices = [1] + [1.04 ** i for i in range(1, 40)]   # 3x only after ~28h
    assert find_pump(bars(prices)) is None


def test_ignores_drop_then_bounce_before_low():
    # high comes BEFORE the low -> not a pump
    assert find_pump(bars([5, 1, 1.1])) is None


# ---- winners must be real markets (2026-12-14 review): all 75 "winners" of the Dec 7, 13 and 14 seeds were rugged or
# wash-traded pools: liquidity of fractions of a dollar, about 2,000 buyers but only 15-50 sellers in 24 hours, and
# "pumps" of 10,000x to 6,700,000x. Their early buyers can only be machines.
from datetime import datetime, timezone

from collector import seed as S
from tests.test_gecko import sample_pool


def _pool(addr, mint, liq, buyers, sellers, vol):
    p = sample_pool(address=addr, reserve_in_usd=str(liq), pool_created_at="2026-12-13T00:00:00Z",
                    volume_usd={"m5": "1", "m15": "1", "m30": "1", "h1": "1", "h6": "1", "h24": str(vol)},
                    transactions={w: {"buys": buyers, "sells": sellers, "buyers": buyers, "sellers": sellers}
                                  for w in ("m5", "m15", "m30", "h1", "h6", "h24")})
    p["relationships"]["base_token"]["data"]["id"] = f"solana_{mint}"
    return p


class FakeGecko:
    def __init__(self, pools, ohlcv):
        self.pools, self._ohlcv = pools, ohlcv

    def trending_pools(self, duration, pages):
        return list(self.pools) if duration == "24h" else []

    def get(self, path, params=None):
        return {"data": []}

    def ohlcv(self, pool, *a, **k):
        return self._ohlcv.get(pool, [])


def test_winners_skip_rugged_and_wash_traded_pools():
    pump = bars([1, 1, 2, 3.5, 3])
    pools = [_pool("RUG", "M1", 0.0058, 2000, 20, 30_000_000),       # liquidity pulled
             _pool("WASH", "M2", 25_000, 2000, 25, 20_000_000),      # 2,000 buyers, 25 sellers: wash trading
             _pool("REAL", "M3", 40_000, 900, 500, 2_000_000)]
    g = FakeGecko(pools, {"RUG": pump, "WASH": pump, "REAL": pump})
    now = datetime(2026, 12, 14, 6, 0, tzinfo=timezone.utc)
    assert [w["pool"] for w in S.find_winners(g, now)] == ["REAL"]


def test_winners_skip_impossible_pumps():
    pools = [_pool("BROKEN", "M4", 40_000, 900, 500, 2_000_000)]
    g = FakeGecko(pools, {"BROKEN": bars([0.000001, 1, 1.2, 1.1])})   # a dust trade makes a 1,200,000x "pump"
    assert S.find_winners(g, datetime(2026, 12, 14, 6, 0, tzinfo=timezone.utc)) == []
