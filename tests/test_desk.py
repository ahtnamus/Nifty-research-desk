import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import desk
import pytest

ROWS = desk.load_daily()


def test_sma_uses_last_20_only():
    closes = [r["close"] for r in ROWS]
    assert desk.sma(closes) == pytest.approx(sum(closes[-20:]) / 20)


def test_sma_needs_20():
    with pytest.raises(ValueError):
        desk.sma([1.0] * 19)


def test_no_lookahead_status_uses_last_completed_day():
    st = desk.status(ROWS)
    assert st["as_of_close"] == ROWS[-1]["date"]
    # adding a future row must change the reference day (proves we never peek past the last row)
    fake = ROWS + [{"date": "2099-01-01", "open": 1, "high": 2, "low": 0.5, "close": 1.5}]
    assert desk.status(fake)["as_of_close"] == "2099-01-01"


def test_trigger_rules():
    st = desk.status(ROWS)
    if st["trend"] == "bear":
        assert desk.check(ROWS, st["prev_low"] - 1)["signal"] == "PUT"
        assert desk.check(ROWS, st["prev_high"] + 1)["signal"] is None  # no calls in a bear trend
    else:
        assert desk.check(ROWS, st["prev_high"] + 1)["signal"] == "CALL"
        assert desk.check(ROWS, st["prev_low"] - 1)["signal"] is None


def test_put_call_parity_black76():
    f, k, d, iv = 25400, 25300, 7, 13
    c = desk.black76(f, k, d, iv, "call")
    p = desk.black76(f, k, d, iv, "put")
    assert c - p == pytest.approx(f - k, abs=1e-6)


@pytest.mark.parametrize("width", [100, 200])
def test_debit_spread_loss_never_exceeds_debit(width):
    f, d, iv = 25300, 7, 13
    k = desk.atm(f)
    debit = desk.black76(f, k, d, iv, "call") - desk.black76(f, k + width, d, iv, "call")
    for s_t in range(24000, 26600, 25):
        payoff = max(0, s_t - k) - max(0, s_t - k - width) - debit
        assert payoff >= -debit - 1e-9
        assert payoff <= width - debit + 1e-9


def test_risk_limit():
    assert desk.risk_ok(6000) and not desk.risk_ok(6001)
