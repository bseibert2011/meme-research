"""Top-wallet tracker: score wallets on their own trades and log every new trade they make."""
import time
from datetime import datetime
from statistics import median

from collector.storage import DATA_DIR, load_state, save_state, write_rows
from collector.swaps import parse_swap

MIN_CLOSED = 8
MIN_WIN_RATE = 0.45
MAX_BEST_SHARE = 0.7     # no more than 70% of profit from a single coin
CLOSED_FRACTION = 0.9    # sold >= 90% of what was bought = round trip finished
MAX_NEW_TX_PER_RUN = 100
TX_OPTS = {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0}


def _t(ts):
    return datetime.fromisoformat(ts)


def score_wallet(trades):
    pos = {}
    for tr in sorted(trades, key=lambda x: x["ts"]):
        p = pos.setdefault(tr["mint"], {"spent": 0.0, "got": 0.0, "bought": 0.0, "sold": 0.0,
                                        "first_buy": None, "last_sell": None})
        if tr["side"] == "buy":
            p["spent"] += tr["sol"]
            p["bought"] += tr["tokens"]
            p["first_buy"] = p["first_buy"] or tr["ts"]
        elif p["bought"] > 0:          # ignore sells of coins bought before our window
            p["got"] += tr["sol"]
            p["sold"] += tr["tokens"]
            p["last_sell"] = tr["ts"]
    pnls, holds = [], []
    for p in pos.values():
        if p["bought"] > 0 and p["sold"] >= CLOSED_FRACTION * p["bought"]:
            pnls.append(p["got"] - p["spent"])
            holds.append((_t(p["last_sell"]) - _t(p["first_buy"])).total_seconds() / 60)
    wins = sum(1 for x in pnls if x > 0)
    positive = sum(x for x in pnls if x > 0)
    return {
        "closed": len(pnls),
        "wins": wins,
        "win_rate": round(wins / len(pnls), 4) if pnls else 0.0,
        "pnl_sol": round(sum(pnls), 6),
        "best_share": round(max(pnls) / positive, 4) if positive > 0 else 0.0,
        "median_hold_min": round(median(holds), 1) if holds else "",
        "coins_traded": len(pos),
    }


def qualifies(s):
    return (s["closed"] >= MIN_CLOSED and s["win_rate"] >= MIN_WIN_RATE
            and s["pnl_sol"] > 0 and s["best_share"] <= MAX_BEST_SHARE)


def fetch_swaps(helius, wallet, sigs):
    """sigs: list of signature dicts (newest first). Returns parsed swaps, oldest first."""
    out = []
    for s in reversed(sigs):
        if s.get("err") is not None:
            continue
        tx = helius.call("getTransaction", [s["signature"], TX_OPTS])
        if helius.blocked:
            break
        sw = parse_swap(tx, wallet)
        if sw:
            out.append(sw)
    return out


def run_wallets(helius, now, deadline=None):
    """deadline: time.time() value after which we stop; unvisited wallets are picked up next run."""
    wallets = load_state("wallets", {}).get("wallets", [])
    if not wallets:
        return {"wallets": 0, "trades": 0, "note": "no wallets yet - run the seed workflow"}
    cursor = load_state("wallet_cursor", {})
    rows, busy = [], 0
    skipped = 0
    for w in wallets:
        if deadline and time.time() > deadline:
            skipped += 1
            continue
        addr = w["address"]
        params = {"limit": MAX_NEW_TX_PER_RUN}
        if cursor.get(addr):
            params["until"] = cursor[addr]
        else:
            params["limit"] = 10       # first time: start from now, not from history
        sigs = helius.call("getSignaturesForAddress", [addr, params])
        if helius.blocked:
            break
        if not sigs:
            continue
        if len(sigs) >= MAX_NEW_TX_PER_RUN:
            busy += 1
        cursor[addr] = sigs[0]["signature"]
        if params.get("until"):
            rows.extend(fetch_swaps(helius, addr, sigs))
    stamp = now.strftime("%Y-%m-%d/%H%M")
    write_rows(DATA_DIR / "wallet_trades" / f"{stamp}.csv.gz", rows)
    save_state("wallet_cursor", cursor)
    return {"wallets": len(wallets), "trades": len(rows), "maxed_out": busy, "skipped_for_time": skipped}
