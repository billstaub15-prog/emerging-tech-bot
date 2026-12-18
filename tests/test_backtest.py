"""Smoke tests on synthetic prices (no network needed)."""
import math

import numpy as np
import pandas as pd

from rhbot.backtest import run_backtest
from rhbot.config import Params
from rhbot.options_model import bs_price, strike_for_delta
from rhbot.risk import AccountState, check_option_buy, entries_allowed


def synthetic_prices(seed=0, names=("AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG", "HHH")):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2016-01-01", "2024-12-31")
    cols = list(names) + ["QQQ"]
    drift = rng.normal(0.0004, 0.0005, len(cols))
    rets = rng.normal(drift, 0.025, (len(idx), len(cols)))
    close = pd.DataFrame(100 * np.exp(np.cumsum(rets, axis=0)), idx, cols)
    opens = close.shift(1).fillna(close) * (1 + rng.normal(0, 0.003, close.shape))
    vol = pd.DataFrame(5e6, idx, cols)
    return {"open": opens, "close": close, "volume": vol}


def test_bs_put_call_parity():
    s, k, t, v, r = 100, 105, 0.2, 0.5, 0.04
    c, p = bs_price(s, k, t, v, r, "call"), bs_price(s, k, t, v, r, "put")
    assert math.isclose(c - p, s - k * math.exp(-r * t), rel_tol=1e-9)


def test_strike_for_delta_direction():
    call_k = strike_for_delta(100, 0.15, 0.5, 0.04, 0.60, "call")
    put_k = strike_for_delta(100, 0.15, 0.5, 0.04, -0.50, "put")
    assert call_k < 100 and 95 <= put_k <= 110


def test_risk_limits():
    p = Params()
    acct = AccountState(10_000, 3_000, 10_000, 10_000, 0, {})
    assert not check_option_buy(acct, 600, p)[0]         # would leave < 25% cash
    acct = AccountState(8_000, 5_000, 10_000, 10_000, 0, {})
    assert entries_allowed(acct, p) == (False, "drawdown limit hit")


def test_backtest_runs_and_respects_limits():
    prices = synthetic_prices()
    res = run_backtest(prices, Params(), start="2017-06-01")
    assert len(res.equity) > 1000 and res.equity.notna().all() and (res.equity > 0).all()
    assert not res.trades.empty
    assert set(res.trades.leg) <= {"shares", "call", "put"}
    opt = res.trades[res.trades.leg != "shares"]
    if not opt.empty:
        assert (opt.ret >= -1.0).all()   # bought options can't lose more than premium
