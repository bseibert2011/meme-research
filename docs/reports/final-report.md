# Meme coin research: final report (Dec 7 to Dec 27, 2026)

## Verdict: no reliable edge found

Nothing we tested made money in a way that holds up. The one rule that looked good in the numbers gets its entire profit from 5 lucky trades out of 2,975. Without those 5 it earns about +3%, which is noise. Copying the tracked wallets lost money.

The collector only watched. It never traded.

## The numbers first

| What | Number |
|---|---|
| Coins tracked | 18,032 |
| Coins that died (volume dried up) | 17,718 (98%) |
| Coins that lasted 48 hours | 190 |
| Median life of a dead coin | 90 minutes |
| Coins whose pool was nearly empty (under $1,000) 15 minutes after first sight | 49% |
| Coins that went 3x or more within 24h, and you could really have sold | 1,105 of 16,650 (6.6%) |
| Wallets we could follow | 7 (goal was 50) |

How to read this:
- 16,650 is every coin with a full 24 hours of data and a usable price. I dropped 214 coins whose 24h peak was over 1,000x, because those prices are glitches or wash trading.
- "3x" counts only prices seen while the pool held $5,000 or more, so a sale was possible. Without that rule 3,790 coins look like 3x. Most of those peaks happened in a pool that was already drained, so nobody could have sold there.
- Most coins that pass our traction bar are rugs. Of the 9,540 coins that were drained or under $5,000 liquidity at the next 15-minute check, only 4 ever went 3x (0.04%). Of the 7,110 still liquid at that check, 1,101 (15.5%) did.

## Signals at first sight: 3x winners vs the rest

Middle values (medians). "Separation" is 0.50 for no difference and 1.00 for perfect. Anything between 0.40 and 0.60 is weak.

| Signal | Winners | Rest | Separation |
|---|---|---|---|
| Buys per sell (1h) | 2.5 | 1.7 | 0.67 |
| Buyers per seller (1h) | 7.0 | 4.1 | 0.56 |
| Volume, 1h | $36k | $96k | 0.38 (winners have less volume) |
| Volume / liquidity | 2.1 | 4.3 | 0.39 |
| Liquidity | $19k | $22k | 0.43 |
| Price change, 1h | +46% | +52% | 0.47 |
| Age at first sight | 5.2 min | 5.7 min | 0.49 |
| Top-10 holders' share | 14% | 12% | 0.55 |
| DEX: 3x rate | pumpswap 7.7%, meteora 1.9%, other 2.7% | | |
| Mint or freeze authority kept | 2 and 7 coins in total, none won | | |
| Tracked wallets bought | see wallets section | | |

- The only signal with any pull is buys vs sells. Winners had more buying than selling. It held in both halves of the data (0.62 early, 0.67 late), but it is a weak signal.
- Mint and freeze authority tell us nothing. Almost no coin kept either.
- The strongest single fact is not a first-sight signal: whether the pool still has liquidity 15 minutes later. That cuts 16,650 coins to 7,110 and takes the 3x rate from 6.6% to 15.5%.

## Backtests

Rules: buy at the next 15-minute snapshot price plus 5% slippage. Sell with 5% slippage. A $100 position. Selling into a thin pool costs extra (pool liquidity under $5,000 gets a haircut, and a gain is not trusted below that). Stops and take-profits are checked only at each snapshot, so real fills would be worse in fast moves.

Average result per trade. "Hit" is the share of trades that made money.

| Rule | Exit | Trades | Average | Hit |
|---|---|---|---|---|
| Buy every coin | hold 24h | 16,648 | -73% | 2% |
| Buy every coin | take 3x | 16,648 | -47% | 4% |
| Buy every coin | stop 30% | 16,648 | -72% | 1% |
| Buy every coin | trailing stop 30% | 16,648 | -65% | 2% |
| Only if still liquid at next snapshot | hold 24h | 7,110 | -48% | 4% |
| Only if still liquid at next snapshot | stop 30% | 7,110 | -46% | 3% |
| Only if still liquid at next snapshot | trailing stop 30% | 7,110 | -42% | 5% |
| Only if still liquid at next snapshot | take 3x, stop 30% | 7,110 | +6% (range -12% to +26%) | 8% |
| Still liquid + buys/sells 2 or more | take 2x, stop 30% | 2,975 | +41% (range +4% to +79%) | 20% |
| Still liquid + buys/sells 2 or more | take 3x, stop 30% | 2,975 | +33% (range -4% to +73%) | 10% |
| Still liquid + buys/sells 2 or more | hold 24h | 2,975 | -49% | 4% |
| Still liquid + buys/sells 2 or more | trailing stop 30% | 2,975 | -42% | 6% |

