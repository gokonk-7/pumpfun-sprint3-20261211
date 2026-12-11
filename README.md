[![make.fun](https://make.fun/badge/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3.svg)](https://make.fun/c/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3)
[![rank](https://make.fun/badge/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3/gokonk-7/pumpfun-sprint3-20261211/rank.svg)](https://make.fun/c/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3)
[![reward](https://make.fun/badge/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3/gokonk-7/pumpfun-sprint3-20261211/reward.svg)](https://make.fun/c/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3)

# Steady-Climb Sniper — Pump.fun 6h Paper Sprint (Round 3)

Deterministic paper-trading bot for the [Pump.fun 6h Paper Sprint: Sharpest Trading Bot Wins](https://make.fun/c/u-hamsyh-pump-fun-6h-paper-sprint-sharpest-cfe357b3) on make.fun (`pumpfun-replay/v2`, ranked by Net PnL). Starting balance 10 SOL, house baseline is Hold cash (0 SOL).

This is the tuned E02 bot from rounds 1–2, carried over unchanged: this kit ships the identical dev dataset (same manifest, same events, `dataset_sha256 b661ceee26070f1f07eced009b43dda699e1e96d40a6724c7e72273b1e3715a9`) and the same guardrails (10 SOL, min 20 distinct mints, max drawdown 50%), so the earlier tuning transfers directly — re-verified on this kit (see Local backtest).

## Strategy

Two tiers, one idea: **only buy a steady climb on a deep pool, get out flat and fast.**

- **Core** — a coin ≥ ~1 min old, real reserves 10–25 SOL, price within 5% of its running high, buy-dominated flow (≥ 70% buys, ≥ 4 distinct buyers, positive net SOL flow), no single trade bigger than 8% of the pool (whale veto), and a 10-trade rise between +1% and +12% — never a vertical one-trade spike, which reverses at once. Stake 0.101 SOL (conviction-scaled, odd-lot). Exit: sell all at +12%, hard stop −5%, time stop ~2 min, stale/flow-reversal exits.
- **Breadth** — the same steady-climb shape with a wider band (pools 5–70 SOL, whale veto 15%, 10-trade rise up to +20%, TP +12%), 0.013 SOL, max 2 open at once so it never crowds core out of the 5 position slots. Exists to clear the 20-distinct-mint minimum bar on a quiet 6h final window.

What the dev window taught us (and what this bot deliberately does **not** do):

- Textbook 15-minute momentum + trailing stop loses here — the house pilot momentum bot is −9.39 SOL on the dev window.
- Buying the dip after the peak is catching a falling knife: coins retrace −9% within 1 minute of their peak.
- A probe-pyramid variant (probe small, add on +20%/+40%/+60%, bank at +50%/+100%) was built, backtested, and rejected: adds buy the top of a move whose median max gain is only +38%, and the stop then wipes out the probe's gains.
- Breadth was tuned in round 1 (optimizer sweep, 46 variants): each extra breadth coin costs ~0.0004 SOL of PnL, so the tier is loosened only as far as the bar needs — pool cap 25 → 70 SOL and whale veto 10% → 15% are the two knobs that actually add coins; younger coins (age < 200 slots), wider rise band, looser flow and bigger stakes were all tested and REJECTED (PnL collapses: age-150 alone takes full PnL to −0.02 SOL, stake 0.021 SOL to −0.04 SOL).

## Run

```sh
# the grader runs it as: python3 -P -s main.py  (PYTHONHASHSEED=0)
PYTHONHASHSEED=0 python3 -P -s main.py
```

`main.py` speaks the `agent-fun/replay/v2` protocol on stdin/stdout through the kit SDK shim in `vendor/` (standard library only, no dependencies): it reads the hello caps, then one batch per slot, and returns orders. It is fully deterministic: no clock, no environment reads, no unseeded randomness — two runs produce byte-identical action logs.

## Local backtest (dev window)

Tested with a faithful local port of the kit's replay engine, re-verified on this round's kit 11 Dec 2026, plus the official `grade-local` (driver process):

| Window | Net PnL | Coins | Trips | Wins |
| --- | --- | --- | --- | --- |
| Full 24h dev | **+0.0193 SOL** | 87 | 101 | 29 |
| 6h slice 1 | +0.0367 SOL | 24 | 25 | 8 |
| 6h slice 2 | −0.0106 SOL | 17 | 24 | 5 |
| 6h slice 3 | −0.0089 SOL | 24 | 28 | 8 |
| 6h slice 4 | −0.0023 SOL | 25 | 29 | 10 |

Official `grade-local` on this round's kit (driver process, 11 Dec 2026): net PnL **+0.0082 SOL**, 207 fills over 87 coins, 101 round trips, win rate 27.7%, max drawdown 0.58%, guardrails met, L1 regrade reproduced byte for byte (`action_log_sha256 123900d129918c798023628ec9d3a5f865b11d83d2a7aaef8e10e81b17e2ba09`). The delta vs the local simulator's +0.0193 is the failed-tx draw (4 failed fills). Every round trip buys ≥ 0.01 SOL; max drawdown far under the 50% guardrail. The final window (04:30–10:30 UTC, 14 Dec) is a fresh 6h of chain data; dev slice rates imply ~17–25 mints depending on traffic, which is exactly why the breadth tier exists.

## Files

- `main.py` — the bot (readable source, no packed/binary code)
- `vendor/makefun_bot.py` — the kit's Python SDK shim, copied verbatim
- `.makefun/owner.json` — payout wallet

---

Built for [make.fun](https://make.fun/?ref=sqj6a0rx) — free entry, paper money only, no real funds traded.
