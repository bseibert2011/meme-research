"""Top-wallet tracker: score wallets on their own trades and log every new trade they make."""
import time
from datetime import datetime
from statistics import median

from collector.storage import DATA_DIR, load_state, save_state, write_rows
from collector.swaps import parse_swap

MIN_CLOSED = 8
MIN_DAYS = 4             # finished trades on 4+ different days: not one lucky afternoon (2026-12-13)
MIN_WIN_RATE = 0.45
MAX_BEST_SHARE = 0.7     # no more than 70% of profit from a single coin
CLOSED_FRACTION = 0.9    # sold >= 90% of what was bought = round trip finished
MAX_NEW_TX_PER_RUN = 100
TX_OPTS = {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}
# Dollar stablecoins (nightly review 2026-12-26): parking money in USDC and back is not a meme-coin trade; it used to
# count as one that won or lost with SOL's price. The swaps are still logged; only the score leaves them out.
STABLECOINS = {"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",      # USDC
               "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCzX6NwJCWy"}      # USDT


def _t(ts):
    return datetime.fromisoformat(ts)


TOKEN_PROGRAMS = ("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",      # SPL Token
                  "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb")      # Token-2022 (newer pump.fun coins)


def holdings(helius, wallet):
    """{mint: amount held now} over both token programs, or None if we couldn't read it (then unsold coins stay
    unscored, as before)."""
    out = {}
    for prog in TOKEN_PROGRAMS:
        res = helius.call("getTokenAccountsByOwner", [wallet, {"programId": prog}, {"encoding": "jsonParsed"}])
        if res is None:
            return None
        for acc in res.get("value") or []:
            try:
                info = acc["account"]["data"]["parsed"]["info"]
                t = info["tokenAmount"]
                amt = float(t["uiAmount"]) if t.get("uiAmount") is not None else int(t["amount"]) / 10 ** int(t["decimals"])
            except (KeyError, TypeError, ValueError):
                continue
            if amt > 0:
                out[info["mint"]] = out.get(info["mint"], 0.0) + amt
    return out


def _positions(trades):
    pos = {}
    for tr in sorted(trades, key=lambda x: x["ts"]):
        if tr["mint"] in STABLECOINS:
            continue
        p = pos.setdefault(tr["mint"], {"spent": 0.0, "got": 0.0, "bought": 0.0, "sold": 0.0,
                                        "first_buy": None, "last_sell": None})
        if tr["side"] == "buy":
            p["spent"] += tr["sol"]
            p["bought"] += tr["tokens"]
            p["first_buy"] = p["first_buy"] or tr["ts"]
        elif p["bought"] > p["sold"]:  # ignore sells of coins bought before our window
            # Only the tokens we saw bought count (nightly review 2026-12-26): a wallet that sells more than we saw
            # it buy (other buys in unread or lost transactions, or tokens moved in) used to have all the proceeds
            # counted against only the buys we saw. 2TM8's live FeR8 trip read +8.5 SOL; on the seen tokens it
            # lost 0.4.
            if tr["tokens"] <= 0:
                continue
            part = min(1.0, (p["bought"] - p["sold"]) / tr["tokens"])
            p["got"] += tr["sol"] * part
            p["sold"] += tr["tokens"] * part
            p["last_sell"] = tr["ts"]
    return pos


def unsold_mints(trades):
    """Coins bought in our window and not (90%) sold: these need today's price."""
    return [m for m, p in _positions(trades).items() if p["bought"] > 0 and p["sold"] < CLOSED_FRACTION * p["bought"]]


