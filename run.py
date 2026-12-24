"""Every-15-minute collection run: coins first, then top wallets."""
import json
import os
import sys
import time
import traceback
from datetime import datetime, timezone

from collector.coins import run_coins
from collector.gecko import Gecko
from collector.helius import Helius
from collector.storage import save_state
from collector.wallets import run_wallets


def main():
    started = time.time()
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    key = os.environ.get("HELIUS_API_KEY")
    gecko = Gecko()
    helius = Helius(key) if key else None
    summary = {"ts": now.isoformat(), "helius": bool(key)}
    failures = 0
    for name, fn in (("coins", lambda: run_coins(gecko, helius, now)),
                     ("wallets", lambda: run_wallets(helius, now, deadline=started + 10 * 60) if helius else {"skipped": "no HELIUS_API_KEY"})):
        try:
            summary[name] = fn()
        except Exception:
            failures += 1
            summary[name] = {"error": traceback.format_exc(limit=3)}
            traceback.print_exc()
    summary["gecko_calls"], summary["gecko_errors"] = gecko.calls, gecko.errors
    if helius:
        helius.save_credits()
        summary["helius_credits_month"], summary["helius_errors"] = helius.used, helius.errors
        summary["helius_error_kinds"] = getattr(helius, "error_kinds", {})
    text = json.dumps(summary, indent=1)
    if key:
        text = text.replace(key, "***")   # never let the key reach a committed file
    save_state("last_run", json.loads(text))
    print(text)
    return 1 if failures == 2 else 0


if __name__ == "__main__":
    sys.exit(main())
