# Meme Coin Research

Collects data on new Solana meme coins and on consistently profitable wallets, so we can
test which signals (if any) separate coins that 3x in a day from the ones that die.
No trading, no wallet, no money.

- **collect** (every 15 min): logs new coins with early traction and snapshots them until
  they die or turn 48h old; logs every trade the tracked top wallets make.
- **seed-wallets** (run by hand): looks back over the past week, finds wallets that bought
  3x coins before the run-up, and keeps the 50 with the best consistent track record.

Data lands in `data/` as gzipped CSV files. The Helius key lives in the repo secret
`HELIUS_API_KEY`. Design: `docs/superpowers/specs/2026-12-06-meme-research-design.md`.

## Bot filter (behavior checks, 2026-12-13)

The seed used to call any wallet with 1,000 transactions in under 2 days a bot. On Solana nearly every active wallet
gets there (spam airdrops count), so every candidate in the Dec 7 and Dec 13 seeds was thrown out without being scored.
Now every signature of each candidate's last 30 days is listed and up to 800 transactions are opened: all of them,
or 8 unbroken stretches of 100 spread evenly over the month, so buys and sells stay together and the whole month is
seen. A wallet is a bot only if it trades like a machine (collector/wallets.py `behavior`): about 200+ swaps a day
over the month, half or more of its buys sold within 60 seconds (a buy only counts if we watched the minute after it,
so a short stretch can't make a long holder look like a flipper), 3+ buy-and-sell of the same coin within 2 seconds
(sandwiches), or trading in all 24 hours with 150+ swaps. A preset buy size (a Telegram trading bot's buy button) is
only noted, never enough alone. To qualify, a wallet also needs finished trades on 4+ different days. Every candidate
is scored either way, with its reasons, in data/seed/*_wallet_scores.csv.gz.

Coins bought and never sold (2026-12-13): a trade used to count only once the wallet sold 90% of it, so a coin held
to zero after a rug never counted, and a wallet that sold 9 winners and held 11 rugs scored 100%. Now each wallet's
current token holdings are read (both token programs) and every coin it bought, never sold and still holds counts at
today's GeckoTerminal price (no price = dead = worth 0). Coins neither sold nor still held (moved out, or sold in a
stretch we didn't read) stay out of the score and are counted in `unknown_exits`. New columns: `held_bags`,
`held_value_sol`, `never_sold_share` (how often it never sold), `trades_counted`.

Quick screen (2026-12-14): the Dec 14 seed read 92 early buyers of winners in depth and every one was a machine:
about 20,000 swaps a day, 97-100% of buys sold within 60 seconds, hundreds of sandwiches, and losing money on the
trades we saw. Bots that buy every coin top the "winners hit" list, so they crowded out everyone else. Now up to 3,000
early buyers get one cheap call first (their last 1,000 transactions): faster than 5,000 a day means a machine, noted
in the scores file as "quick screen" without the costly read. Up to 120 of the rest are read in depth.

## Schedule

GitHub's 15-minute schedule fired only every 65-80 minutes, so since 2026-12-13 one collect run stays up for almost
6 hours and collects itself on every quarter hour; an hourly schedule restarts it.
