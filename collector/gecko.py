"""GeckoTerminal public API client (no key). Free tier is ~30 calls/min; we stay under 25."""
import time

import requests

BASE = "https://api.geckoterminal.com/api/v2"
WINDOWS = ["m5", "m15", "m30", "h1", "h6", "h24"]
MIN_GAP = 2.5  # seconds between calls -> 24/min


def _num(v):
    if v is None or v == "":
        return ""
    try:
        return float(v)
    except (TypeError, ValueError):
        return ""


def _int(v):
    if v is None or v == "":
        return ""
    try:
        return int(v)
    except (TypeError, ValueError):
        return ""


def _rel_id(pool, name):
    try:
        rid = pool["relationships"][name]["data"]["id"]
    except (KeyError, TypeError):
        return ""
    # ids look like "solana_<address>" for tokens; dex ids are plain
    if name != "dex" and "_" in rid:
        return rid.split("_", 1)[1]
    return rid


def pool_row(pool):
    """Flatten one GeckoTerminal pool object into a flat dict."""
    a = pool.get("attributes") or {}
    row = {
        "pool": a.get("address", ""),
        "mint": _rel_id(pool, "base_token"),
        "quote": _rel_id(pool, "quote_token"),
        "dex": _rel_id(pool, "dex"),
        "name": a.get("name", ""),
        "created_at": a.get("pool_created_at", "") or "",
        "price_usd": _num(a.get("base_token_price_usd")),
        "fdv_usd": _num(a.get("fdv_usd")),
        "mcap_usd": _num(a.get("market_cap_usd")),
        "liquidity_usd": _num(a.get("reserve_in_usd")),
    }
    vol = a.get("volume_usd") or {}
    chg = a.get("price_change_percentage") or {}
    txs = a.get("transactions") or {}
    for w in WINDOWS:
        row[f"vol_{w}"] = _num(vol.get(w))
        row[f"chg_{w}"] = _num(chg.get(w))
        t = txs.get(w) or {}
        for k in ("buys", "sells", "buyers", "sellers"):
            row[f"{k}_{w}"] = _int(t.get(k))
    return row


class Gecko:
    def __init__(self, session=None, min_gap=MIN_GAP):
        self.s = session or requests.Session()
        self.s.headers.update({"Accept": "application/json;version=20230302"})
        self.min_gap = min_gap
        self._last = 0.0
        self.calls = 0
        self.errors = 0
        self.multi_failed = set()

    def get(self, path, params=None, tries=3):
        """GET with pacing + retry. Returns parsed JSON or None."""
        for attempt in range(tries):
            wait = self.min_gap - (time.time() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()
            self.calls += 1
            try:
                r = self.s.get(BASE + path, params=params, timeout=20)
            except requests.RequestException:
                time.sleep(3 * (attempt + 1))
                continue
            if r.status_code == 200:
                try:
                    return r.json()
                except ValueError:
                    return None
            if r.status_code == 404:
                return None
            if r.status_code == 429:
                time.sleep(20 * (attempt + 1))
            else:
                time.sleep(3 * (attempt + 1))
        self.errors += 1
        return None

    def new_pools(self, pages=10):
        out = []
        for p in range(1, pages + 1):
            j = self.get("/networks/solana/new_pools", {"page": p})
            if not j or not j.get("data"):
                break
            out.extend(j["data"])
        return out

    def trending_pools(self, duration="1h", pages=3):
        out = []
        for p in range(1, pages + 1):
            j = self.get("/networks/solana/trending_pools", {"page": p, "duration": duration})
            if not j or not j.get("data"):
                break
            out.extend(j["data"])
        return out

    def pools_multi(self, addresses):
        """Pool objects for the addresses, 30 a call. Addresses whose call failed go in `multi_failed`: no data, which
        is not the same as a pool the reply left out (2026-12-17 review)."""
        out = []
        self.multi_failed = set()
        for i in range(0, len(addresses), 30):
            chunk = addresses[i:i + 30]
            j = self.get("/networks/solana/pools/multi/" + ",".join(chunk))
            if j is None:
                self.multi_failed.update(chunk)
            elif j.get("data"):
                out.extend(j["data"])
        return out

    def token_prices_usd(self, mints):
        """{mint: USD price} for tokens GeckoTerminal still prices (30 per call); dead coins are simply missing."""
        out = {}
        for i in range(0, len(mints), 30):
            chunk = mints[i:i + 30]
            j = self.get("/simple/networks/solana/token_price/" + ",".join(chunk))
            prices = (((j or {}).get("data") or {}).get("attributes") or {}).get("token_prices") or {}
            for k, v in prices.items():
                try:
                    if v is not None and float(v) > 0:
                        out[k] = float(v)
                except (TypeError, ValueError):
                    pass
        return out

    def ohlcv(self, pool, timeframe="minute", aggregate=15, limit=1000, before=None):
        params = {"aggregate": aggregate, "limit": limit}
        if before:
            params["before_timestamp"] = int(before)
        j = self.get(f"/networks/solana/pools/{pool}/ohlcv/{timeframe}", params)
        try:
            return j["data"]["attributes"]["ohlcv_list"]  # [ts, o, h, l, c, v]
        except (TypeError, KeyError):
            return []
