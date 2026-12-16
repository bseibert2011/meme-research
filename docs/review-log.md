# Nightly review log

Claude's nightly reviewer (set up Dec 13, 2026) checks this project for mistakes and blind spots, fixes clear bugs
with tests and lists what needs Brandon. Newest first.

## 2026-12-15 (Tue) — health (deep review is Wed)

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hourly hand-over, as normal). 101 `data:` commits
in the last 24 h; largest gap 18 min (after 18:00 UTC). Helius: 202,822 of 850,000 credits used this month (collect
19,850, seed 182,972). `state/last_run.json`: 0 Helius and 0 GeckoTerminal errors, 132 coins tracked. Tests: 42 passed.

**Last night's seed run (on the fixed code) kept nobody.** 16 real-market winners, 69 early buyers scored: 49 machines,
20 people, 0 qualify. The people's records really are poor (best: 65 finished trades on 13 days, 52% wins, but −1.4
SOL), so the filter isn't the problem this time. `state/wallets.json` is empty, so the collector follows no wallets.
For Wednesday: 12 of the 20 "people" look like one operator's wallet group (each spent about 0.9-3 SOL early, 24-41 swaps,
4-6 coins, 3-5 of them with unknown exits, nothing sold). Check whether the bot filter should catch them.

**Needs Brandon.** Nothing.

## 2026-12-14 (Mon) — health + the Dec 14 priority note (the wallet search finds no people; answered here)

**Health.** No failed runs in 24 h (collect runs show "cancelled" when the hourly schedule hands over to the
long-running loop; that's normal). 100 `data:` commits in the last 24 h; largest gap 18 min (22:15 UTC). Helius:
155,574 of 850,000 credits used this month (collect 15,315, seed 140,259). `state/last_run.json`: 0 Helius and 0
GeckoTerminal errors, 106 coins tracked. Tests: 42 passed.

**Found: every "winner" was a fake market, so every early buyer was a machine.** All 75 winners of the Dec 7, 13 and 14
seeds were rugged or wash-traded pools taken from the top of the volume list: liquidity of fractions of a dollar
(e.g. $0.0058, the pool was emptied), about 2,000 buyers but only 15-50 sellers in 24 h, $7-30M "volume", and "pumps"
of 10,000x to 6,700,000x. The same tickers repeat (USQR 3 times, UOF 3, NBR 3): serial copy-paste coins. The quick
screen and the bot filter were right; the candidates came from the wrong coins.

**Fixed (8b37439).** A winner now needs $5,000+ liquidity (the collector's own bar), at least 1 seller per 10 buyers
over 24 h, and a run-up under 1,000x (`collector/seed.py real_market`). The seed log now prints how many pools were
real and how many were skipped. Two tests added; both failed before the fix. On the saved files, 0 of the 75 old
winners pass. On our own Dec 12-14 snapshots, 52 of 200 coins pass and 14 of those ran 3x in a day, so the filter
leaves real winners to study. Not checked: Jupiter Ultra-style trades whose fee is paid by a relayer are still missed
(the buyer is taken as the fee payer); likely a small share.

**Note for the coin study.** The same fakes reach the collector: 1,307 of the 2,771 tracked pools with 100+ buyers
in a day had under 1 seller per 10 buyers, and many end with liquidity near $0. Any "which coins 3x" analysis should
separate them first, or the fakes' made-up prices will dominate.

**Started one seed run** on the fixed code (run 49463225458, 04:27 UTC). Next review: read its log line "pools 6h-8d
old: ... real markets" and how many people it keeps, then the `unknown_exits` share of kept wallets.

**Needs Brandon.** Nothing.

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
