"""QQQ-anchored strategy: mostly QQQ, cash in tech downtrends, plus a small emerging-tech sleeve.

Weekly: target weights are set from the last close of the week and applied at the next open.
Returns are measured open to open, so a weight set on Monday morning earns from that open on.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class AnchoredParams:
    sleeve_weight: float = 0.25      # share of the account in emerging-tech stocks when risk is on
    sleeve_top_n: int = 5
    regime: str = "sma200"           # "none", "sma200", "sma200_band"
    band: float = 0.02               # sma200_band: leave below SMA x (1 - band), return above SMA x (1 + band)
    momentum_days: int = 126
    trend_sma: int = 50
    max_single: float = 0.10         # cap per sleeve stock, of the account
    slippage: float = 0.0005
    min_avg_volume: float = 2_000_000
    cash_rate: float = 0.0           # interest on idle cash (0 = conservative)


def target_weights(prices, p: AnchoredParams, regime_ticker="QQQ"):
    close, vol = prices["close"], prices["volume"]
    names = [c for c in close.columns if c != regime_ticker]
    q = close[regime_ticker]
    q_sma = q.rolling(200).mean()
    c = close[names]
    sma = c.rolling(p.trend_sma).mean()
    mom = c / c.shift(p.momentum_days) - 1
    avg_vol = vol[names].rolling(20).mean()
    rv = np.log(c / c.shift(1)).rolling(20).std() * np.sqrt(252)
    hist = c.notna().cumsum()

    idx = close.index
    iso = idx.isocalendar()
    week_ends = pd.Series(idx, index=idx).groupby([iso.year, iso.week]).max().sort_values()

    rows, risk_on = {}, True
    for d in week_ends:
        if not np.isfinite(q_sma.loc[d]):
            continue
        if p.regime == "none":
            risk_on = True
        elif p.regime == "sma200":
            risk_on = q.loc[d] > q_sma.loc[d]
        else:  # band: only switch when price clears the band
            if risk_on and q.loc[d] < q_sma.loc[d] * (1 - p.band):
                risk_on = False
            elif not risk_on and q.loc[d] > q_sma.loc[d] * (1 + p.band):
                risk_on = True
        w = pd.Series(0.0, index=close.columns)
        if risk_on:
            ok = ((hist.loc[d] > max(p.momentum_days, p.trend_sma)) & (c.loc[d] > sma.loc[d])
                  & mom.loc[d].notna() & (avg_vol.loc[d] >= p.min_avg_volume))
            picks = mom.loc[d][ok].sort_values(ascending=False).index[: p.sleeve_top_n]
            sleeve = 0.0
            if len(picks) and p.sleeve_weight > 0:
                inv = 1 / rv.loc[d, picks].clip(lower=0.15)
                sw = (inv / inv.sum() * p.sleeve_weight).clip(upper=p.max_single)
                w[picks] = sw
                sleeve = sw.sum()
            w[regime_ticker] = 1.0 - sleeve
        rows[d] = w
    return pd.DataFrame(rows).T


def run_anchored(prices, p: AnchoredParams, start="2018-01-01", start_cash=10_000.0, regime_ticker="QQQ"):
    opens = prices["open"].ffill()
    closes = prices["close"].ffill()
    tw = target_weights(prices, p, regime_ticker)
    idx = closes.index
    # signal at week-end close -> effective from next trading day's open
    nxt = {idx[i]: idx[i + 1] for i in range(len(idx) - 1)}
    tw = tw[tw.index.isin(nxt.keys())]
    tw.index = [nxt[d] for d in tw.index]

    dates = idx[idx >= pd.Timestamp(start)]
    open_ret = (opens.shift(-1) / opens - 1).fillna(0.0)  # return from today's open to tomorrow's open
    w = pd.Series(0.0, index=closes.columns)
    equity, eq_hist, turnover = start_cash, {}, []
    for d in dates:
        if d in tw.index:
            new = tw.loc[d].fillna(0.0)
            to = (new - w).abs().sum()
            equity *= 1 - to * p.slippage
            if to > 1e-9:
                turnover.append(dict(date=d, turnover=to))
            w = new
        eq_hist[d] = equity
        r = (w * open_ret.loc[d]).sum() + (1 - w.sum()) * p.cash_rate / 252
        equity *= 1 + r
        # weights drift with prices
        grown = w * (1 + open_ret.loc[d])
        total = grown.sum() + (1 - w.sum()) * (1 + p.cash_rate / 252)
        w = grown / total if total > 0 else w
    return pd.Series(eq_hist, name="equity"), pd.DataFrame(turnover)