def score_wallet(trades, held=None, price_sol=None):
    """held: {mint: amount the wallet holds now} (None = unknown); price_sol: {mint: price in SOL now}, a coin with no
    price is dead and worth 0. A coin bought and never sold used to count for nothing, so a wallet that sold its 9
    winners and held 11 rugs to zero looked like a 100% winner (97% of the coins we track die). Now a coin it still
    holds counts at today's value, usually a loss (2026-12-13, the research desk via Brandon). A coin neither sold
    nor still held was moved out, or sold in a stretch of the month we didn't read: it stays out of the score."""
    price_sol = price_sol or {}
    pnls, holds, days = [], [], set()
    sold_n = held_n = unknown_n = 0
    held_value = unknown_cost = 0.0
    for mint, p in _positions(trades).items():
        if p["bought"] <= 0:
            continue
        if p["sold"] >= CLOSED_FRACTION * p["bought"]:
            sold_n += 1
            pnls.append(p["got"] - p["spent"])
            holds.append((_t(p["last_sell"]) - _t(p["first_buy"])).total_seconds() / 60)
            days.add(p["last_sell"][:10])
        elif held is not None and held.get(mint, 0) > 0:
            left = min(held[mint], p["bought"] - p["sold"])
            value = left * price_sol.get(mint, 0.0)
            held_n += 1
            held_value += value
            pnls.append(p["got"] + value - p["spent"])
        else:
            unknown_n += 1
            unknown_cost += max(p["spent"] - p["got"], 0.0)
    wins = sum(1 for x in pnls if x > 0)
    positive = sum(x for x in pnls if x > 0)
    return {
        "closed": sold_n,                       # finished by selling (MIN_CLOSED needs real exits)
        "held_bags": held_n,                    # bought, never sold, still held: counted at today's value
        "held_value_sol": round(held_value, 6),
        "unknown_exits": unknown_n if held is not None else "",
        # Holdings read failed (nightly review 2026-12-30): every coin bought and not sold is out of the score, which is
        # the held-to-zero blind spot of Dec 13. qualifies() refuses such a wallet; one with nothing unsold is fine.
        "unread_unsold": unknown_n if held is None else 0,
        # Worst case for the coins we can't see the end of (nightly review 2026-12-19): what they cost, and the
        # result if every one was lost. A coin dumped or burned in an unread stretch is a loss the score can't see.
        "unknown_cost_sol": round(unknown_cost, 6) if held is not None else "",
        "pnl_sol_if_unknown_lost": round(sum(pnls) - unknown_cost, 6) if held is not None else "",
        "never_sold_share": round(held_n / (sold_n + held_n), 4) if held is not None and sold_n + held_n else "",
        "trades_counted": len(pnls),
        "wins": wins,
        "win_rate": round(wins / len(pnls), 4) if pnls else 0.0,
        "pnl_sol": round(sum(pnls), 6),
        "best_share": round(max(pnls) / positive, 4) if positive > 0 else 0.0,
        "median_hold_min": round(median(holds), 1) if holds else "",
        "coins_traded": len(_positions(trades)),
        "days": len(days),
    }


# Behavior checks (2026-12-13, at the meme research desk's request via Brandon): the seed used to call any wallet with
# 1,000 transactions in under 2 days a bot. On Solana almost every active wallet gets there (spam airdrops count too),
# so every candidate in both seeds (150/150, 133/133) was thrown out unscored. A wallet is now a bot only if its own
# swaps trade like a machine; people who click through a Telegram trading bot still count as people.
# Second pass the same evening (the desk's review): the swaps come from stretches spread over 30 days, every check is
# fair to someone who holds for hours (a buy only counts toward "sold within 60 s" if we watched 60 s after it), and a
# preset buy size (a Telegram bot's buy button) only counts alongside a real bot sign.
BOT_SWAPS_PER_DAY = 200         # more swaps a day than a person can place (estimated over the 30 days)
BOT_FLIP_SHARE = 0.5            # half or more of its buys sold again within 60 seconds (10+ buys we could judge)
FLIP_SECONDS = 60
BOT_SANDWICHES = 3              # buy and sell of the same coin within 2 seconds, 3+ times (sandwich / MEV)
BOT_ALL_HOURS_SWAPS = 150       # trading in all 24 hours of the day with 150+ swaps (never sleeps)
BOT_SIZE_CV = 0.03              # 20+ buys all the same size (within 3%): only a supporting sign, never alone


