"""Weekly signal rules. Pure functions of price data up to the signal date (no look-ahead)."""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import Params


@dataclass
class Indicators:
    close: pd.DataFrame
    sma_trend: pd.DataFrame
    momentum: pd.DataFrame
    ret5: pd.DataFrame
    avg_volume: pd.DataFrame
    volume: pd.DataFrame
    realized_vol: pd.DataFrame
    regime_close: pd.Series
    regime_sma: pd.Series
    history_days: pd.DataFrame


def compute_indicators(prices, p: Params, regime_ticker="QQQ"):
    close = prices["close"]
    vol = prices["volume"]
    names = [c for c in close.columns if c != regime_ticker]
    c = close[names]
    log_ret = np.log(c / c.shift(1))
    return Indicators(
        close=c,
        sma_trend=c.rolling(p.trend_sma).mean(),
        momentum=c / c.shift(p.momentum_days) - 1,
        ret5=c / c.shift(5) - 1,
        avg_volume=vol[names].rolling(20).mean(),
        volume=vol[names],
        realized_vol=log_ret.rolling(20).std() * np.sqrt(252),
        regime_close=close[regime_ticker],
        regime_sma=close[regime_ticker].rolling(p.regime_sma).mean(),
        history_days=c.notna().cumsum(),
    )


@dataclass
class WeeklySignal:
    date: pd.Timestamp
    regime_on: bool
    ranked: list          # names in trend, best momentum first
    core_buy: list        # top N
    core_keep: set        # top keep_n (hold if already owned)
    call_entries: list
    put_entries: list
    below_trend: set


def weekly_signal(ind: Indicators, date, prev_date, p: Params) -> WeeklySignal:
    regime_on = bool(ind.regime_close.loc[date] > ind.regime_sma.loc[date])
    row = lambda df: df.loc[date]
    close, sma, mom = row(ind.close), row(ind.sma_trend), row(ind.momentum)
    eligible = (
        (ind.history_days.loc[date] >= max(p.momentum_days, p.trend_sma) + 1)
        & close.notna() & sma.notna() & mom.notna()
        & (row(ind.avg_volume) >= p.min_avg_volume)
    )
    in_trend = eligible & (close > sma)
    ranked = mom[in_trend].sort_values(ascending=False).index.tolist()
    below_trend = set(close[eligible & (close <= sma)].index)

    calls = []
    if regime_on:
        for name in ranked[: p.call_candidates]:
            r5 = ind.ret5.loc[date, name]
            if not p.call_require_pullback or p.pullback_min <= r5 <= p.pullback_max:
                calls.append(name)

    puts = []
    if not regime_on and prev_date is not None:
        prev_above = ind.close.loc[prev_date] > ind.sma_trend.loc[prev_date]
        heavy = ind.volume.loc[date] > ind.avg_volume.loc[date]
        for name in below_trend:
            if bool(prev_above.get(name, False)) and bool(heavy.get(name, False)):
                puts.append(name)

    return WeeklySignal(
        date=date, regime_on=regime_on, ranked=ranked,
        core_buy=ranked[: p.core_top_n] if regime_on else [],
        core_keep=set(ranked[: p.core_keep_n]),
        call_entries=calls, put_entries=sorted(puts), below_trend=below_trend,
    )
