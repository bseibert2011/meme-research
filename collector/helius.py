"""Helius RPC client with pacing and a monthly credit guard (free plan: 1M credits, 10 req/s)."""
import json
import os
import re
import threading
import time
from datetime import datetime, timezone

import requests
from solders.pubkey import Pubkey

from collector.storage import STATE_DIR

CREDIT_LIMIT = 850_000      # stop before the 1M free allowance
MIN_GAP = 0.13              # ~7.5 requests/second
# Nightly review 2026-12-24: from Dec 22 most of 2TM8's transactions came back "Transaction version (1) is not
# supported by the requesting client" (-32015). That answer never changes, so retrying with the same options can't
# load them. getTransaction asks again once, with the version the error names.
VERSION_ERROR = -32015
_VERSION_RE = re.compile(r"Transaction version \((\d+)\)")
CREDIT_COST = {"getProgramAccounts": 10, "getTokenAccountsByOwner": 10}  # counted high to be safe; the rest cost 1


def credits_path():
    # the seed workflow writes its own file so the two jobs never edit the same file
    return STATE_DIR / os.environ.get("CREDITS_FILE", "credits.json")


def _read_used(path, month):
    try:
        d = json.loads(path.read_text())
        return int(d.get("used", 0)) if d.get("month") == month else 0
    except (ValueError, OSError):
        return 0


def _month():
    return datetime.now(timezone.utc).strftime("%Y-%m")


def is_wallet(address):
    """True for normal wallets (on the ed25519 curve); False for pools/programs/PDAs."""
    try:
        return Pubkey.from_string(address).is_on_curve()
    except Exception:
        return False


class Helius:
    def __init__(self, api_key, session=None):
        self.url = f"https://mainnet.helius-rpc.com/?api-key={api_key}"
        self.s = session or requests.Session()
        self._last = 0.0
        self._lock = threading.Lock()   # several seed workers share one pace and one credit count
        self.blocked = False
        self.errors = 0
        self.error_kinds = {}          # "method code: message" -> count, so last_run.json says why (2026-12-23)
        self.month = _month()
        own = credits_path()
        self.others = sum(_read_used(f, self.month) for f in own.parent.glob("credits*.json") if f != own)
        self.used = self.others + _read_used(own, self.month)   # whole month, all jobs

    def save_credits(self):
        p = credits_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"month": self.month, "used": self.used - self.others}))

    def call(self, method, params, tries=3):
        """JSON-RPC call. Returns `result` or None on failure / over budget."""
        if self.used >= CREDIT_LIMIT:
            self.blocked = True
            return None
        why = "no answer"
        for attempt in range(tries):
            with self._lock:                       # book the next free slot, then wait for it outside the lock
                slot = max(time.time(), self._last + MIN_GAP)
                self._last = slot
                self.used += CREDIT_COST.get(method, 1)
            wait = slot - time.time()
            if wait > 0:
                time.sleep(wait)
            try:
                r = self.s.post(self.url, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
                                timeout=30)
            except requests.RequestException as e:
                why = type(e).__name__
                time.sleep(2 * (attempt + 1))
                continue
            if r.status_code != 200:
                why = f"HTTP {r.status_code}"
            if r.status_code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            if r.status_code != 200:
                time.sleep(2 * (attempt + 1))
                continue
            try:
                j = r.json()
            except ValueError:
                why = "not JSON"
                continue
            if "error" in j:
                newer = _newer_version(method, params, j["error"])
                if newer is not None:
                    params = [params[0], {**params[1], "maxSupportedTransactionVersion": newer}] + list(params[2:])
                    continue
                # e.g. long-term storage misses; not worth retrying
                self._error(method, j["error"])
                return None
            return j.get("result")
        self._error(method, {"code": why, "message": f"{tries} tries"})
        return None

    def _error(self, method, err):
        self.errors += 1
        if isinstance(err, dict):
            kind = f"{method} {err.get('code', '')}: {str(err.get('message', ''))[:80]}"
        else:
            kind = f"{method}: {str(err)[:80]}"
        self.error_kinds[kind] = self.error_kinds.get(kind, 0) + 1


def _newer_version(method, params, err):
    """The transaction version to ask for again, when getTransaction was refused only because the transaction is a
    newer version than we said we read; else None."""
    if method != "getTransaction" or not isinstance(err, dict) or err.get("code") != VERSION_ERROR:
        return None
    m = _VERSION_RE.search(str(err.get("message", "")))
    if not m or len(params) < 2 or not isinstance(params[1], dict):
        return None
    v = int(m.group(1))
    return v if v > int(params[1].get("maxSupportedTransactionVersion", 0) or 0) else None


def _pct(part, whole):
    return round(100.0 * part / whole, 4) if whole else ""


def holder_stats(helius, mint):
    """Share of supply held by the largest real wallets, excluding pools/program accounts."""
    empty = {"top1_pct": "", "top10_pct": "", "pool_held_pct": ""}
    largest = helius.call("getTokenLargestAccounts", [mint])
    supply = helius.call("getTokenSupply", [mint])
    if not largest or not supply:
        return empty
    accounts = largest.get("value") or []
    total = (supply.get("value") or {}).get("uiAmount") or 0
    if not accounts or not total:
        return empty
    owners_res = helius.call("getMultipleAccounts", [[a["address"] for a in accounts], {"encoding": "jsonParsed"}])
    if not owners_res:
        return empty
    wallet_amts, pool_amt = [], 0.0
    for acc, info in zip(accounts, owners_res.get("value") or []):
        amt = acc.get("uiAmount") or 0.0
        try:
            owner = info["data"]["parsed"]["info"]["owner"]
        except (TypeError, KeyError):
            owner = None
        if owner and is_wallet(owner):
            wallet_amts.append(amt)
        else:
            pool_amt += amt
    wallet_amts.sort(reverse=True)
    return {
        "top1_pct": _pct(wallet_amts[0], total) if wallet_amts else 0.0,
        "top10_pct": _pct(sum(wallet_amts[:10]), total),
        "pool_held_pct": _pct(pool_amt, total),
    }


def mint_info(helius, mint):
    """Can the creator still mint more tokens or freeze wallets? (True = risk)"""
    res = helius.call("getAccountInfo", [mint, {"encoding": "jsonParsed"}])
    try:
        info = res["value"]["data"]["parsed"]["info"]
    except (TypeError, KeyError):
        return {"mint_authority": "", "freeze_authority": ""}
    return {"mint_authority": info.get("mintAuthority") is not None,
            "freeze_authority": info.get("freezeAuthority") is not None}
