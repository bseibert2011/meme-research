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
