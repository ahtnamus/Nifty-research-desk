"""Nifty research desk helpers for playbook v0.1 / v0.1i (paper trading only).

Usage:
  python scripts/desk.py status                 # trend, SMA20, prior high/low for today
  python scripts/desk.py check --spot 25420     # intraday trigger check (v0.1i)
  python scripts/desk.py price --spot 25420 --strike 25400 --kind call --days 7 --iv 13.2
"""
import argparse, csv, json, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DAILY = ROOT / "data" / "nifty_daily.csv"
SMA_N = 20
LOT = 65
CAPITAL = 300_000
MAX_RISK_PCT = 0.02


def load_daily(path=DAILY):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("open", "high", "low", "close"):
            r[k] = float(r[k])
    rows.sort(key=lambda r: r["date"])
    return rows


def sma(values, n=SMA_N):
    if len(values) < n:
        raise ValueError(f"need {n} closes, have {len(values)}")
    return sum(values[-n:]) / n


def status(rows):
    """Levels for the next session, using only completed days (no look-ahead)."""
    closes = [r["close"] for r in rows]
    prev = rows[-1]
    s = sma(closes)
    trend = "bull" if prev["close"] > s else "bear" if prev["close"] < s else "flat"
    return {
        "as_of_close": prev["date"],
        "prev_close": prev["close"],
        "sma20": round(s, 2),
        "trend": trend,
        "prev_high": prev["high"],
        "prev_low": prev["low"],
    }


def check(rows, spot):
    st = status(rows)
    signal = None
    if st["trend"] == "bull" and spot > st["prev_high"]:
        signal = "CALL"
    elif st["trend"] == "bear" and spot < st["prev_low"]:
        signal = "PUT"
    return {**st, "spot": spot, "signal": signal}


def _ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def black76(fwd, strike, days, iv_pct, kind):
    """Model premium (index points). Used only when a live quote is unavailable; log as 'model'."""
    t = max(days, 0.01) / 365
    v = iv_pct / 100
    d1 = (math.log(fwd / strike) + 0.5 * v * v * t) / (v * math.sqrt(t))
    d2 = d1 - v * math.sqrt(t)
    if kind == "call":
        return fwd * _ncdf(d1) - strike * _ncdf(d2)
    return strike * _ncdf(-d2) - fwd * _ncdf(-d1)


def atm(spot, step=50):
    return int(round(spot / step) * step)


def risk_ok(max_loss_rupees):
    return max_loss_rupees <= CAPITAL * MAX_RISK_PCT


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    c = sub.add_parser("check"); c.add_argument("--spot", type=float, required=True)
    q = sub.add_parser("price")
    for a in ("--spot", "--strike", "--days", "--iv"):
        q.add_argument(a, type=float, required=True)
    q.add_argument("--kind", choices=["call", "put"], required=True)
    q.add_argument("--carry", type=float, default=6.0, help="annual % for forward")
    a = p.parse_args(argv)
    rows = load_daily()
    if a.cmd == "status":
        out = status(rows)
    elif a.cmd == "check":
        out = check(rows, a.spot)
    else:
        fwd = a.spot * math.exp(a.carry / 100 * a.days / 365)
        prem = black76(fwd, a.strike, a.days, a.iv, a.kind)
        out = {"model_premium": round(prem, 1), "per_lot_rupees": round(prem * LOT)}
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
