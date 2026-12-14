# Nightly review log

Claude's nightly reviewer (set up Dec 13, 2026) checks this project for mistakes and blind spots, fixes clear bugs
with tests and lists what needs Brandon. Newest first.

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
