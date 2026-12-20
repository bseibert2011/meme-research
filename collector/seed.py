"""One-off look-back: find wallets that bought recent 3x+ coins before the run-up, then keep the
ones whose own trading history is consistently profitable. Run via the `seed` workflow."""
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
from datetime import datetime, timezone

from collector.coins import MIN_LIQ, WSOL, _parse
from collector.gecko import Gecko, pool_row
from collector.helius import Helius, is_wallet
from collector.storage import DATA_DIR, save_state, write_rows
from collector.swaps import fee_payer, parse_swap
from collector.wallets import TX_OPTS, behavior, holdings, qualifies, score_wallet, unsold_mints

PUMP_MULT = 3.0
PUMP_WINDOW = 24 * 3600
MAX_WINNERS = 25
BUY_WINDOW_BEFORE = 3 * 3600      # buys from 3h before the run-up started...
BUY_WINDOW_AFTER = 1 * 3600       # ...to 1h after
SNIPER_SECONDS = 120              # buys this soon after pool creation = sniper bots
SAMPLE_TX_PER_POOL = 300
MAX_SIG_PAGES = 150
MIN_BUY_SOL = 0.1
MAX_CANDIDATES = 120              # wallets read in depth (30 days), after the quick screen below
SCREEN_MAX = 3000                 # early buyers given the quick screen (1 credit each), most winners hit first
SCREEN_TX_PER_DAY = 5000          # 1,000 transactions in under ~5 hours = a machine (no person trades like that)
HISTORY_DAYS = 30                 # every signature of the last 30 days is listed (1 credit per 1,000)...
HISTORY_PAGES = 60                # (up to 60,000 of them)...
HISTORY_TX = 800                  # ...and up to 800 transactions are opened: all of them when there are fewer,
BLOCKS = 8                        # otherwise 8 unbroken stretches of 100 spread evenly over the 30 days, so buys and
                                  # their sells stay together and the whole month is seen (2026-12-13). 800, not more:
                                  # 150 wallets x ~830 calls at the free plan's pace is ~4.6 hours, inside the job limit
WORKERS = 4                       # wallets read at once; they share one 7.5-calls-a-second pace
SEED_MINUTES = 290                # stop starting new wallets after this, price the bags and save (job limit is 340)
KEEP = 50
# A winner must be a real market (2026-12-14 review). All 75 "winners" of the Dec 7, 13 and 14 seeds were rugged or
# wash-traded pools that top the volume list: liquidity of fractions of a dollar (pulled), about 2,000 buyers but only
# 15-50 sellers in 24 hours, "pumps" of 10,000x to 6,700,000x. Their early buyers can only be machines, which is why
# every seed so far found no people.
MIN_WINNER_LIQ = MIN_LIQ          # the same $5,000 the collector asks of a new coin
MIN_SELLER_RATIO = 0.1            # sellers / buyers over 24 h; the fake pools had 0.005-0.025, two-sided markets far more
MAX_PUMP_MULT = 1000.0            # bigger "pumps" come from a dust trade or a pulled pool, not a run-up


def real_market(r):
    """True if a pool looks like a market people trade: enough liquidity now, and sellers as well as buyers."""
    liq = r.get("liquidity_usd")
    if liq in ("", None) or liq < MIN_WINNER_LIQ:
        return False
    buyers, sellers = r.get("buyers_h24"), r.get("sellers_h24")
    if isinstance(buyers, int) and isinstance(sellers, int) and buyers > 0:
        return sellers / buyers >= MIN_SELLER_RATIO
    return True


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
    pools, fake = {}, set()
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
        if not 6 <= age_h <= 8 * 24 or r["mint"] in pools:
            continue
        if not real_market(r):
            fake.add(r["pool"])
            continue
        pools[r["mint"]] = r
    winners, broken = [], 0
    for r in sorted(pools.values(), key=lambda x: -(x["vol_h24"] or 0))[:60]:
        pump = find_pump(gecko.ohlcv(r["pool"], "hour", 1, 200))
        if pump and pump[2] > MAX_PUMP_MULT:
            broken += 1
        elif pump:
            winners.append({**r, "pump_start": pump[0], "pump_peak": pump[1], "pump_mult": pump[2]})
    print(f"pools 6h-8d old: {len(pools)} real markets, {len(fake)} skipped (liquidity under ${MIN_WINNER_LIQ:,.0f} or "
          f"under {MIN_SELLER_RATIO:.0%} sellers per buyer); {len(winners)} ran up {PUMP_MULT:g}x in a day, "
          f"{broken} skipped as impossible (over {MAX_PUMP_MULT:,.0f}x)", flush=True)
    return sorted(winners, key=lambda x: -(x["vol_h24"] or 0))[:MAX_WINNERS]


def window_signatures(helius, address, start, end, stats=None):
    """Page back through an address's history and return signatures with start <= blockTime <= end. stats (a dict),
    if given, counts "capped" when MAX_SIG_PAGES ran out before the window's start was reached."""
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
    if stats is not None:
        stats["capped"] = stats.get("capped", 0) + 1
    return found


