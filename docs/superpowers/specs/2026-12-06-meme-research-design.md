# Meme Coin Research — Design

Approved by Brandon in chat on 2026-12-06.

## Why
Brandon wants to know whether there is a repeatable way to catch Solana meme coins
that 3x+ in a day, and whether the habits of consistently profitable wallets can
improve his crypto bots. The answer must be honest, including "there's no edge here."

## Goals
- Record every new Solana meme coin that shows early traction, winners and losers alike
  (no survivorship bias), every 15 minutes.
- Find ~50 wallets that profit consistently across many coins (not one lucky hit,
  not creators, insiders or first-block snipers) and log every trade they make.
- After ~3 weeks: report which signals, known at the time you could have bought,
  separate coins that went 3x within 24h from ones that died, and whether following
  the wallets helps, after a 1–2 minute delay and realistic slippage.
- Feed exit/entry habits of top wallets into Claude's crypto bot later.

## Non-goals / anti-goals
- No trading, no wallet, no money.
- Not a signal service. A pretty report that hides "nothing works" is a failure.
- Must not exceed free tiers (Helius 1M credits/mo, 10 req/s; GeckoTerminal ~30 calls/min).

## Approach (chosen)
GitHub Actions cron every 15 minutes runs Python collectors and commits gzipped CSV
data to this repo. Considered and rejected: running from Claude's workspace (data
sites blocked); a hosted server (costs money, more to maintain).

## Data sources
- GeckoTerminal public API (no key): new pools, trending pools, pool stats
  (price, volume and buys/sells/buyers/sellers per window, liquidity, age, DEX).
- Helius RPC (secret `HELIUS_API_KEY`): top holders, mint/freeze authority,
  wallet transaction history (getSignaturesForAddress + getTransaction, 1 credit each).

## Coin tracker rules (my calls)
- Universe: Solana pools younger than 24h, seen in new or trending feeds, that meet a
  traction bar at first sight: liquidity >= $5,000 and 1h volume >= $5,000.
  The bar uses only information available at that moment.
- At first sight: record all stats + holder concentration (top 10 holders excluding
  pool/program accounts), mint and freeze authority.
- Snapshot every run until 48h old or dead (1h volume < $100 for 2 runs in a row).
- Outcome label (computed at analysis time): max price within 24h of first sight / price at first sight.

## Wallet tracker rules (my calls)
- Seed (one-off, manual workflow): take Solana meme coins from the past ~7 days that
  went 3x+ within a day, collect wallets that bought before the run-up, drop anyone
  buying in the first ~2 blocks (snipers) and wallets showing up everywhere (bots),
  then score candidates on their own recent history: realized profit, win rate,
  number of distinct coins. Keep the top 50. Re-seed later from our own winners.
- Every run: fetch new transactions for each tracked wallet and log parsed swaps
  (coin, buy/sell, SOL amount, token amount, time).
- Credit guard: stop Helius calls when the month's estimated usage passes 850k.

## Reporting
- Sunday progress note via a Claude scheduled task (phone notification).
- Final report after ~3 weeks of data.
