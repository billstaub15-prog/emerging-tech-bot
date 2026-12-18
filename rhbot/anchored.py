"""QQQ-anchored strategy: mostly QQQ, cash in tech downtrends, plus a small emerging-tech sleeve.

Weekly: target weights are set from the last close of the week and applied at the next open.
Returns are measured open to open, so a weight set on Monday morning earns from that open on.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .options_model import bs_price, strike_for_delta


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
    rebalance: str = "weekly"        # "weekly" or "daily"


@dataclass
class OverlayParams:
    """Options on the QQQ holding. Sized fractionally to the QQQ position (see README for real minimums)."""
    covered_calls: bool = False
    cc_delta: float = 0.25
    cc_dte: int = 30
    protective_puts: bool = False
    put_otm: float = 0.10            # strike 10% below spot
    put_dte: int = 60
    put_roll_dte: int = 30
    put_coverage: float = 1.0        # share of the QQQ position insured
    iv_markup: float = 1.15          # implied vol = 20-day realized vol x markup
    iv_floor: float = 0.12
    call_skew: float = 0.95          # out-of-the-money calls price a little below at-the-money vol
    put_skew: float = 1.25           # out-of-the-money puts price well above it
    half_spread: float = 0.03        # pay 3% of premium each way
    rate: float = 0.04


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
    if p.rebalance == "daily":
        week_ends = pd.Series(idx, index=idx)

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


def run_anchored(prices, p: AnchoredParams, start="2018-01-01", start_cash=10_000.0, regime_ticker="QQQ",
                 ov: OverlayParams = None):
    ov = ov or OverlayParams()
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
    q_close = closes[regime_ticker]
    q_rv = np.log(q_close / q_close.shift(1)).rolling(20).std() * np.sqrt(252)
    w = pd.Series(0.0, index=closes.columns)
    equity, eq_hist, turnover = start_cash, {}, []
    book, last_mark, opt_log = [], 0.0, []   # book: dicts kind, strike, expiry, qty (shares; <0 = short)
    prev = None

    def iv_for(kind, vol_date):
        rv = q_rv.get(vol_date, np.nan)
        base = max(ov.iv_floor, (rv if np.isfinite(rv) else 0.2) * ov.iv_markup)
        return base * (ov.call_skew if kind == "call" else ov.put_skew)

    def price(o, spot, d, vol_date):
        t = max(0.0, (o["expiry"] - d).days / 365.0)
        return bs_price(spot, o["strike"], t, iv_for(o["kind"], vol_date), ov.rate, o["kind"])

    for d in dates:
        spot = opens.at[d, regime_ticker]
        vol_date = prev if prev is not None else d
        # mark the options book to this open; P&L goes to cash
        mark = sum(o["qty"] * price(o, spot, d, vol_date) for o in book)
        if book or last_mark:
            pnl = mark - last_mark
            new_eq = equity + pnl
            if new_eq > 0:
                w = w * equity / new_eq
            equity = new_eq

        if d in tw.index:
            new = tw.loc[d].fillna(0.0)
            to = (new - w).abs().sum()
            equity *= 1 - to * p.slippage
            if to > 1e-9:
                turnover.append(dict(date=d, turnover=to))
            w = new

        q_shares = equity * w[regime_ticker] / spot
        # close expired, rolled, or no-longer-covered options
        keep = []
        for o in book:
            dte = (o["expiry"] - d).days
            val = price(o, spot, d, vol_date)
            close_it = dte <= 0 or q_shares <= 0 or (o["kind"] == "put" and dte <= ov.put_roll_dte)
            if close_it:
                cost = 0.0 if dte <= 0 else abs(o["qty"]) * val * ov.half_spread
                equity -= cost
                mark -= o["qty"] * val
                opt_log.append(dict(date=d, kind=o["kind"], action="close", value=o["qty"] * val, cost=cost))
            else:
                keep.append(o)
        book = keep
        if q_shares > 0:
            vol = iv_for("call", vol_date)
            if ov.covered_calls and not any(o["kind"] == "call" for o in book):
                t = ov.cc_dte / 365.0
                k = strike_for_delta(spot, t, vol, ov.rate, ov.cc_delta, "call")
                o = dict(kind="call", strike=k, expiry=d + pd.Timedelta(days=ov.cc_dte), qty=-q_shares)
                val = price(o, spot, d, vol_date)
                equity -= q_shares * val * ov.half_spread
                mark += o["qty"] * val
                book.append(o)
                opt_log.append(dict(date=d, kind="call", action="sell", value=o["qty"] * val, cost=q_shares * val * ov.half_spread))
            if ov.protective_puts and not any(o["kind"] == "put" for o in book):
                o = dict(kind="put", strike=round(spot * (1 - ov.put_otm)), expiry=d + pd.Timedelta(days=ov.put_dte),
                         qty=q_shares * ov.put_coverage)
                val = price(o, spot, d, vol_date)
                equity -= o["qty"] * val * ov.half_spread
                mark += o["qty"] * val
                book.append(o)
                opt_log.append(dict(date=d, kind="put", action="buy", value=o["qty"] * val, cost=o["qty"] * val * ov.half_spread))
        last_mark = mark
        prev = d
        eq_hist[d] = equity
        r = (w * open_ret.loc[d]).sum() + (1 - w.sum()) * p.cash_rate / 252
        equity *= 1 + r
        # weights drift with prices
        grown = w * (1 + open_ret.loc[d])
        total = grown.sum() + (1 - w.sum()) * (1 + p.cash_rate / 252)
        w = grown / total if total > 0 else w
    run_anchored.last_options_log = pd.DataFrame(opt_log)
    return pd.Series(eq_hist, name="equity"), pd.DataFrame(turnover)
