# Nightly review log

Claude's nightly reviewer (set up Dec 13, 2026) checks this project for mistakes and blind spots, fixes clear bugs
with tests and lists what needs Brandon. Newest first.

## 2027-01-01 (Fri) — health (deep review was options-bot)

**Health.** Collect runs, last 24 h: 3 succeeded, 4 "cancelled" at the 5.5-hour hand-over as normal, 1 running. No
failures. **101 `data:` commits in 24 h; largest gap 15.4 min** (09:33 to 09:49 UTC). Helius: 5,767 of 850,000
credits in January (collect only, about 4,900 a day). Last pass (04:15 UTC): 0 Helius errors, 0 GeckoTerminal errors,
0 failed or given-up transactions, nothing waiting for a retry, 132 coins tracked, 7 wallets. Tests: 56 passed. No
seed run was started.

**FOR RELEASE (still open, fourth night):** `.github/workflows/collect.yml` line 39 is unchanged: add `|| true` after
`git rebase --abort 2>/dev/null`, and optionally a last `if: always()` step that starts the next run. Evidence as on
Dec 28 and Dec 30 (gaps of 4 h 56 min and 2 h 47 min); no repeat tonight. No cost. No agent has picked it up: the
dev agent works only in crypto-bot (see tonight's crypto-bot log).

**NEEDS BRANDON:** see tonight's crypto-bot log (who releases meme-research and options-bot fixes).

## 2026-12-31 (Thu) — health (deep review was crypto-bot)

**Health.** Collect runs, last 24 h: 3 succeeded, 2 "cancelled" at the 5.5-hour hand-over as normal, 1 running and
1 waiting. No failures. 101 `data:` commits in 24 h; **largest gap 16.7 min** (15:18 to 15:35 UTC). Helius: the month
rolled over at midnight UTC, so January stands at 832 of 850,000 credits (collect only; `credits_seed.json` still
says December, and the counter reads it as 0 for January, correct). Last pass (04:15 UTC): 0 Helius errors,
0 GeckoTerminal errors, 0 failed or given-up transactions, nothing waiting for a retry, 124 coins tracked, 7 wallets.
Tests: 56 passed. No seed run was started.

**FOR RELEASE (still open, third night):** `.github/workflows/collect.yml` line 39 is unchanged: add `|| true` after
`git rebase --abort 2>/dev/null`, and optionally a last `if: always()` step that starts the next run. Evidence as on
Dec 28 and Dec 30 (gaps of 4 h 56 min and 2 h 47 min); no repeat tonight. No cost.

**NEEDS BRANDON.** Nothing tonight.

## 2026-12-30 (Wed) — deep review: meme-research

**Health.** Collect runs, last 24 h: 2 succeeded, 2 "cancelled" at the 5.5-hour hand-over as normal, 2 running or
waiting, 1 failed: the run started 08:18 UTC lost its GitHub runner ("the hosted runner lost communication with the
server", GitHub's side, not our workflow line). 89 `data:` commits in 24 h; **largest gap 2 h 47 min (11:33 to 14:20
UTC)**: the dead run was only marked failed at 12:21, and GitHub's hourly restarter didn't start the next run until
14:16 (due 12:07 or 13:07). All other gaps were 15-16 min. Helius: 355,594 of 850,000 credits this month (collect
97,344, seed 258,250; no seed run since Dec 19). Last pass (04:15 UTC): 0 Helius errors, 0 GeckoTerminal errors, 0
failed or given-up transactions, nothing waiting for a retry, 127 coins tracked, 7 wallets. Tests: 56 passed (55 + 1
new).

**Data quality: clean.** All 1,807 snapshot files, 21,094 coins since Dec 7. 0 duplicate snapshots (same coin, same
run), 0 duplicate wallet trades (3,089 swaps). Every discovered coin is either still tracked or has an "ended" row.
20,785 ended "dead" (median 1.5 h after discovery) and 220 at 48 h. The "dead" calls are real: in 99.7% the coin was
snapshotted in the run that ended it, with last-hour volume under $100 (median $0); the 31 exceptions are the Dec 17
outage fixed that day. 38 coins came back after ending and were tracked again (fine). Runs per day: 100-101, except
Dec 28 (81, the workflow-line gap) and Dec 30 (89, today's runner loss).

**Found and fixed: a failed holdings read brings back the held-to-zero blind spot (8d18490).** When Helius fails the
holdings call in the seed, `held` is None and every coin bought and never sold (usually a rug held to zero) drops out
of the score. The Dec 13 example (9 winners sold, 11 rugs held) then scores 100% and qualifies. Now the score shows
`unread_unsold`, and `qualifies()` refuses a wallet with any. It hasn't happened yet (0 of 120 and 0 of 57 wallets read
in depth in the Dec 19 and Dec 15 seeds), so no past pick changes. Test added; it failed before the change.

**The 7 live wallets, Dec 19 16:25 to Dec 31 04:19 UTC (11.5 days, today's code, finished coins only):** -10.2 SOL
together, against +36.2 SOL for the same 7 in the Dec 19 seed. 2TM8 +0.82 (seed +16.3), F3qp +1.43 (+9.5), 2XFV
+0.06 (+1.8), BfHX no trades at all (+4.1), Aowq -8.54 (+3.1), BBzP -1.17 (+0.7), 9aMR -2.80 (+0.6). Win rates
0-49% live against 47-63% in the seed. Last week's -5 SOL has doubled. The picks still don't hold up live, so my
recommendation against a recurring wallet search stands. No seed run was started.

**FOR RELEASE:** Still open from Dec 28: `.github/workflows/collect.yml` line 39, `|| true` after
`git rebase --abort 2>/dev/null`. Optional in the same change: a last step with `if: always()` that starts the next run,
so a run that dies early (today's lost runner, Dec 28's network blip) is followed at once instead of up to 2-5 hours
later. Evidence: gaps of 4 h 56 min (Dec 28) and 2 h 47 min (Dec 30). No cost: public repo, same schedule and Helius use.
Note: a lost runner can't run any step, so only the hourly restarter catches that case.

**NEEDS BRANDON.** Nothing tonight.

## 2026-12-29 (Tue) — health (deep review was options-bot)

**Health.** No failed runs in 24 h (4 collect runs succeeded, 3 "cancelled" at the 5.5-hour hand-over as normal,
1 running). 101 `data:` commits in the last 24 h; largest gap 15.4 min (after 22:03 UTC). Helius: 350,780 of 850,000
credits this month (collect 92,530, seed 258,250; no seed run since Dec 19). Last pass (04:15 UTC): 0 Helius errors,
0 GeckoTerminal errors, 0 failed or given-up transactions, nothing waiting for a retry, 125 coins tracked, 7 wallets.
Tests: 55 passed.

**Still open from last night: the collect workflow's retry line can stop collection for hours.** Line 39 of
`.github/workflows/collect.yml` is unchanged: `git rebase --abort` with no rebase in progress exits 128 under
`bash -e` and ends the job before it starts the next run (Dec 28: 4 h 56 min gap). No repeat in the last 24 h. The
old question channel is retired, so it is handed over as a release item.

**FOR RELEASE:** In meme-research's `.github/workflows/collect.yml` line 39, add `|| true` after `git rebase --abort
2>/dev/null` (and, if wanted, start the next run from a final step with `if: always()`). That way a brief network
failure can't end the job before it starts the next run. Evidence: run of Dec 28 12:18 UTC failed at 13:02 on a
135-second network loss, and nothing collected until 17:45 UTC. No cost: the repo is public and the schedule and
Helius use stay the same.

**NEEDS BRANDON.** Nothing tonight.

## 2026-12-28 (Mon) — health (deep review was crypto-bot)

**Health.** Helius: 345,104 of 850,000 credits this month (collect 86,854, seed 258,250; no seed run since Dec 19).
Last pass (04:15 UTC): 0 Helius errors, 0 GeckoTerminal errors, 0 failed or given-up transactions, nothing waiting
for a retry, 127 coins tracked. Tests: 55 passed. The lead answered last night's seed-run question (Dec 28,
20261228T125705Z-788fca37, "hold_cost": no paid search, existing records only), so none was started.

**Found: a 4 h 56 min gap in collection (12:49 to 17:45 UTC), from a bug in the collect workflow's retry line.**
Only 50 `data:` commits in the last 26 h instead of about 100.
- The run started 12:18 UTC failed at 13:02: GitHub's runner couldn't reach github.com for 135 s, so `git pull`
  failed. The fallback `git pull ... || { git rebase --abort; git reset --hard origin/main; }` then ran
  `git rebase --abort` with no rebase in progress, which exits with code 128. The step runs with `bash -e`, so that
  ended the whole job. It never reached its last line, which starts the next run, so nothing collected until GitHub's
  hourly restarter fired at 17:40 (it was due at 13:07).
- Checked here: `bash -e -c 'git pull || { git rebase --abort 2>/dev/null; echo reached; }'` in a fresh repo exits 128
  without printing "reached".
- It is the only failed collect run GitHub lists for this workflow. A real merge conflict (a rebase in progress) still recovers.
- The fix is two words (`|| true` after `git rebase --abort`), plus, if wanted, a final step with `if: always()` that
  starts the next run. It is a workflow change, so I didn't make it (question below).

QUESTION FOR LEAD: May I fix one line in meme-research's collect workflow so a brief network failure no longer stops
data collection for hours (add "|| true" after "git rebase --abort", and start the next run even if this one fails)?
CONTEXT: On Dec 28 GitHub's runner lost its connection for about 2 minutes; the retry line itself then failed and
ended the job, and collection stopped for 4 h 56 min (12:49-17:45 UTC) until GitHub's hourly restarter ran. No cost:
the repository is public, so Actions minutes are free, and the schedule and Helius use stay the same.

**NEEDS BRANDON.** Nothing tonight.

## 2026-12-27 (Sun) — health (deep review was crypto-bot)

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hand-over, as normal; 2 tests runs succeeded).
100 `data:` commits in the last 24 h; largest gap 18.9 min (after 04:34 UTC). Helius: 340,686 of 850,000 credits this
month (collect 82,436, seed 258,250; no seed run since Dec 19). In the 100 runs: 0 Helius errors, 4 GeckoTerminal
errors, 0 failed or given-up transactions, 0 runs that hit the 100-transaction limit, nothing waiting for a retry. 115
coins tracked. Tests: 55 passed.

**The 7 wallets went quiet; the collector is fine.** Swaps logged per UTC day: Dec 24 491, Dec 25 700, Dec 26 13,
Dec 27 21. The two busiest stopped on Dec 25: F3qp (300+ a day) last traded 23:46 UTC, 2XFV (212 on Dec 25) at 19:12.
This is the wallets, not the collector. F3qp's position marker in `state/wallet_cursor.json` didn't move from Dec 25
23:33 to Dec 28 00:18 UTC, so Helius reported no new transactions of any kind for 48 hours, with 0 errors. 2XFV's
hasn't moved since Dec 25 20:04. 2TM8 and Aowq still trade (14 and 5 swaps since Dec 26). It is one more reason
not to judge the Dec 19 picks on this week alone.

**QUESTION FOR LEAD.** Still pending from last night (one more one-time seed run with the fixed score); no answer
recorded yet, so no run was started.

**NEEDS BRANDON.** Nothing tonight.

## 2026-12-26 (Sat) — deep review: meme-research, the 7 wallets' first week live

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hand-over, as normal). 101 `data:` commits in the
last 24 h; largest gap 15.4 min (after 09:48 UTC). Helius: 335,342 of 850,000 credits this month (collect 77,092,
seed 258,250; no seed run since Dec 19). In the 101 runs: 0 Helius errors, 0 GeckoTerminal errors, 0 failed or
given-up transactions, 0 runs that hit the 100-transaction limit. 138 coins tracked. Tests: 55 passed (52 + 3 new).

**Found and fixed: a sale counted in full even when the wallet sold more than we saw it buy (d54c315).**
- 2TM8 bought 71,950 of one coin (FeR8) for 30.35 SOL in the trades we logged, then sold 93,410 for 38.86 SOL. All
  38.86 counted, a "+8.5 SOL win". On the tokens we saw it buy, it sold lower than it paid: -0.4 SOL.
- The extra tokens came from buys we don't see: 2TM8 buys with USDC (not read as a buy), and about 376 of its
  transactions were lost on Dec 22-25 before the Dec 24 fix.
- Now only the part of a sale that matches tokens we saw bought counts, at the sale's price.
- This matters for the seed too: it uses the same score, over 8 sampled stretches of the month, so a wallet buying
  with USDC or in an unread stretch could look better than it is. The Dec 19 picks were scored the old way (2TM8 then:
  +16.3 SOL).
- Two tests added; both failed before the change.

**Also fixed: USDC and USDT swaps are no longer scored as trades (19b7e81)**, as the Dec 23 review suggested before the
next seed run. They are still logged, and the bot checks are unchanged. Test added; it failed before the change.

**The 7 wallets live, Dec 19 16:25 to Dec 27 04:19 UTC (1,987 swaps, 2,024 with dollar swaps), with tonight's
fixes.** Open coins are valued at our last snapshot price (SOL about $60.5, from 486 trades matched to snapshots) or
at 0 if we don't track them.
- 2TM8: 41 round trips, 22 wins, **+3.86 SOL (it read +13.57 before the fix)**. Open: 3.4 SOL of JUP (not a meme
  coin, valued at 0 here, probably worth about what it cost) and 0.49 SOL in AxB3, now worth 0.15. Its record has a
  gap from Dec 22-25.
- F3qp: 160 round trips, 74 wins, +1.06 SOL, nothing open.
- 2XFV: 103 round trips, 49 wins, -0.20 SOL. No trades Dec 21-23 or Dec 26.
- BBzP: 8 round trips, 2 wins, -1.17 SOL; 2 open (0.28 in, worth 0.04).
- 9aMR: 1 coin, 2.53 SOL in, worth 0.97.
- Aowq: 6 round trips, 1 win, -6.68 SOL.
- BfHX: no trades at all in 7.5 days.
- All 7 together: about -5 SOL even if JUP is worth its cost. Only 2TM8 clearly made money, and much less than it seemed.

**Recurring wallet search: my recommendation is still no.** The week Brandon asked us to watch is up. The seed's
picks didn't hold up live, and its score had two blind spots fixed tonight. One more one-time run with the fixed
score would show whether the picks change. It costs nothing extra: this repository is public, so its runs are free,
and a run takes about 45-125k of the free plan's credits (335k of 850k used this month).

QUESTION FOR LEAD: Should one more one-time wallet search (the "seed-wallets" run, started by hand) be run with
tonight's fixed score, with no weekly schedule until its picks prove themselves live?
CONTEXT: In the first week live, the 7 wallets kept on Dec 19 lost about 5 SOL together. Only 2TM8 made money (+3.9
SOL in finished trades), 1 never traded and 2 lost over 1.5 SOL each. Tonight's fixes stop the score from counting
sales of tokens we never saw bought and from scoring USDC swaps. The run costs no money (public repository, free
Helius plan). The nightly reviewer won't start it without your written approval.

**NEEDS BRANDON.** Nothing tonight. The Dec 19 wallet-search question is now with the lead (above), since it adds no
expense.

## 2026-12-25 (Fri) — health (deep review was options-bot)

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hand-over, as normal). 100 `data:` commits in the
last 24 h; largest gap 15.4 min (after 05:33 UTC). Helius: 329,873 of 850,000 credits this month (collect 71,623,
seed 258,250; no seed run since Dec 19). GeckoTerminal: 0 errors. 140 coins tracked. Tests: 52 passed.

**Last night's fix works (c432978).** The newer-version transactions now load. Helius errors in the 108 runs of the
last 26 h: 12, all in the 6 runs from 03:00 to 04:15 UTC on Dec 25, before the collector restarted with the fix. Since
then: 0 errors, 0 failed, nothing waiting to retry. 2TM8's logged swaps: 9 on Dec 23, 4 on Dec 24, 67 on Dec 25. The
trades lost before the fix (about 376) stay lost without a backfill run.

**NEEDS BRANDON.** Nothing new. The weekly wallet-search question of Dec 19 is still open.

## 2026-12-24 (Thu) — health (deep review was crypto-bot)

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hand-over, as normal). 100 `data:` commits in the
last 24 h; largest gap 15.5 min (after 08:18 UTC). Helius: 324,030 of 850,000 credits this month (collect 65,780,
seed 258,250; no seed run since Dec 19). GeckoTerminal: 0 errors. Tests: 52 passed (50 + 2 new).

**Found and fixed: 2TM8's trades were still being lost, and last night's retries couldn't save them (c432978).**
- The error reason logged since last night's fix names the cause: every Helius error in 24 h (396) was "Transaction
  version (1) is not supported by the requesting client".
- The collector asks for transactions up to version 0. That answer never changes, so each of 99 transactions was
  tried 4 times (about 300 wasted credits) and then given up.
- 2TM8 logged 205 swaps on Dec 21, 15 on Dec 22, 9 on Dec 23 and 4 on Dec 24. F3qp, BBzP and 2XFV came through.
- Now, when Helius answers that a transaction is a newer version, the collector asks again once with that version.
  Other errors are handled as before.
- It takes effect when the collector next restarts (it does so itself). Tests added; one failed before the change.
- Trades already lost (about 99 today, about 277 before) can't be recovered without a backfill run.
- This session can't reach Helius, so tomorrow's `state/last_run.json` will show whether the errors stop.

**NEEDS BRANDON.** Nothing new. The weekly wallet-search question of Dec 19 is still open.

## 2026-12-23 (Wed) — deep review: meme-research, the 7 wallets' first 4.5 days live

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hand-over, as normal; GitHub's hourly restarter
fired only 5 times, but the collector restarts itself). 101 `data:` commits in the last 24 h; largest gap 18.3 min
(after 10:03 UTC). Helius: 318,369 of 850,000 credits this month (collect 60,119, seed 258,250; no seed run since
Dec 19). GeckoTerminal: 0 errors. 125 coins tracked. Tests: 50 passed (47 + 3 new). No code changed since Dec 19.

**Found and fixed: the live tracker was losing most of 2TM8's trades (ba7d4ec).**
- `helius_errors` was 0 on every run until Dec 22 10:30 UTC. Since then 94 of 121 runs with new transactions had
  errors (301 in all). The coin checks had no gaps, so all of them came from reading the wallets' transactions.
- They follow one wallet: in the 90 runs where only 2TM8 had new transactions, 84 had errors (277) and 14 swaps came
  through. 2TM8 logged 208 swaps on Dec 21, then 12 on Dec 22 and 9 on Dec 23. F3qp's 69 swaps since 00:09 UTC
  came through with 0 errors.
- The cursor moved past each failed transaction, so those trades were gone for good. 2TM8 is the best of the 7 (+16.3
  SOL in the seed), so its live record from Dec 22 on is incomplete.
- Now a failed transaction is tried again on the next 3 runs, then given up and counted (`tx_failed`, `recovered`,
  `given_up`, `retry_waiting` in `state/last_run.json`). That's at most 60 extra calls a run, about 1 credit each.
- `helius_error_kinds` now records Helius's reason. The log never said why, and this session can't reach Helius.
- The ~277 trades already lost can't be recovered without a backfill run.
- Tests added; they failed before the change.

**The 7 wallets live, Dec 19 16:25 to Dec 24 04:15 UTC (1,085 swaps), counting open coins too.**
- 2TM8: 36 round trips, 20 wins, +11.55 SOL. 1 coin still open (0.49 SOL in, worth about 0.15 now). Incomplete since
  Dec 22 (above).
- F3qp: 81 round trips, 46 wins, +0.55 SOL. 26 open (3.92 SOL in): 15 we track are worth 1.48 SOL now, 11 we don't.
- 2XFV: 60 round trips, 32 wins, +0.46 SOL. Silent since Dec 21 15:48 UTC (its cursor hasn't moved, so no new
  transactions, not lost ones).
- Aowq: 1 coin, two trips. +4.8 SOL on Dec 21, then 13.8 SOL in and 2.9 out on Dec 22-23: -6.09 SOL in all.
- BBzP: 2 round trips, -0.19 SOL, 4 open (1.24 SOL in, 2 tracked worth 0.19).
- BfHX and 9aMR: no trades at all in 4.5 days.
- Only round trips were counted on Dec 19. With open coins valued (untracked ones at 0), the 7 together are about
  +2.5 SOL: 2TM8 +11.2, the other six -8.8.

**Also found, noted only:**
- 29 of 2TM8's swaps are SOL↔USDC: it parks money in dollars. The tracker and the seed score count USDC as a coin, so
  a trip to dollars and back counts as a "trade" that wins or loses with SOL's price.
- In the 4.5 days that was 1 open "position" (27.06 SOL in, 17.91 out), which I left out above. In the seed it adds
  at most one trade per wallet. Leaving stablecoins out of the score is a small scoring change, best done before the
  next seed run.

**NEEDS BRANDON.** The weekly wallet-search question of Dec 19 is still open. Holding off still looks right: in 4.5
days, 2 of the 7 wallets never traded, 1 went silent, and only 2TM8 made real money.

## 2026-12-22 (Tue) — health (deep review was options-bot)

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hourly hand-over, as normal). 99 `data:` commits
in the last 24 h; largest gap 17.0 min (after 03:33 UTC). Helius: 312,889 of 850,000 credits this month (collect
54,639, seed 258,250; no seed run since Dec 19). `state/last_run.json` (04:00 UTC): 0 Helius and 0 GeckoTerminal
errors, 128 coins tracked, 7 wallets followed. Tests: 47 passed. Nothing new needs Brandon (the weekly wallet-search
question of Dec 19 is still open).

## 2026-12-21 (Mon) — health (deep review was crypto-bot)

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hourly hand-over, as normal). 100 `data:` commits
in the last 24 h; largest gap 15.7 min (after 00:03 UTC). Helius: 307,906 of 850,000 credits this month (collect
49,656, seed 258,250; no seed run since Dec 19). `state/last_run.json` (04:15 UTC): 0 Helius and 0 GeckoTerminal
errors, 131 coins tracked, 7 wallets followed. Tests: 47 passed. Nothing new needs Brandon (the weekly wallet-search
question of Dec 19 is still open).

## 2026-12-20 (Sun) — health (deep review was crypto-bot, which changed most this week)

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hourly hand-over, as normal). 100 `data:` commits
in the last 24 h; largest gap 15.4 min (after 05:33 UTC). Helius: 302,654 of 850,000 credits this month (collect
44,404, seed 258,250; no seed run since Dec 19). `state/last_run.json` (04:15 UTC): 0 Helius and 0 GeckoTerminal
errors, 131 coins tracked, 7 wallets followed. Wallet swaps came in on 82 of the last 101 runs. Tests: 47 passed.
Nothing needs Brandon beyond last night's question (weekly wallet search: hold for a week, recommended).

## 2026-12-19 (Sat, night) — deep review: meme-research, the one-time wallet search graded

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hourly hand-over, as normal). 100 `data:` commits
in the last 24 h; largest gap 15.3 min (after 22:03 UTC). Helius: 297,028 of 850,000 credits this month (collect
38,778, seed 258,250). `state/last_run.json` (04:15 UTC): 0 Helius and 0 GeckoTerminal errors, 123 coins tracked,
7 wallets followed. Tests: 47 passed.

**The seed run (50484336926, 11:56-16:00 UTC), graded.**
- Credits: 75,278 (182,972 → 258,250 in the seed's file). Within the free plan.
- Real winners: 23 (29 real markets; 53 skipped as rugged or wash-traded, 3 as impossible pumps). **But 13 of the 23
  gave 0 early buyers** (Santa, TRD, BAWK, EARTH and 9 more), as did 10 of 16 on Dec 15. Only 10 winners gave anyone:
  155 early buyers in all. The log couldn't say why (page limit, failed reads, non-wallets or small buys).
- 155 early buyers → 9 machines on the quick screen → 120 read in depth → 54 people → **7 kept**. Most people failed
  by losing money (21 of 47: win rate under 45% and a loss).
- `unknown_exits` (coins bought, then neither seen sold nor still held), for the 7 kept: 0, 0, 0, 5 of 13, 9 of 79,
  55 of 197 and **82 of 199 (F3qp)**. Those stay out of the score, so a dumped or burned bag is a loss we can't see.
- Live, first 12 hours (16:25-04:07 UTC): 4 of the 7 traded, 297 swaps. Finished round trips: 2XFV 32 (24 wins,
  +3.3 SOL), 2TM8 11 (6 wins, +0.7), F3qp 17 (9 wins, +0.6). Too early to judge.

**The "trades in all 24 hours" bot rule, from `quietest_4h_share`: keep it as it is.**
- 15 wallets were called bots only for this rule. 12 of them would otherwise have qualified (more than the 7 kept).
- Their quietest 4 hours hold 3.2-10.6% of their swaps (median 7.3%). The 54 people: 0-6.7% (median 1.2%).
- A wallet that trades evenly reads as about 11% here, not 17% (10th percentile 8%; 300 simulations at 150-200
  transactions a day). Our 8 stretches don't watch every hour of the day equally. So the 15 have a daily dip but no
  real rest: in between.
- 8 of the 15 look alike: trades on 9-11 days, 210-282 coins, 100-190 swaps a day, wins 55-75%, best coin 4-11%.
  Two kept wallets fit the same pattern with 22-23 active hours (F3qp, 2XFV). Live, they bought 20 of the same 31
  coins in 12 hours, 2XFV usually 3-7 hours first. Loosening the rule would mostly add this group, so I didn't.

**Fixed (17a917a), no extra Helius calls, qualification unchanged.** Tests added; both failed before the change.
- The scores file now shows `unknown_cost_sol` and `pnl_sol_if_unknown_lost` (the result if every unknown exit was a
  total loss).
- Each winner's line in the seed log now counts its window transactions, page-limit hits, failed reads, non-wallets,
  non-buys and buys under 0.1 SOL. The next seed run will show why 13 winners gave nobody.

**Data quality.** "Dead" endings since the Dec 16 fix: no ending had an hour of $10k+ before it (Dec 19: 1,135
endings, 1 over $1k). 13 of 3,399 endings on Dec 17-19 (0.4%) came back: re-found later as new coins and tracked
again, 5 of them from the Dec 17 outage the Dec 16 fix covers. Small; noted only.

**Recurring schedule: my recommendation is not yet.** Watch a week of the 7 wallets' live trades (that costs only the
collector's credits). The next seed run's log will then show why most winners give no early buyers.

**NEEDS BRANDON.** Hold off on a weekly wallet search for a week while we watch how the 7 wallets really trade
(recommended), or start a weekly search now?

## 2026-12-19 (Sat, morning) — Brandon's answer on the wallet search

**Brandon:** "Favor a one-time research run using existing resources, provided it incurs no additional expense.
Evaluate the results before establishing a weekly schedule."

**Done.** It costs nothing extra: this repository is public, so its GitHub runs are free, and the seed uses
Helius's free plan (216,548 of the 850,000 guard used this month; a run takes about 45-125k). The seed-wallets
run was started by hand at 11:56 UTC (6:56 AM ET), run 50484336926, on main 5a1f193. It stops starting new wallets
after 290 minutes, so it should finish by about 17:00 UTC.

**For tonight's deep review (Sat):** grade the results before anyone sets up a schedule:
- how many real winners and early buyers it found, and how many people it kept;
- the `quietest_4h_share` column, to settle the "trades in all 24 hours" bot rule;
- `unknown_exits` for any kept wallet;
- the credits used.

No weekly schedule until then.

## 2026-12-18 (Fri) — health (deep review is Wed/Sat)

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hourly hand-over, as normal). 101 `data:` commits
in the last 24 h; largest gap 15.5 min (after 13:03 UTC). Helius: 216,548 of 850,000 credits used this month
(collect 33,576, seed 182,972). `state/last_run.json` (04:30 UTC): 0 Helius and 0 GeckoTerminal errors, 149 coins
tracked, 10 new.

**The wallet search is still stalled.** The last seed run is still Dec 15, and `state/wallets.json` holds no
wallets, so the collector has followed no wallets for 4 days. The `quietest_4h_share` column that should decide the
"trades in all 24 hours" bot rule needs a new seed run. The seed only starts by hand, and the nightly review may not
start workflows.

**Needs Brandon.** Still last night's question: start the "seed-wallets" run in GitHub Actions, or OK a weekly
schedule for it?

## 2026-12-17 (Thu) — health (deep review is Wed/Sat)

**Health.** No failed runs in 24 h (collect runs "cancelled" at the hourly hand-over, as normal). 100 `data:` commits
in the last 24 h; largest gap 18 min (after 16:00 UTC). Helius: 212,096 of 850,000 credits used this month (collect
29,124, seed 182,972). `state/last_run.json`: 0 Helius and 0 GeckoTerminal errors, 136 coins tracked.

**The wallet search is stalled.** The last seed run was Dec 15 (kept 0 wallets), so the collector has followed no
wallets for 3 days. The seed workflow only starts by hand (`workflow_dispatch`, no schedule). Last night's plan was to
decide the "trades in all 24 hours" bot rule from the new `quietest_4h_share` column on the next seed run. No run has
happened, so that can't be done. I tried to start one tonight; auto mode blocked it, as it did last night. A run costs
about 45-125k credits, well within what's left this month.

**NEEDS BRANDON.** The wallet search hasn't run since Dec 15 because it only starts by hand. Start the "seed-wallets"
run in GitHub Actions (or OK running it on a schedule, e.g. weekly)?

## 2026-12-16 (Wed) — deep review: meme-research

**Health.** No failed runs in 24 h (collect runs show "cancelled" at the hourly hand-over, as normal). 100 `data:`
commits in the last 24 h; largest gap 19 min (after 00:05 UTC). Helius: 207,408 of 850,000 credits used this month
(collect 24,436, seed 182,972). `state/last_run.json`: 0 errors, 126 coins tracked. Tests: 44 passed.

**Found and fixed: a failed GeckoTerminal call marked live coins "dead" (d8469e4).** At 00:30 and 00:45 UTC GeckoTerminal
calls failed (5 and 4 errors). Whole batches of 30 pools came back empty: 143 coins were snapshotted at 00:15, then 90,
then 56. A missing pool counted as "no volume", so 38 pools were ended as dead. Some had just traded $1.2M an hour
with $70k liquidity. Since Dec 7, 46 of 5,878 "dead" endings had a run with no data (8 on Dec 13, 38 tonight). 28 of
those coins last traded $100+ an hour, and 17 traded $10k+. This matters because "dead" is the outcome the coin study
measures. Now a pool whose call failed counts as no data. A pool left out of a reply that worked still counts as low.
Test added; it failed before the fix.

**Seed scoring, checked on the Dec 15 seed (69 scored, 20 people, 0 kept).**
- Last night's question: the 12-wallet group. Each wallet spent 0.9-3 SOL early and made about 30 swaps on 4-6 coins,
  with 0 finished trades and 3-5 coins that left the wallet unsold. Every transaction of theirs was read (119-328
  each), so those coins weren't sold in a stretch we skipped. That fits one operator moving tokens between his own wallets. They can't qualify (8+
  finished trades are needed), so the bot filter missing them costs nothing. No change.
- **The "trades in all 24 hours" bot rule may be throwing out the only good wallets.** It counts hours over the whole
  month, not per day, so someone whose trading hours shift from day to day can trip it. In this seed it was the only
  reason for 6 of the 49 bot calls. Three of those 6 would otherwise qualify, and they're the only 3 in the whole seed
  that would: 54-87 finished trades on 11-24 days, 51-57% wins, +0.87 to +2.37 SOL, typical hold 19-60 min, 0
  buy-and-sell within 2 s, 2-28% of buys sold within 60 s. This is the same kind of mistake as the old bot filter.
  The saved scores can't show whether they rest daily, so I haven't changed the rule. I added a diagnostic column,
  `quietest_4h_share` (share of swaps in the quietest 4 hours of the day: near 0 if someone sleeps at roughly the same
  time, about 0.17 around the clock). It decides nothing. The next seed run (started by hand) records it. I tried to
  start one tonight, and the nightly run wasn't allowed to. The next review decides the rule from that column.
- Coins that left the wallet unsold, for those 3 wallets: 11 of 81, 0 of 54, and 19 of 106 coins. The 19 belong
  to a wallet with 10,174 transactions in 30 days, of which only 800 were read, so unread stretches explain them.

**Also checked, no problem:** coins are tracked no longer than 48 h (the oldest now is 46.6 h). 2,433 new coins in 2
days, with holder stats on every one. Every snapshot run since Dec 15 is there (219 files).

**Needs Brandon.** Nothing.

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
