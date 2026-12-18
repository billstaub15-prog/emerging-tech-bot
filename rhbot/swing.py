"""Short-term (1-5 day) strategies on daily bars for a small cash account.

Signals use the close; entries and exits fill at the next open. Up to `slots` positions at once,
each sized at equity / slots. Sale proceeds settle the next trading day (cash account, T+1).
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class SwingParams:
    kind: str = "dip"           # "dip" (RSI(2) pullback in an uptrend) or "breakout" (20-day high on heavy volume)
    slots: int = 3
    slippage: float = 0.001     # 0.1% each way
    qqq_filter: bool = True     # only enter when QQQ is above its 200-day average
    rsi_entry: float = 10.0
    max_hold: int = 5
    stop: float = -0.05         # breakout stop, from entry
    min_avg_volume: float = 2_000_000
    start_cash: float = 300.0


def rsi(close, n=2):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def signals(prices, p: SwingParams, regime="QQQ"):
    c, v = prices["close"], prices["volume"]
    names = [x for x in c.columns if x != regime]
    cl, vol = c[names], v[names]
    avgv = vol.rolling(20).mean()
    ok = (avgv >= p.min_avg_volume) & (cl.notna().cumsum() > 200)
    if p.qqq_filter:
        q = c[regime]
        ok = ok & (q > q.rolling(200).mean()).values[:, None]
    if p.kind == "dip":
        r = rsi(cl)
        entry = ok & (cl > cl.rolling(200).mean()) & (r < p.rsi_entry)
        score = -r                                 # most oversold first
        exit_sig = cl > cl.rolling(5).mean()
    else:
        entry = ok & (cl >= cl.rolling(20).max()) & (vol > 1.5 * avgv) & (cl > cl.rolling(50).mean())
        score = vol / avgv
        exit_sig = cl < cl.rolling(10).mean()
    return entry, score, exit_sig


def run_swing(prices, p: SwingParams, start="2018-01-01", regime="QQQ"):
    entry, score, exit_sig = signals(prices, p, regime)
    o = prices["open"][entry.columns].ffill()
    c = prices["close"][entry.columns].ffill()
    dates = c.index[c.index >= pd.Timestamp(start)]
    cash, unsettled = p.start_cash, 0.0
    pos = {}       # name -> dict(shares, cost, entry_date, days, entry_px)
    trades, eq = [], {}
    pend_exit, pend_entry = set(), []
    for d in dates:
        # settle yesterday's sales
        cash += unsettled
        unsettled = 0.0
        # fills at the open
        for n in list(pend_exit):
            if n in pos:
                s = pos.pop(n)
                px = o.at[d, n] * (1 - p.slippage)
                unsettled += s["shares"] * px
                trades.append(dict(name=n, entry=s["entry_date"], exit=d, days=s["days"],
                                   ret=px / s["entry_px"] - 1, pnl=s["shares"] * px - s["cost"]))
        pend_exit = set()
        equity_open = cash + unsettled + sum(s["shares"] * o.at[d, n] for n, s in pos.items())
        for n in pend_entry:
            if len(pos) >= p.slots or n in pos:
                continue
            size = min(cash, equity_open / p.slots)
            if size < 1:
                break
            px = o.at[d, n] * (1 + p.slippage)
            pos[n] = dict(shares=size / px, cost=size, entry_date=d, days=0, entry_px=px)
            cash -= size
        pend_entry = []
        # close: mark, then decide tomorrow's exits and entries
        eq[d] = cash + unsettled + sum(s["shares"] * c.at[d, n] for n, s in pos.items())
        for n, s in pos.items():
            s["days"] += 1
            stop_hit = p.kind == "breakout" and c.at[d, n] / s["entry_px"] - 1 <= p.stop
            if bool(exit_sig.at[d, n]) or s["days"] >= p.max_hold or stop_hit:
                pend_exit.add(n)
        free = p.slots - len(pos) + len(pend_exit)
        if free > 0:
            cand = score.loc[d][entry.loc[d].fillna(False)].drop(list(pos), errors="ignore").sort_values(ascending=False)
            pend_entry = list(cand.index[:free])
    return pd.Series(eq), pd.DataFrame(trades)