Ranges are 90% bootstrap ranges. The median trade lost 100% in every row. Holding, simple stops and trailing stops all lost money. Only quick take-profit exits were positive.

The best-looking rule is "still liquid at next snapshot + buys/sells of 2 or more + sell at 2x or stop at -30%". Why I don't trust it:
- Remove the 5 best trades (94x to 414x) and the average falls from +41% to about +3%.
- By week: Dec 7-13 -41%, Dec 14-20 +65%, Dec 21-26 +24%. Only 10 of 20 days were positive.
- Out of sample: it was built on Dec 7-19 (+54%) and tested on Dec 20-26 (+25%). Still positive, but the gain is shrinking, and I tried 9 rules with 7 exits each, so some luck is expected.
- Slippage: with 10% each way the average is +27%. With 15% it is +15%. Real memecoin slippage can be worse than that on the exact moments a coin is pumping.
- Prices are only every 15 minutes. A coin that doubles and falls back between snapshots is invisible, in both directions.

What would change my mind: the same rule making money on a fresh 2-3 weeks of data that I never looked at, with the top few trades removed.

## Tracked wallets

We only found 7 wallets that pass the checks, not 50. Seed results and the live record (Dec 19 to Dec 27, 2,038 trades, 328 coin positions):

| What | Number |
|---|---|
| Wallets followed | 7 (6 traded; 5 of them in 6+ coins) |
| Trades logged | 2,038 (1,065 buys, 973 sells) |
| Positions they sold | 325 of 328 |
| Win rate on closed positions | 47% |
| Their combined profit on those positions | -10.3 SOL on about 404 SOL bought (-2.5%) |
| Typical hold (first buy to first sell) | 95 min middle value; 17% sold within 5 min, 41% within 1 h, 90% within 4 h |
| How they exit | usually 2 sells per coin; nearly every position fully sold, 3 never sold |
| Never sold (seed `never_sold_share`) | tracked 7: 0% to 7%. 57 non-bot candidates scored since Dec 13: middle value 0%, average 7%, 12% of them above 20% |
| Candidates who are people and made money | 37% of 57; middle result -2.2 SOL |

The wallets' record is not better than the market. The seed picked them using a look-back on past winners, and they have not stayed profitable on live data.

Following them (enter at the next snapshot after their buy, 5% slippage each way). Only 138 of their buys were in coins we also tracked, about 7 minutes apart on average:

| Exit | Trades | Average | Hit |
|---|---|---|---|
| Sell when they first sell (at the next snapshot) | 133 | -10% (range -14% to -5%) | 32% |
| Sell when they last sell | 113 | -30% | 18% |
| Hold 24h | 138 | -42% | 9% |
| Take 2x or stop 30% | 138 | -26% | 10% |

Following lost money on every exit tried.

Wallet buys as a first-sight signal: the 84 coins they bought since Dec 19 went 3x 43% of the time, against 6.6% for all coins. This is not a usable signal. They bought a median of 5.5 hours after we first saw the coin, so they only buy coins that have already survived.

## What to do with this

1. Don't build a bot on any rule here. The data doesn't support one.
2. The thing worth testing next is the exit style, not the entry. Quick take-profits were the only thing that moved results from negative to about zero.
3. If you want one more test: write the "still liquid + buys/sells 2 or more + take 2x, stop 30%" rule down as a pledge, then run it on new data collected after Dec 27 and count it only if it still earns more than +10% without the top 5 trades.
4. Wallet-copying needs a much bigger and better wallet list first. The seed workflow found 7 of the 50 targeted. Re-seeding from our own winners is the way, but the list is small and a 7-wallet result isn't reliable either way.

## Limits of this study

- About 3 weeks of data. Before Dec 14 the collector saw about 300-440 coins a day, then about 1,100 a day after the fixes. Early days weigh little.
- 15-minute snapshots, no order-book depth, and no real fills. Backtest prices are the most generous view the data allows.
- Snapshots stop when a coin dies (volume under $100 for 2 runs), so a revival after that is not seen.
- The pool-liquidity haircut and the $100 position size are my assumptions.
- Wallet results come from 7 wallets and 8 days, so they are small samples.
- I tried many rules. Some of the good-looking ones are luck.

Collection stats: 801 runs Dec 20-27, the longest gap 19 minutes. Helius credits used this month: 339,785 of 850,000.
