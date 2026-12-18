"""Revision 3: QQQ-anchored strategy. Settings chosen on 2018-2022, checked once on 2023-2026.

Usage: python run_anchored.py
"""
from dataclasses import replace
from pathlib import Path

import pandas as pd

from rhbot.anchored import AnchoredParams, run_anchored
from rhbot.config import REGIME_TICKER, WIDE_UNIVERSE
from rhbot.data import load_prices
from rhbot.report import stats, window

IN_SAMPLE = ("2018-01-01", "2022-12-31")
OUT_SAMPLE = ("2023-01-01", "2026-12-31")
CRASHES = {"2020 Covid crash (Feb-Mar 2020)": ("2020-02-01", "2020-04-30"), "2022 bear market": ("2022-01-01", "2022-12-31")}


def pct(v):
    return f"{v:.1%}"


def main():
    prices = load_prices(WIDE_UNIVERSE + [REGIME_TICKER])
    base = AnchoredParams()
    rows = []
    for regime in ("none", "sma200", "sma200_band"):
        for sleeve in (0.0, 0.15, 0.25, 0.35):
            for top_n in (3, 5):
                if sleeve == 0 and top_n == 5:
                    continue
                p = replace(base, regime=regime, sleeve_weight=sleeve, sleeve_top_n=top_n)
                eq, _ = run_anchored(prices, p)
                i, o = stats(window(eq, *IN_SAMPLE)), stats(window(eq, *OUT_SAMPLE))
                rows.append(dict(regime=regime, sleeve=sleeve, top_n=top_n, is_sharpe=i["sharpe"], is_cagr=i["cagr"],
                                 is_maxdd=i["max_drawdown"], oos_sharpe=o["sharpe"], oos_cagr=o["cagr"],
                                 oos_maxdd=o["max_drawdown"], p=p))
    grid = pd.DataFrame(rows)
    best = grid.sort_values("is_sharpe", ascending=False).iloc[0]
    eq, to = run_anchored(prices, best.p)
    q = prices["close"][REGIME_TICKER].loc[eq.index]
    q = q / q.iloc[0] * eq.iloc[0]

    perf = []
    periods = {"2018-2022 (tuning)": IN_SAMPLE, "2023-2026 (out of sample)": OUT_SAMPLE, **CRASHES,
               "Full period": ("2018-01-01", "2026-12-31")}
    for label, (a, b) in periods.items():
        for who, s in (("Strategy", eq), ("QQQ buy and hold", q)):
            st = stats(window(s, a, b))
            perf.append(dict(period=label, who=who, total_return=pct(st["total_return"]), cagr=pct(st["cagr"]),
                             max_drawdown=pct(st["max_drawdown"]), sharpe=round(st["sharpe"], 2)))
    so, bo = stats(window(eq, *OUT_SAMPLE)), stats(window(q, *OUT_SAMPLE))
    checks = {
        "Sharpe above QQQ out of sample": so["sharpe"] > bo["sharpe"],
        "Max drawdown no worse than 30%": so["max_drawdown"] >= -0.30,
        "Smaller drawdown than QQQ out of sample": so["max_drawdown"] > bo["max_drawdown"],
    }

    show = grid.drop(columns="p").copy()
    for col in show.columns:
        if col.endswith(("cagr", "maxdd")):
            show[col] = show[col].map(pct)
        elif col.endswith("sharpe"):
            show[col] = show[col].round(2)
    out = Path(__file__).resolve().parent / "results" / "revision3"
    out.mkdir(parents=True, exist_ok=True)
    eq.to_frame().join(q.rename("qqq")).to_csv(out / "equity.csv")
    md = [f"# Revision 3: QQQ-anchored ({best.regime}, sleeve {best.sleeve:.0%}, top {best.top_n})", "",
          "Mostly QQQ, cash when QQQ is in a downtrend, plus an emerging-tech sleeve (wide list, inverse-volatility sizing). "
          "No options. Settings chosen on 2018-2022 Sharpe only. Idle cash earns 0% (conservative).", "",
          "## Pass criteria", ""] + [f"- [{'x' if v else ' '}] {k}" for k, v in checks.items()] + [
          "", "## Performance", "", pd.DataFrame(perf).to_markdown(index=False), "",
          f"Rebalances with trades: {len(to)} over the full period.", "",
          "## All settings tested", "", show.to_markdown(index=False), ""]
    (out / "REPORT.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
