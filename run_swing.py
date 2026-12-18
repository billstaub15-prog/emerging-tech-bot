"""Backtest short-term (1-5 day) strategies for a $300 cash account. Usage: python run_swing.py"""
from dataclasses import replace
from pathlib import Path

import pandas as pd

from rhbot.anchored import AnchoredParams, run_anchored
from rhbot.config import REGIME_TICKER, WIDE_UNIVERSE
from rhbot.data import load_prices
from rhbot.report import stats, window
from rhbot.swing import SwingParams, run_swing

PERIODS = {"2018-2022": ("2018-01-01", "2022-12-31"), "2023-2026": ("2023-01-01", "2026-12-31"),
           "2022 bear": ("2022-01-01", "2022-12-31")}


def row(name, eq, trades=None):
    r = dict(strategy=name)
    for lab, (a, b) in PERIODS.items():
        s = stats(window(eq, a, b))
        r[f"{lab} return/yr"] = f"{s['cagr']:.1%}"
        r[f"{lab} worst drop"] = f"{s['max_drawdown']:.1%}"
        r[f"{lab} Sharpe"] = round(s["sharpe"], 2)
    if trades is not None and len(trades):
        r["trades"] = len(trades)
        r["win rate"] = f"{(trades.pnl > 0).mean():.0%}"
        r["avg trade"] = f"{trades.ret.mean():.2%}"
        r["avg days"] = round(trades.days.mean(), 1)
    return r


def main():
    pr = load_prices(WIDE_UNIVERSE + [REGIME_TICKER])
    rows = []
    variants = {
        "Buy the dip (RSI 2), QQQ filter": SwingParams(kind="dip"),
        "Buy the dip (RSI 2), no QQQ filter": SwingParams(kind="dip", qqq_filter=False),
        "Breakout on heavy volume, QQQ filter": SwingParams(kind="breakout"),
        "Breakout on heavy volume, no QQQ filter": SwingParams(kind="breakout", qqq_filter=False),
    }
    for name, p in variants.items():
        eq, t = run_swing(pr, p)
        rows.append(row(name, eq, t))
        if name.startswith("Buy the dip (RSI 2), QQQ"):
            for slip in (0.002, 0.003):
                e2, t2 = run_swing(pr, replace(p, slippage=slip))
                rows.append(row(f"  same, {slip:.1%} cost each way", e2, t2))
    weq, _ = run_anchored(pr, AnchoredParams(regime="sma200", sleeve_weight=0.25, sleeve_top_n=3), start_cash=300)
    rows.append(row("Weekly QQQ-anchored (current)", weq))
    q = pr["close"][REGIME_TICKER].loc[weq.index]
    rows.append(row("Hold QQQ", q))
    df = pd.DataFrame(rows)
    out = Path(__file__).resolve().parent / "results" / "swing"
    out.mkdir(parents=True, exist_ok=True)
    md = "# Short-term trading for a $300 cash account\n\nUp to 3 positions of about $100, held 1 to 5 days. " \
         "Signal at the close, fill at the next open, 0.1% cost each way unless noted, sale cash settles next day. " \
         "Wide list of 47 tech stocks.\n\n" + df.fillna("").to_markdown(index=False) + "\n"
    (out / "REPORT.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