def behavior(trades, windows=None, est_swaps_per_day=None):
    """Machine-like trading in a wallet's own swaps. windows: [(start_ts, end_ts)] ISO strings of the stretches of
    history we actually read (default: first to last swap). Returns {"bot", "reasons", "also", measures...}."""
    tr = sorted(trades, key=lambda x: x["ts"])
    out = {"swaps": len(tr), "reasons": [], "also": []}
    if not tr:
        out["bot"] = False
        return out
    wins = [(_t(a), _t(b)) for a, b in (windows or [(tr[0]["ts"], tr[-1]["ts"])])]
    first, last = _t(tr[0]["ts"]), _t(tr[-1]["ts"])
    days = max((last - first).total_seconds() / 86400, 1 / 24)
    out["swaps_per_day"] = round(est_swaps_per_day if est_swaps_per_day is not None else len(tr) / days, 1)
    if len(tr) >= 20 and out["swaps_per_day"] > BOT_SWAPS_PER_DAY:
        out["reasons"].append(f"{out['swaps_per_day']:.0f} swaps a day")

    def watched_until(ts):
        t = _t(ts)
        return max((b for a, b in wins if a <= t <= b), default=t)

    judged = flips = sandwiches = 0
    for i, x in enumerate(tr):
        if x["side"] != "buy":
            continue
        t0 = _t(x["ts"])
        sold = next((y for y in tr[i + 1:] if y["mint"] == x["mint"] and y["side"] == "sell"), None)
        dt = (_t(sold["ts"]) - t0).total_seconds() if sold else None
        if dt is not None and dt <= 2:
            sandwiches += 1
        if (watched_until(x["ts"]) - t0).total_seconds() >= FLIP_SECONDS:     # we saw the minute after this buy
            judged += 1
            flips += 1 if dt is not None and dt <= FLIP_SECONDS else 0
    out["sandwiches"] = sandwiches
    out["buys_judged"] = judged
    if judged:
        out["flip_share"] = round(flips / judged, 3)
        if judged >= 10 and out["flip_share"] >= BOT_FLIP_SHARE:
            out["reasons"].append(f"{out['flip_share'] * 100:.0f}% of buys sold within 60 s")
    if sandwiches >= BOT_SANDWICHES:
        out["reasons"].append(f"{sandwiches} buy-and-sell within 2 s")
    hours = {_t(x["ts"]).hour for x in tr}
    out["active_hours"] = len(hours)
    # Diagnostic only (2026-12-17 review): "all 24 hours" is counted over the whole month, so a person whose hours shift
    # from day to day can reach it. The share of swaps in the quietest 4 hours of the day (wrapping past midnight)
    # shows whether there is a daily rest: near 0 for someone who sleeps at roughly the same time, about 0.17 for a
    # wallet that trades evenly around the clock. Not used to decide anything yet.
    by_h = [0] * 24
    for x in tr:
        by_h[_t(x["ts"]).hour] += 1
    out["quietest_4h_share"] = round(min(sum(by_h[(h + k) % 24] for k in range(4)) for h in range(24)) / len(tr), 3)
    if len(tr) >= BOT_ALL_HOURS_SWAPS and len(hours) == 24:
        out["reasons"].append("trades in all 24 hours")
    buys = [x["sol"] for x in tr if x["side"] == "buy" and x["sol"] > 0]
    if len(buys) >= 20:
        m = sum(buys) / len(buys)
        cv = (sum((b - m) ** 2 for b in buys) / len(buys)) ** 0.5 / m
        out["size_cv"] = round(cv, 4)
        if cv < BOT_SIZE_CV:
            out["also"].append("every buy the same size")      # a preset buy button: supporting sign only
    out["bot"] = bool(out["reasons"])
    return out


