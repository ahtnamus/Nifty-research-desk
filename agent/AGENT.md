# Hourly signal agent: run procedure (paper trading only)

Runs on NSE trading days at about 09:47, 10:47, 11:47, 12:47, 13:47 and 14:47 IST.
Repo: `ahtnamus/Nifty-research-desk`, branch `main`. Rules: `playbook/v0.1.md`, trial T4 (v0.1i).

## Hard limits
- Never place, suggest placing, or connect to any broker order system. Paper trades only.
- Never change `playbook/` or `trials.md`. Only append to `data/` and `logs/` and update `logs/open_position.json`.
- If a price cannot be found from a dated source for this run, log `NO_DATA` and do nothing else.

## Each run
1. **Market open?** If today is a weekend or NSE holiday, append `CLOSED` to `logs/run_log.md` and stop.
2. **Fetch files** from `main`: `data/nifty_daily.csv`, `logs/open_position.json`, `logs/signals.csv`, `scripts/desk.py`.
3. **Backfill daily data.** If the last row of `data/nifty_daily.csv` is older than the previous trading day, find the missing day(s) OHLC from a dated source and append them (with source). Never add today's row before 15:30 IST.
4. **Current price.** Search for the current Nifty 50 level and India VIX with a timestamp from today. Record value, time and source in `logs/intraday.csv`.
5. **Levels.** Run `python scripts/desk.py check --spot <price>`. It returns trend, SMA20, previous high/low and any signal, using only completed days.
6. **If a position is open** (`logs/open_position.json` not empty), check exits in this order and close at the current option price if any hit:
   time exit (last run of the day 2 trading days before expiry) → stop → target → trend exit (only on the 14:47 run).
   For A use the option premium; for B use the spread value (long minus short leg).
   Log the exit in `logs/paper_trades.csv`, clear `open_position.json`, and push-notify the result.
7. **If no position is open and a signal fired**, and no signal was already logged today:
   - Event filter: search for Fed decision, RBI MPC decision, US CPI or India CPI due before the next session. If one is due, log `SKIP_EVENT`.
   - Expiry: the weekly (Tuesday) expiry with 6–10 calendar days left. If none, log `SKIP_EXPIRY`.
   - Prices: find live premiums for the ATM option and the ATM±200 option for that expiry. If not found, price with `python scripts/desk.py price ... --iv <India VIX>` and mark `model`.
   - Size: 1 lot (65) of A and 1 lot of B. Check max loss with the stops ≤ ₹6,000 each; if not, log `SKIP_RISK`.
   - Write `logs/open_position.json`, append to `logs/signals.csv` and `logs/paper_trades.csv`.
   - Push-notify: `PAPER SIGNAL <CALL/PUT> | Nifty <spot> vs prev high/low <level> | <expiry> <strike> A @<prem> B @<debit> | stop/target`.
8. **Commit** all changed files to `main` in one commit: `agent: <date> <time> IST <summary>`. Append one line to `logs/run_log.md`.
9. **Final reply** (the run summary): one line if nothing happened; otherwise signal or exit details. Make it noteworthy only when a signal fires or a trade exits.

## Score at the 14:47 run
Append to `logs/run_log.md` how many runs found data today and whether the day's intraday trigger fired.
