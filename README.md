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
Now each candidate's own swaps over the last 30 days are read (up to 3,000 signatures, 400 transactions opened, 80
swaps) and it is a bot only if it trades like a machine (collector/wallets.py `behavior`): over 200 swaps a day, a
median round trip under a minute, half its round trips closed within 60 seconds, 3+ buy-and-sell of the same coin
within 2 seconds (sandwiches), 20+ buys all the same size, or trading in all 24 hours with 150+ swaps. People who
trade through a Telegram trading bot still count as people. Every candidate is scored either way and the reasons are
saved in data/seed/*_wallet_scores.csv.gz, so the bot calls can be checked.
