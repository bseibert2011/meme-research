# Meme Research Collector Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Collect unbiased Solana meme-coin snapshots and top-wallet trades every 15 minutes on GitHub Actions.

**Architecture:** Small Python package `collector/` with one module per responsibility; `run.py` runs coins then wallets and the workflow commits data. State lives in `state/*.json`, data in `data/**.csv.gz`.

**Tech Stack:** Python 3.11, requests, solders (on-curve check), pytest. GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-06-meme-research-design.md`

**Execution:** Native (chosen by Claude; Brandon delegates technical calls).

## Global Constraints
- GeckoTerminal: <= 25 calls/min (sleep >= 2.4s between calls), base `https://api.geckoterminal.com/api/v2`.
- Helius: <= 8 req/s, stop at 850,000 estimated credits per calendar month.
- Traction bar: liquidity >= 5000 USD and 1h volume >= 5000 USD; pool age < 24h at first sight.
- Track until 48h after first sight, or dead = 1h volume < 100 USD on 2 consecutive runs.
- Top wallets kept: 50.
- One run must finish in < 12 minutes.

## Review Focus
- API returns 429 / 5xx / timeout: retry with backoff, then skip that call; the run still commits what it has.
- Missing/null numeric fields from GeckoTerminal: stored as empty, never crash.
- Helius key absent: coin tracker still runs; holder fields empty; wallet step skipped.
- Transaction that isn't a swap (transfer, failed tx, multi-token route): ignored, not logged as a trade.
- Two runs overlapping / push conflict: workflow concurrency group + pull --rebase retry.

---

### Task 1: Storage + GeckoTerminal client
**Files:** `collector/storage.py`, `collector/gecko.py`, `tests/test_gecko.py`
**Produces:** `load_state(name, default)`, `save_state(name, obj)`, `write_rows(path, rows)` (gz CSV);
`Gecko.get(path, params) -> dict|None`; `pool_row(pool: dict) -> dict` flattening attributes.
- [ ] Test `test_pool_row_flattens_windows`: m5/h1/h24 volume, buys, sells, buyers, sellers, price change, reserve, mint from `relationships.base_token.data.id` ("solana_<mint>"), dex id.
- [ ] Test `test_pool_row_handles_nulls`: null volume -> "".
- [ ] Implement; run pytest; commit.

### Task 2: Coin tracker
**Files:** `collector/coins.py`, `tests/test_coins.py`
**Consumes:** Task 1, Task 3's `holder_stats`, `mint_info`.
**Produces:** `passes_traction(row, now) -> bool`, `update_death(entry, row) -> bool`, `run_coins(gecko, helius, now) -> dict summary`.
- [ ] Tests: traction bar thresholds and age < 24h; dead after 2 low runs; reset on recovery; stop tracking after 48h.
- [ ] Implement; commit.

### Task 3: Helius client + holders
**Files:** `collector/helius.py`, `tests/test_helius.py`
**Produces:** `Helius.call(method, params) -> result|None` with credit counting; `holder_stats(helius, mint) -> dict` (top1/top10 share excluding off-curve owners); `mint_info(helius, mint) -> dict`.
- [ ] Test `test_top10_excludes_off_curve_owners` with fake responses.
- [ ] Test `test_credit_guard_blocks_over_limit`.
- [ ] Implement; commit.

### Task 4: Swap parser + wallet tracker + seeding
**Files:** `collector/swaps.py`, `collector/wallets.py`, `collector/seed.py`, `tests/test_swaps.py`
**Produces:** `parse_swap(tx, wallet) -> dict|None`; `run_wallets(helius, now)`; `seed_main()`.
- [ ] Tests: SOL->token buy, token->SOL sell, WSOL counted as SOL, failed tx -> None, plain transfer -> None.
- [ ] Implement; commit.

### Task 5: Entry point + workflows, verify live
**Files:** `run.py`, `.github/workflows/collect.yml`, `.github/workflows/seed.yml`, `requirements.txt`
- [ ] Push, trigger `collect` via workflow_dispatch, read logs, confirm data files committed with sane values.
- [ ] After key is added: trigger `seed`, confirm `state/wallets.json` has wallets; next collect logs wallet trades.