def qualifies(s):
    return (s["closed"] >= MIN_CLOSED and s["win_rate"] >= MIN_WIN_RATE and s.get("days", MIN_DAYS) >= MIN_DAYS
            and s["pnl_sol"] > 0 and s["best_share"] <= MAX_BEST_SHARE and not s.get("unread_unsold", 0))


def fetch_swaps(helius, wallet, sigs, failed=None):
    """sigs: list of signature dicts (newest first). Returns parsed swaps, oldest first. failed (a list), if given,
    collects the signatures whose transaction couldn't be loaded (Helius error, or no answer)."""
    out = []
    for s in reversed(sigs):
        if s.get("err") is not None:
            continue
        if helius.blocked:
            if failed is not None:
                failed.append(s["signature"])
            continue
        tx = helius.call("getTransaction", [s["signature"], TX_OPTS])
        if tx is None and failed is not None:
            failed.append(s["signature"])
        sw = parse_swap(tx, wallet)
        if sw:
            out.append(sw)
    return out


# Retries (nightly review 2026-12-23). The cursor moves past every new signature, so a transaction that failed to load
# was lost for good: from Dec 22 10:30 UTC most of 2TM8's did (277 Helius errors in 90 runs, 14 swaps kept against 208
# on Dec 21). A failed one is now tried again on the next few runs, then given up and counted.
RETRY_RUNS = 4                  # runs a failed transaction is tried in all (the first try included)
MAX_RETRY_PER_RUN = 60          # retries per run at most (1 credit each)


def run_wallets(helius, now, deadline=None):
    """deadline: time.time() value after which we stop; unvisited wallets are picked up next run."""
    wallets = load_state("wallets", {}).get("wallets", [])
    if not wallets:
        return {"wallets": 0, "trades": 0, "note": "no wallets yet - run the seed workflow"}
    cursor = load_state("wallet_cursor", {})
    retry = load_state("wallet_retry", {})          # {wallet: {signature: runs tried}}
    rows, busy = [], 0
    skipped = failed_n = recovered = given_up = 0
    budget = MAX_RETRY_PER_RUN
    for w in wallets:
        if deadline and time.time() > deadline:
            skipped += 1
            continue
        addr = w["address"]
        waiting = retry.get(addr, {})
        for sig in list(waiting):
            if budget <= 0 or helius.blocked:
                break
            budget -= 1
            tx = helius.call("getTransaction", [sig, TX_OPTS])
            if tx is not None:
                del waiting[sig]
                recovered += 1
                sw = parse_swap(tx, addr)
                if sw:
                    rows.append(sw)
            else:
                waiting[sig] += 1
                if waiting[sig] >= RETRY_RUNS:
                    del waiting[sig]
                    given_up += 1
        params = {"limit": MAX_NEW_TX_PER_RUN}
        if cursor.get(addr):
            params["until"] = cursor[addr]
        else:
            params["limit"] = 10       # first time: start from now, not from history
        sigs = helius.call("getSignaturesForAddress", [addr, params])
        if helius.blocked:
            break
        if sigs:
            if len(sigs) >= MAX_NEW_TX_PER_RUN:
                busy += 1
            cursor[addr] = sigs[0]["signature"]
            if params.get("until"):
                failed = []
                rows.extend(fetch_swaps(helius, addr, sigs, failed))
                failed_n += len(failed)
                for sig in failed:
                    waiting[sig] = waiting.get(sig, 0) + 1
        if waiting:
            retry[addr] = waiting
        else:
            retry.pop(addr, None)
    stamp = now.strftime("%Y-%m-%d/%H%M")
    write_rows(DATA_DIR / "wallet_trades" / f"{stamp}.csv.gz", rows)
    save_state("wallet_cursor", cursor)
    save_state("wallet_retry", retry)
    return {"wallets": len(wallets), "trades": len(rows), "maxed_out": busy, "skipped_for_time": skipped,
            "tx_failed": failed_n, "recovered": recovered, "given_up": given_up,
            "retry_waiting": sum(len(v) for v in retry.values())}
