"""Daily event loop for the weekly emerging-tech strategy.

Timing (no look-ahead):
- Signals are computed from the last close of each week.
- Orders fill at the next trading day's open.
- Option exits (take profit, stop, 21 days to expiry) are flagged at a close and filled at the next open.
"""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import Params
from .options_model import bs_price, strike_for_delta
from .risk import AccountState, check_option_buy, check_stock_buy, entries_allowed
from .signals import compute_indicators, weekly_signal


@dataclass
class OptionPos:
    name: str
    kind: str
    strike: float
    expiry: pd.Timestamp
    contracts: int
    entry_mid: float
    entry_cost: float
    entry_date: pd.Timestamp
    reason_to_exit: str = ""


@dataclass
class StockPos:
    shares: float
    cost: float
    entry_date: pd.Timestamp


@dataclass
class Result:
    equity: pd.Series
    trades: pd.DataFrame
    blocked: pd.DataFrame
    params: Params
    weekly_log: list = field(default_factory=list)


def _week_ends(index):
    s = pd.Series(index, index=index)
    return set(s.groupby([index.isocalendar().year, index.isocalendar().week]).max())


def run_backtest(prices, p: Params = None, start="2018-01-01", end=None, regime_ticker="QQQ"):
    p = p or Params()
    ind = compute_indicators(prices, p, regime_ticker)
    opens = prices["open"][ind.close.columns].ffill()
    closes = ind.close.ffill()
    dates = closes.index[(closes.index >= pd.Timestamp(start))]
    if end:
        dates = dates[dates <= pd.Timestamp(end)]
    week_ends = _week_ends(closes.index)

    cash = p.start_cash
    stocks: dict[str, StockPos] = {}
    options: list[OptionPos] = []
    trades, blocked, equity_hist = [], [], {}
    pending = None           # signal to execute at next open
    peak = p.start_cash
    last_week_equity = p.start_cash
    paused = 0
    prev_signal_date = None

    def iv(name, date):
        rv = ind.realized_vol.at[date, name]
        if not np.isfinite(rv):
            rv = 0.6
        return max(p.iv_floor, rv * p.iv_markup)

    def opt_mid(o, spot, date, vol):
        t = max(0.0, (o.expiry - date).days / 365.0)
        return bs_price(spot, o.strike, t, vol, p.risk_free, o.kind)

    def mark(date, price_frame, vol_date):
        stock_val = {n: s.shares * price_frame.at[date, n] for n, s in stocks.items()}
        prem = sum(opt_mid(o, price_frame.at[date, o.name], date, iv(o.name, vol_date)) * 100 * o.contracts
                   for o in options)
        return stock_val, prem

    for i, d in enumerate(dates):
        prev_close_date = closes.index[closes.index.get_loc(d) - 1]

        # ---- 1. Fills at the open -------------------------------------------------
        # Option exits flagged at the previous close
        for o in [o for o in options if o.reason_to_exit]:
            mid = opt_mid(o, opens.at[d, o.name], d, iv(o.name, prev_close_date))
            proceeds = mid * (1 - p.option_half_spread) * 100 * o.contracts - p.option_fee_per_contract * o.contracts
            cash += proceeds
            trades.append(dict(leg=o.kind, name=o.name, entry_date=o.entry_date, exit_date=d,
                               pnl=proceeds - o.entry_cost, ret=proceeds / o.entry_cost - 1, reason=o.reason_to_exit))
            options.remove(o)

        if pending is not None:
            sig, allowed, why = pending
            pending = None
            # Core exits
            for name in list(stocks):
                if (name not in sig.core_keep or name in sig.below_trend
                        or (p.regime_exit and not sig.regime_on)):
                    s = stocks.pop(name)
                    px = opens.at[d, name] * (1 - p.stock_slippage)
                    cash += s.shares * px
                    trades.append(dict(leg="shares", name=name, entry_date=s.entry_date, exit_date=d,
                                       pnl=s.shares * px - s.cost, ret=s.shares * px / s.cost - 1, reason="rule exit"))
            stock_val, prem = mark(d, opens, prev_close_date)
            equity = cash + sum(stock_val.values()) + prem
            acct = AccountState(equity, cash, peak, last_week_equity, prem, stock_val)
            orders = 0

            def block(name, leg, reason):
                blocked.append(dict(date=d, name=name, leg=leg, reason=reason))

            entries = ([("shares", n) for n in sig.core_buy if n not in stocks]
                       + ([("call", n) for n in sig.call_entries] if p.enable_calls else [])
                       + ([("put", n) for n in sig.put_entries] if p.enable_puts else []))
            for leg, name in entries:
                if not allowed:
                    block(name, leg, why)
                    continue
                if orders >= p.max_orders_per_week:
                    block(name, leg, "weekly order limit")
                    continue
                spot = opens.at[d, name]
                if leg == "shares":
                    weight = min(p.core_max_alloc / p.core_top_n, p.max_single_position)
                    if p.sizing == "inverse_vol":
                        rv = ind.realized_vol.at[prev_close_date, name]
                        if np.isfinite(rv) and rv > 0:
                            weight = min(weight, p.base_weight * p.ref_vol / rv)
                    value = equity * weight
                    ok, reason = check_stock_buy(acct, name, value, p)
                    if not ok:
                        block(name, leg, reason)
                        continue
                    px = spot * (1 + p.stock_slippage)
                    stocks[name] = StockPos(value / px, value, d)
                    cash -= value
                else:
                    if any(o.name == name and o.kind == leg for o in options):
                        continue
                    vol = iv(name, prev_close_date)
                    dte_days = p.call_dte if leg == "call" else p.option_dte
                    t = dte_days / 365.0
                    delta = p.call_delta if leg == "call" else p.put_delta
                    strike = strike_for_delta(spot, t, vol, p.risk_free, delta, leg)
                    mid = bs_price(spot, strike, t, vol, p.risk_free, leg)
                    per_contract = mid * (1 + p.option_half_spread) * 100 + p.option_fee_per_contract
                    budget = equity * (p.call_premium_pct if leg == "call" else p.put_premium_pct)
                    n = int(budget // per_contract)
                    if n < 1 or mid <= 0.01:
                        block(name, leg, "account too small for one contract")
                        continue
                    cost = n * per_contract
                    ok, reason = check_option_buy(acct, cost, p)
                    if not ok:
                        block(name, leg, reason)
                        continue
                    options.append(OptionPos(name, leg, strike, d + pd.Timedelta(days=dte_days), n, mid, cost, d))
                    cash -= cost
                    acct.premium_held += cost
                acct.cash = cash
                acct.position_values = {k: v.shares * opens.at[d, k] for k, v in stocks.items()}
                orders += 1

        # ---- 2. Mark at the close ---------------------------------------------------
        stock_val, prem = mark(d, closes, d)
        equity = cash + sum(stock_val.values()) + prem
        equity_hist[d] = equity
        peak = max(peak, equity)

        for o in options:
            mid = opt_mid(o, closes.at[d, o.name], d, iv(o.name, d))
            change = mid / o.entry_mid - 1
            dte = (o.expiry - d).days
            if change >= p.take_profit:
                o.reason_to_exit = "take profit"
            elif change <= p.stop_loss:
                o.reason_to_exit = "stop loss"
            elif dte <= (p.call_exit_dte if o.kind == "call" else p.exit_dte):
                o.reason_to_exit = "time exit"

        # ---- 3. Weekly signal at the week's last close --------------------------------
        if d in week_ends and i < len(dates) - 1:
            if paused > 0:
                paused -= 1
                if paused == 0:
                    peak = equity  # restart after review
            acct = AccountState(equity, cash, peak, last_week_equity, prem, stock_val, paused)
            allowed, why = entries_allowed(acct, p)
            if not allowed and why == "drawdown limit hit":
                paused = p.pause_weeks
            sig = weekly_signal(ind, d, prev_signal_date, p)
            if p.call_exit_on_rule:
                for o in options:
                    if o.kind == "call" and not o.reason_to_exit and (
                            o.name not in sig.core_keep or o.name in sig.below_trend
                            or (p.regime_exit and not sig.regime_on)):
                        o.reason_to_exit = "rule exit"
            pending = (sig, allowed, why)
            last_week_equity = equity
            prev_signal_date = d

    eq = pd.Series(equity_hist, name="equity")
    return Result(eq, pd.DataFrame(trades), pd.DataFrame(blocked), p)
