"""The video's 'regime switcher': hold a stock while it closes above its 100-day average, else cash.
Tested on every stock in the wide list, not just Nvidia. Signal at the close, trade at the next open.

Usage: python run_trend_switch.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

from rhbot.config import REGIME_TICKER, WIDE_UNIVERSE
from rhbot.data import load_prices
from rhbot.report import stats, window

SMA, SLIP = 100, 0.0005
PERIODS = {"2018-2026": ("2018-01-01", "2026-12-31"), "2023-2026": ("2023-01-01", "2026-12-31")}


def switch_curve(close, open_):
    on = (close > close.rolling(SMA).mean()).astype(float)
    pos = on.shift(1).fillna(0)                      # decided at close, held from next open
    r = open_.shift(-1) / open_ - 1                  # open-to-open
    trades = pos.diff().abs().fillna(0)
    eq = (1 + pos * r.fillna(0) - trades * SLIP).cumprod()
    return eq, int((trades > 0).sum())


def main():
    syms = WIDE_UNIVERSE + [REGIME_TICKER]
    pr = load_prices(syms)
    rows = []
    for s in syms:
        c, o = pr["close"][s].dropna(), pr["open"][s].dropna()
        if len(c) < SMA + 250:
            continue
        eq, n = switch_curve(c, o.reindex(c.index).ffill())
        hold = o.reindex(c.index).ffill()
        for label, (a, b) in PERIODS.items():
            e, h = window(eq, a, b), window(hold, a, b)
            if len(e) < 250:
                continue
            se, sh = stats(e), stats(h)
            rows.append(dict(stock=s, period=label, switch_cagr=se["cagr"], hold_cagr=sh["cagr"],
                             switch_dd=se["max_drawdown"], hold_dd=sh["max_drawdown"],
                             switch_sharpe=se["sharpe"], hold_sharpe=sh["sharpe"], trades=n))
    df = pd.DataFrame(rows)
    out = Path(__file__).resolve().parent / "results" / "trend_switch"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "by_stock.csv", index=False)
    md = ["# Video's 100-day trend switch, tested on every stock", ""]
    for label in PERIODS:
        d = df[df.period == label]
        md += [f"## {label} ({len(d)} stocks)", "",
               f"- Switch beat holding on return: {(d.switch_cagr > d.hold_cagr).sum()} of {len(d)}",
               f"- Switch had the smaller worst drop: {(d.switch_dd > d.hold_dd).sum()} of {len(d)}",
               f"- Switch had the better Sharpe: {(d.switch_sharpe > d.hold_sharpe).sum()} of {len(d)}",
               f"- Median yearly return: switch {d.switch_cagr.median():.1%}, hold {d.hold_cagr.median():.1%}",
               f"- Median worst drop: switch {d.switch_dd.median():.1%}, hold {d.hold_dd.median():.1%}",
               f"- Median Sharpe: switch {d.switch_sharpe.median():.2f}, hold {d.hold_sharpe.median():.2f}", ""]
        t = d.set_index("stock")[["switch_cagr", "hold_cagr", "switch_dd", "hold_dd", "switch_sharpe", "hold_sharpe"]]
        t = t.sort_values("switch_sharpe", ascending=False)
        for col in t.columns:
            t[col] = t[col].map("{:.2f}".format) if "sharpe" in col else t[col].map("{:.1%}".format)
        md += [t.to_markdown(), ""]
    (out / "REPORT.md").write_text("\n".join(md))
    print("\n".join(md[:20]))
    print(df[df.stock.isin(["NVDA", "QQQ"])].round(3).to_string())


if __name__ == "__main__":
    main()