def early_buyers(gecko, helius, w, stats=None):
    """stats (a dict), if given, counts why the window's transactions did or didn't give an early buyer (nightly review
    2026-12-19: 13 of 23 real winners on Dec 19 and 10 of 16 on Dec 15 gave none, and the log couldn't say why)."""
    st = stats if stats is not None else {}
    bump = lambda k, n=1: st.__setitem__(k, st.get(k, 0) + n)
    start, end = w["pump_start"] - BUY_WINDOW_BEFORE, w["pump_start"] + BUY_WINDOW_AFTER
    j = gecko.get(f"/networks/solana/tokens/{w['mint']}/pools", {"page": 1})
    pools = [pool_row(p) for p in (j or {}).get("data") or []][:3] or [w]
    buyers = defaultdict(float)
    for p in pools:
        created = _parse(p["created_at"])
        sniper_cutoff = created.timestamp() + SNIPER_SECONDS if created else 0
        sigs = window_signatures(helius, p["pool"], start, end, st)
        bump("pools")
        bump("window_sigs", len(sigs))
        if len(sigs) > SAMPLE_TX_PER_POOL:
            sigs = random.Random(0).sample(sigs, SAMPLE_TX_PER_POOL)
        for s in sigs:
            if (s.get("blockTime") or 0) <= sniper_cutoff:
                bump("sniper")
                continue
            tx = helius.call("getTransaction", [s["signature"], TX_OPTS])
            bump("opened")
            if not tx:
                bump("no_tx")
                continue
            payer = fee_payer(tx)
            if not payer or not is_wallet(payer):
                bump("not_wallet")
                continue
            sw = parse_swap(tx, payer)
            if not (sw and sw["side"] == "buy" and sw["mint"] == w["mint"]):
                bump("not_buy")
            elif sw["sol"] < MIN_BUY_SOL:
                bump("small")
            else:
                bump("kept")
                buyers[payer] += sw["sol"]
        if helius.blocked:
            break
    return buyers


def machine_rate(page):
    """Transactions a day if a wallet's last 1,000 (newest first) came faster than SCREEN_TX_PER_DAY, else 0."""
    span_h = ((page[0].get("blockTime") or 0) - (page[-1].get("blockTime") or 0)) / 3600
    if len(page) >= 1000 and span_h * SCREEN_TX_PER_DAY < len(page) * 24:
        return round(len(page) / max(span_h, 1 / 60) * 24)
    return 0


def spread_blocks(n, total=HISTORY_TX, blocks=BLOCKS):
    """Indexes of the signatures to open (newest first list of n): all if n <= total, else `blocks` unbroken stretches
    of total/blocks spread evenly from newest to oldest."""
    if n <= total:
        return [list(range(n))]
    size = total // blocks
    step = (n - size) / (blocks - 1)
    return [list(range(int(round(k * step)), int(round(k * step)) + size)) for k in range(blocks)]


def wallet_history(helius, wallet, now):
    """The wallet's swaps over the last HISTORY_DAYS (see HISTORY_TX / BLOCKS), the stretches of time we read, and the
    behavior checks that decide whether it trades like a machine. It used to be called a bot just for having 1,000
    transactions in 2 days, and then only its last 80 swaps were read."""
    cutoff = now.timestamp() - HISTORY_DAYS * 86400
    sigs, before = [], None
    for _ in range(HISTORY_PAGES):
        params = {"limit": 1000}
        if before:
            params["before"] = before
        page = helius.call("getSignaturesForAddress", [wallet, params])
        if not page:
            break
        sigs += [s for s in page if (s.get("blockTime") or 0) >= cutoff and s.get("err") is None]
        if len(page) < 1000 or (page[-1].get("blockTime") or 0) < cutoff:
            break
        before = page[-1]["signature"]
    if not sigs:
        return None
    swaps, windows, opened = [], [], 0
    iso = lambda bt: datetime.fromtimestamp(bt, timezone.utc).isoformat()
    for block in spread_blocks(len(sigs)):
        got = []
        for i in block:
            if helius.blocked:
                break
            tx = helius.call("getTransaction", [sigs[i]["signature"], TX_OPTS])
            opened += 1
            sw = parse_swap(tx, wallet)
            if sw:
                got.append(sw)
        if block:
            windows.append((iso(sigs[block[-1]].get("blockTime") or 0), iso(sigs[block[0]].get("blockTime") or 0)))
        swaps += got
    swaps.sort(key=lambda x: x["ts"])
    span_days = max((sigs[0].get("blockTime", 0) - sigs[-1].get("blockTime", 0)) / 86400, 1 / 24)
    est = (len(swaps) / opened) * len(sigs) / span_days if opened else None     # swaps a day over the whole month
    b = behavior(swaps, windows, est)
    return {"bot": b["bot"], "swaps": swaps, "behavior": b, "opened": opened, "signatures": len(sigs),
            "windows": len(windows)}


