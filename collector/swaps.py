"""Turn a raw Solana transaction (jsonParsed) into a buy/sell row for one wallet.

Works from balance changes instead of decoding each DEX's instructions, so it handles
Pump.fun, PumpSwap, Raydium, Meteora, Jupiter routes alike.
"""
from datetime import datetime, timezone

WSOL = "So11111111111111111111111111111111111111112"
MIN_SOL = 0.001          # ignore dust
MIN_TOKEN_FRACTION = 1e-9


def _keys(tx):
    try:
        keys = tx["transaction"]["message"]["accountKeys"]
    except (TypeError, KeyError):
        return []
    return [k["pubkey"] if isinstance(k, dict) else k for k in keys]


def fee_payer(tx):
    keys = _keys(tx)
    return keys[0] if keys else None


def _ui(b):
    t = b.get("uiTokenAmount") or {}
    if t.get("uiAmount") is not None:
        return float(t["uiAmount"])
    try:
        return int(t.get("amount", 0)) / (10 ** int(t.get("decimals", 0)))
    except (TypeError, ValueError):
        return 0.0


def _token_deltas(meta, wallet):
    deltas = {}
    for sign, key in ((-1, "preTokenBalances"), (1, "postTokenBalances")):
        for b in meta.get(key) or []:
            if b.get("owner") == wallet:
                deltas[b["mint"]] = deltas.get(b["mint"], 0.0) + sign * _ui(b)
    return deltas


def parse_swap(tx, wallet):
    if not tx:
        return None
    meta = tx.get("meta") or {}
    if meta.get("err") is not None:
        return None
    keys = _keys(tx)
    if wallet not in keys:
        return None
    i = keys.index(wallet)
    try:
        sol = (meta["postBalances"][i] - meta["preBalances"][i]) / 1e9
    except (KeyError, IndexError, TypeError):
        return None
    deltas = _token_deltas(meta, wallet)
    sol += deltas.pop(WSOL, 0.0)
    changed = {m: d for m, d in deltas.items() if abs(d) > MIN_TOKEN_FRACTION}
    if len(changed) != 1 or abs(sol) < MIN_SOL:
        return None
    mint, tok = next(iter(changed.items()))
    if tok > 0 and sol < 0:
        side = "buy"
    elif tok < 0 and sol > 0:
        side = "sell"
    else:
        return None
    bt = tx.get("blockTime")
    ts = datetime.fromtimestamp(bt, timezone.utc).isoformat() if bt else ""
    sig = (tx.get("transaction") or {}).get("signatures", [""])[0]
    return {"sig": sig, "ts": ts, "slot": tx.get("slot", ""), "wallet": wallet, "mint": mint, "side": side,
            "sol": round(abs(sol), 9), "tokens": abs(tok), "price_sol": abs(sol) / abs(tok)}
