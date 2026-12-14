# Nightly review log

Claude's nightly reviewer (set up Dec 13, 2026) checks this project for mistakes and blind spots, fixes clear bugs
with tests and lists what needs Brandon. Newest first.

## PRIORITY for the next review (added 2026-12-14 by Claude, main session)
The wallet search finds no people at all. Dec 14 seed (run 49225752351, commit db98a85): 25 winners, only 133 early
buyers found in total; 102 failed the quick screen (5,000+ transactions a day) and the 31 read in depth were all
machines too (about 20,000 swaps a day, 97-100% sold within 60 s, sandwiches). 0 kept, state/wallets.json is empty.
So the problem is where candidates come from, not the bot filter. Find out why (collector/seed.py early_buyers:
300 random transactions per pool in a 4-hour window are mostly bot transactions; check whether parse_swap or
is_wallet drops ordinary buys made through Jupiter, Photon, BullX, Trojan or other trading bots; MIN_BUY_SOL), fix it
with tests, and start one seed run (gh workflow run seed.yml -R bseibert2011/meme-research). Credits used this month:
about 151k of 850k. Don't start more than one seed a night.


## 2026-12-13 (Sun) — health

**Health.** Collection has run every 15 min since the long-running loop started at 01:09 UTC (largest gap since then:
15 min). Largest gap in the last 26 h: 133 min (03:29 to 05:42 UTC Dec 13, before the fix). Helius: 24,413 of 850,000
credits used this month (collect 10,656, seed 13,757). Tests: 39 passed.

**Found: a seed run on old code.** The seed-wallets run started 01:08 UTC (commit 944c6e2) runs code from *before*
tonight's "coins held to zero" fix (2464b46). The corrected seed is queued behind it. The old run will spend about
125k credits on scores without held-to-zero losses, and the collector will track its wallet list for about 5 hours. I
tried to cancel it; that action wasn't allowed. It sorts itself out: the corrected seed starts when the old one ends
(about 06:00 UTC) and overwrites the same day's files around 11:00 UTC (6 AM ET). Two seeds, about 250k credits, leave
plenty of room under the 850k guard.

**Watch on Wed (deep review).** Coins neither sold nor still held stay out of the score (`unknown_exits`). Wallets often
burn or close dead tokens to reclaim rent, which makes a rug look "unknown" instead of a loss. Check the `unknown_exits`
share of the kept wallets in the corrected seed.

**Needs Brandon.** Nothing.
