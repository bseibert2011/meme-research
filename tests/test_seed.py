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
