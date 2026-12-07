"""One-off look-back: find wallets that bought recent 3x+ coins before the run-up, then keep the
ones whose own trading history is consistently profitable. Run via the `seed` workflow."""
import os
import random
from collections import defaultdict
from datetime import datetime, timezone

from collector.coins import WSOL, _parse
from collector.gecko import Gecko, pool_row
from collector.helius import Helius, is_wallet
from collector.storage import DATA_DIR, save_state, write_rows
from collector.swaps import fee_payer, parse_swap
from collector.wallets import TX_OPTS, fetch_swaps, qualifies, score_wallet

PUMP_MULT = 3.0
PUMP_WINDOW = 24 * 3600
MAX_WINNERS = 25
BUY_WINDOW_BEFORE = 3 * 3600      # buys from 3h before the run-up started...
BUY_WINDOW_AFTER = 1 * 3600       # ...to 1h after
SNIPER_SECONDS = 120              # buys this soon after pool creation = sniper bots
SAMPLE_TX_PER_POOL = 300
MAX_SIG_PAGES = 150
MIN_BUY_SOL = 0.1
MAX_CANDIDATES = 150
HISTORY_TX = 250
HISTORY_DAYS = 30
KEEP = 50


def find_pump(ohlcv, mult=PUMP_MULT, window=PUMP_WINDOW):
    """ohlcv: [[ts, o, h, l, c, v], ...] newest first. Returns (low_ts, peak_ts, multiple) or None."""
    b = sorted(ohlcv, key=lambda x: x[0])
    best = None
    for i, (ts_i, _, _, low, _, _) in enumerate(b):
        if not low or low <= 0:
            continue
        for ts_j, _, high, _, _, _ in b[i + 1:]:
            if ts_j - ts_i > window:
                break
            m = high / low
            if m >= mult and (best is None or m > best[2]):
                best = (ts_i, ts_j, round(m, 4))
    return best


def find_winners(gecko, now):
    pools = {}
    feeds = gecko.trending_pools("24h", pages=5) + gecko.trending_pools("6h", pages=3)
    for p in range(1, 6):
        j = gecko.get("/networks/solana/pools", {"page": p, "sort": "h24_volume_usd_desc"})
        feeds += (j or {}).get("data") or []
    for p in feeds:
        r = pool_row(p)
        created = _parse(r["created_at"])
        if r["quote"] != WSOL or created is None:
            continue
        age_h = (now - created).total_seconds() / 3600
        if 6 <= age_h <= 8 * 24 and r["mint"] not in pools:
            pools[r["mint"]] = r
    winners = []
    for r in sorted(pools.values(), key=lambda x: -(x["vol_h24"] or 0))[:60]:
        pump = find_pump(gecko.ohlcv(r["pool"], "hour", 1, 200))
        if pump:
            winners.append({**r, "pump_start": pump[0], "pump_peak": pump[1], "pump_mult": pump[2]})
    return sorted(winners, key=lambda x: -(x["vol_h24"] or 0))[:MAX_WINNERS]


def window_signatures(helius, address, start, end):
    """Page back through an address's history and return signatures with start <= blockTime <= end."""
    found, before = [], None
    for _ in range(MAX_SIG_PAGES):
        params = {"limit": 1000}
        if before:
            params["before"] = before
        page = helius.call("getSignaturesForAddress", [address, params])
        if not page:
            break
        for s in page:
            bt = s.get("blockTime") or 0
            if start <= bt <= end and s.get("err") is None:
                found.append(s)
        if (page[-1].get("blockTime") or 0) < start or len(page) < 1000:
            return found
        before = page[-1]["signature"]
    return found