def seed_main():
    now = datetime.now(timezone.utc)
    deadline = time.time() + SEED_MINUTES * 60
    key = os.environ.get("HELIUS_API_KEY")
    if not key:
        raise SystemExit("HELIUS_API_KEY secret is missing")
    gecko, helius = Gecko(), Helius(key)
    winners = find_winners(gecko, now)
    print(f"winners found: {len(winners)}")

    appearances, spend = defaultdict(int), defaultdict(float)
    for w in winners:
        st = {}
        b = early_buyers(gecko, helius, w, st)
        g = lambda k: st.get(k, 0)
        print(f"  {w['name']}: x{w['pump_mult']} early buyers={len(b)} (pools {g('pools')}, window txs "
              f"{g('window_sigs')}, page limit hit {g('capped')}, sniper-time {g('sniper')}, opened {g('opened')}: "
              f"no tx {g('no_tx')}, not a wallet {g('not_wallet')}, not a buy of this coin {g('not_buy')}, "
              f"under {MIN_BUY_SOL:g} SOL {g('small')}, buys kept {g('kept')})", flush=True)
        for wallet, sol in b.items():
            appearances[wallet] += 1
            spend[wallet] += sol
        helius.save_credits()
    too_common = max(3, int(0.6 * len(winners)))
    cands = [a for a in appearances if appearances[a] < too_common or len(winners) < 5]
    cands.sort(key=lambda a: (-appearances[a], -spend[a]))
    # Quick screen (2026-12-14): the Dec 14 seed read 92 early buyers in depth and every one was a machine (about
    # 20,000 swaps a day, 97-100% of buys sold within 60 s, hundreds of sandwiches). The bots that buy every coin top
    # the "winners hit" list. One call per wallet (its last 1,000 transactions) spots them before the costly read.
    screened = {}

    def screen(a):
        if helius.blocked:
            return a, None
        page = helius.call("getSignaturesForAddress", [a, {"limit": 1000}])
        return a, (machine_rate(page) if page else None)

    with ThreadPoolExecutor(WORKERS) as pool:
        for a, rate in pool.map(screen, cands[:SCREEN_MAX]):
            screened[a] = rate
    machines = {a: r for a, r in screened.items() if r}
    cands = [a for a in cands[:SCREEN_MAX] if screened.get(a) == 0][:MAX_CANDIDATES]
    print(f"quick screen: {len(screened)} early buyers, {len(machines)} trade {SCREEN_TX_PER_DAY:,}+ times a day "
          f"(machines); {len(cands)} read in depth  credits used: {helius.used}", flush=True)

    def one(a):
        if helius.blocked or time.time() > deadline:
            return None
        h = wallet_history(helius, a, now)
        if not h:
            return None
        bh = h["behavior"]
        row = {"address": a, "winners_hit": appearances[a], "early_sol": round(spend[a], 4), "bot": h["bot"],
               "bot_reasons": "; ".join(bh["reasons"]), "also": "; ".join(bh["also"]), "swaps_found": bh["swaps"],
               "tx_opened": h["opened"], "stretches": h["windows"],
               "signatures_30d": h["signatures"], "swaps_per_day": bh.get("swaps_per_day", ""),
               "buys_judged": bh.get("buys_judged", 0), "flip_share": bh.get("flip_share", ""),
               "sandwiches": bh.get("sandwiches", 0), "size_cv": bh.get("size_cv", ""), "active_hours": bh.get("active_hours", ""),
               "quietest_4h_share": bh.get("quietest_4h_share", "")}
        held = holdings(helius, a) if unsold_mints(h["swaps"]) else {}    # 2 calls; skipped when nothing is unsold
        return row, h, held

    done, skipped = [], 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for i, f in enumerate(as_completed([pool.submit(one, a) for a in cands]), 1):
            r = f.result()
            if r:
                done.append(r)
            else:
                skipped += 1
            if i % 10 == 0:
                print(f"  {i}/{len(cands)} wallets read, credits {helius.used}", flush=True)
                helius.save_credits()
    if skipped:
        print(f"{skipped} wallets not read (time or credit limit, or no history)", flush=True)

    # today's price for every coin a wallet bought, never sold and still holds (most are dead: no price = worth 0)
    need = sorted({m for _, h, held in done if held for m in unsold_mints(h["swaps"]) if held.get(m, 0) > 0})
    usd = gecko.token_prices_usd(need + [WSOL]) if need else {}
    sol_usd = usd.get(WSOL)
    price_sol = {m: v / sol_usd for m, v in usd.items() if m != WSOL} if sol_usd else {}
    if need and not sol_usd:
        print("couldn't get the SOL price: held coins counted as worth 0", flush=True)
    print(f"held coins priced: {len(price_sol)} of {len(need)} still have a price", flush=True)

    scored = [{"address": a, "winners_hit": appearances[a], "early_sol": round(spend[a], 4), "bot": True,
               "bot_reasons": f"quick screen: about {r:,} transactions a day", "qualifies": False}
              for a, r in machines.items()]
    for row, h, held in done:
        row.update(score_wallet(h["swaps"], held, price_sol))    # scored either way, so the bot calls can be checked
        row["qualifies"] = (not h["bot"]) and qualifies(row)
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
