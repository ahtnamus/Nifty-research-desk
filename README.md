# Nifty research desk (paper trading only)

A QA-first desk for testing simple Nifty option-buying rules before any real money is involved.
Nothing here places orders. All trades are paper trades with approximate fills.

## What is here

| Path | Purpose |
|---|---|
| `playbook/v0.1.md` | The rules under test, fixed before looking at results |
| `trials.md` | Register of every rule variant tested (needed to correct for multiple testing) |
| `agent/AGENT.md` | Procedure the hourly scheduled agent follows during market hours |
| `data/nifty_daily.csv` | Daily Nifty OHLC, appended once per day by the agent |
| `logs/` | Intraday checks, signals, paper trades, run log |
| `scripts/desk.py` | SMA20 trend, trigger check, model option prices |
| `tests/` | `pytest -q` — no-look-ahead, trigger rules, put-call parity, spread loss bounds, risk limit |

## Ground rules
1. Paper only. No broker order access anywhere in this repo or the agent.
2. Rules change only by a new playbook version and a new row in `trials.md`.
3. Judge results only after enough trades (see pass criteria in the playbook). Early wins are noise.
4. Prices come from web sources and may be delayed; fills priced by the model are marked `model`.