def early_buyers(gecko, helius, w):
    start, end = w["pump_start"] - BUY_WINDOW_BEFORE, w["pump_start"] + BUY_WINDOW_AFTER
    j = gecko.get(f"/networks/solana/tokens/{w['mint']}/pools", {"page": 1})
    pools = [pool_row(p) for p in (j or {}).get("data") or []][:3] or [w]
    buyers = defaultdict(float)
    for p in pools:
        created = _parse(p["created_at"])
        sniper_cutoff = created.timestamp() + SNIPER_SECONDS if created else 0
        sigs = window_signatures(helius, p["pool"], start, end)
        if len(sigs) > SAMPLE_TX_PER_POOL:
            sigs = random.Random(0).sample(sigs, SAMPLE_TX_PER_POOL)
        for s in sigs:
            if (s.get("blockTime") or 0) <= sniper_cutoff:
                continue
            tx = helius.call("getTransaction", [s["signature"], TX_OPTS])
            payer = fee_payer(tx)
            if not payer or not is_wallet(payer):
                continue
            sw = parse_swap(tx, payer)
            if sw and sw["side"] == "buy" and sw["mint"] == w["mint"] and sw["sol"] >= MIN_BUY_SOL:
                buyers[payer] += sw["sol"]
        if helius.blocked:
            break
    return buyers


def wallet_history(helius, wallet, now):
    sigs = helius.call("getSignaturesForAddress", [wallet, {"limit": 1000}])
    if not sigs:
        return None
    newest, oldest = sigs[0].get("blockTime") or 0, sigs[-1].get("blockTime") or 0
    if len(sigs) == 1000 and newest - oldest < 2 * 86400:
        return {"bot": True}
    cutoff = now.timestamp() - HISTORY_DAYS * 86400
    recent = [s for s in sigs if (s.get("blockTime") or 0) >= cutoff and s.get("err") is None][:HISTORY_TX]
    return {"bot": False, "swaps": fetch_swaps(helius, wallet, recent)}


def seed_main():
    now = datetime.now(timezone.utc)
    key = os.environ.get("HELIUS_API_KEY")
    if not key:
        raise SystemExit("HELIUS_API_KEY secret is missing")
    gecko, helius = Gecko(), Helius(key)
    winners = find_winners(gecko, now)
    print(f"winners found: {len(winners)}")

    appearances, spend = defaultdict(int), defaultdict(float)
    for w in winners:
        b = early_buyers(gecko, helius, w)
        print(f"  {w['name']}: x{w['pump_mult']} early buyers={len(b)}")
        for wallet, sol in b.items():
            appearances[wallet] += 1
            spend[wallet] += sol
        helius.save_credits()
    too_common = max(3, int(0.6 * len(winners)))
    cands = [a for a in appearances if appearances[a] < too_common or len(winners) < 5]
    cands.sort(key=lambda a: (-appearances[a], -spend[a]))
    cands = cands[:MAX_CANDIDATES]
    print(f"candidate wallets: {len(cands)}  credits used: {helius.used}")

    scored = []
    for a in cands:
        h = wallet_history(helius, a, now)
        if helius.blocked:
            break
        if not h:
            continue
        row = {"address": a, "winners_hit": appearances[a], "early_sol": round(spend[a], 4), "bot": h["bot"]}
        if not h["bot"]:
            row.update(score_wallet(h["swaps"]))
            row["qualifies"] = qualifies(row)
        scored.append(row)
    keep = sorted([r for r in scored if r.get("qualifies")], key=lambda r: -r["pnl_sol"])[:KEEP]
    stamp = now.strftime("%Y-%m-%d")
    write_rows(DATA_DIR / "seed" / f"{stamp}_winners.csv.gz", winners)
    write_rows(DATA_DIR / "seed" / f"{stamp}_wallet_scores.csv.gz", scored)
    save_state("wallets", {"seeded_at": now.isoformat(), "wallets": keep, "source": "lookback"})
    helius.save_credits()
    print(f"kept {len(keep)} wallets; scored {len(scored)}; credits used this month: {helius.used}")


if __name__ == "__main__":
    seed_main()
