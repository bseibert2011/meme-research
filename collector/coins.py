"""New-coin tracker: discover young Solana pools with traction, snapshot them until they die or turn 48h."""
from datetime import datetime, timedelta, timezone

from collector import helius as H
from collector.gecko import pool_row
from collector.storage import DATA_DIR, load_state, save_state, write_rows

WSOL = "So11111111111111111111111111111111111111112"
MIN_LIQ = 5000
MIN_VOL_H1 = 5000
MAX_AGE = timedelta(hours=24)
TRACK_FOR = timedelta(hours=48)
DEAD_VOL_H1 = 100
DEAD_RUNS = 2
MAX_TRACKED = 3000       # ~100 GeckoTerminal calls (~4 min) per run at most
MAX_ENRICH = 150         # Helius holder checks per run


def _parse(ts):
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def passes_traction(row, now):
    """Uses only what is known right now: liquidity, last-hour volume, pool age, SOL pair."""
    if row.get("quote") != WSOL:
        return False
    created = _parse(row.get("created_at"))
    if created is None or now - created >= MAX_AGE:
        return False
    liq, vol = row.get("liquidity_usd"), row.get("vol_h1")
    if liq == "" or vol == "" or liq is None or vol is None:
        return False
    return liq >= MIN_LIQ and vol >= MIN_VOL_H1


def update_death(entry, row):
    """Count consecutive near-zero-volume runs. Returns True when the coin should be marked dead."""
    vol = None if row is None else row.get("vol_h1")
    low = vol in (None, "") or vol < DEAD_VOL_H1
    entry["low_runs"] = entry.get("low_runs", 0) + 1 if low else 0
    return entry["low_runs"] >= DEAD_RUNS


def expired(entry, now):
    first = _parse(entry.get("first_seen"))
    return first is None or now - first > TRACK_FOR


def run_coins(gecko, helius, now):
    tracked = load_state("tracked", {})
    stamp = now.strftime("%Y-%m-%d/%H%M")
    iso = now.isoformat()

    # 1) discovery
    feeds = [("new", gecko.new_pools(pages=10)),
             ("trend5m", gecko.trending_pools("5m", pages=2)),
             ("trend1h", gecko.trending_pools("1h", pages=2))]
    candidates = {}
    for source, pools in feeds:
        for p in pools:
            r = pool_row(p)
            if r["pool"] and r["pool"] not in candidates:
                r["source"] = source
                candidates[r["pool"]] = r

    new_rows = []
    for addr, r in candidates.items():
        if addr in tracked or not passes_traction(r, now):
            continue
        if len(tracked) >= MAX_TRACKED:
            break
        extra = {}
        if helius is not None and not helius.blocked and len(new_rows) < MAX_ENRICH:
            extra.update(H.holder_stats(helius, r["mint"]))
            extra.update(H.mint_info(helius, r["mint"]))
        tracked[addr] = {"mint": r["mint"], "first_seen": iso, "first_price": r["price_usd"],
                         "source": r["source"], "low_runs": 0}
        created = _parse(r["created_at"])
        new_rows.append({"ts": iso, **r, **extra,
                         "age_min": round((now - created).total_seconds() / 60, 1) if created else ""})

    # 2) snapshots of everything tracked (including the ones just added)
    rows = {}
    for p in gecko.pools_multi(list(tracked.keys())):
        r = pool_row(p)
        rows[r["pool"]] = r
    # A pool whose GeckoTerminal call failed has no data this run: it neither counts toward death nor resets the count.
    # Counting it as low ended 38 pools as dead on 2026-12-17 (00:30-00:45 UTC, 9 failed calls), some trading $1M+ an hour.
    failed = getattr(gecko, "multi_failed", set())
    snaps, ended = [], []
    for addr in list(tracked.keys()):
        entry = tracked[addr]
        r = rows.get(addr)
        if r is not None:
            first = _parse(entry["first_seen"])
            snaps.append({"ts": iso, "since_first_min": round((now - first).total_seconds() / 60, 1), **r})
        dead = False if (r is None and addr in failed) else update_death(entry, r)
        if dead or expired(entry, now):
            ended.append({"ts": iso, "pool": addr, "mint": entry["mint"], "first_seen": entry["first_seen"],
                          "reason": "dead" if dead else "48h"})
            del tracked[addr]

    write_rows(DATA_DIR / "new_coins" / f"{stamp}.csv.gz", new_rows)
    write_rows(DATA_DIR / "snapshots" / f"{stamp}.csv.gz", snaps)
    write_rows(DATA_DIR / "ended" / f"{stamp}.csv.gz", ended)
    save_state("tracked", tracked)
    return {"candidates": len(candidates), "new": len(new_rows), "snapshots": len(snaps),
            "ended": len(ended), "tracked": len(tracked)}
