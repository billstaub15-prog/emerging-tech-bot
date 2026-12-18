"""Revision 4: options selling (covered calls) and crash-insurance puts on top of the QQQ-anchored strategy.

Usage: python run_overlay.py
"""
from pathlib import Path

import pandas as pd

from rhbot.anchored import AnchoredParams, OverlayParams, run_anchored
from rhbot.config import REGIME_TICKER, WIDE_UNIVERSE
from rhbot.data import load_prices
from rhbot.report import stats, window

PERIODS = {
    "2018-2022 (tuning)": ("2018-01-01", "2022-12-31"),
    "2023-2026 (out of sample)": ("2023-01-01", "2026-12-31"),
    "2020 Covid crash": ("2020-02-01", "2020-04-30"),
    "2022 bear market": ("2022-01-01", "2022-12-31"),
    "Full period": ("2018-01-01", "2026-12-31"),
}
VARIANTS = {
    "No options (revision 3)": OverlayParams(),
    "Covered calls, delta 0.15": OverlayParams(covered_calls=True, cc_delta=0.15),
    "Covered calls, delta 0.25": OverlayParams(covered_calls=True, cc_delta=0.25),
    "Covered calls, delta 0.35": OverlayParams(covered_calls=True, cc_delta=0.35),
    "Insurance puts, 10% below": OverlayParams(protective_puts=True),
    "Insurance puts, 15% below": OverlayParams(protective_puts=True, put_otm=0.15),
    "Calls 0.25 + puts 10% (collar)": OverlayParams(covered_calls=True, protective_puts=True),
}


def pct(v):
    return f"{v:.1%}"


def main():
    prices = load_prices(WIDE_UNIVERSE + [REGIME_TICKER])
    base = AnchoredParams(regime="sma200", sleeve_weight=0.25, sleeve_top_n=3)
    rows, curves = [], {}
    for name, ov in VARIANTS.items():
        eq, _ = run_anchored(prices, base, ov=ov)
        curves[name] = eq
        log = run_anchored.last_options_log
        row = dict(variant=name)
        for label, (a, b) in PERIODS.items():
            st = stats(window(eq, a, b))
            short = label.split(" (")[0]
            row[f"{short} return/yr" if "20" in short[:4] and "-" in short else f"{short} return"] = pct(
                st["cagr"] if "-" in short else st["total_return"])
            row[f"{short} max drop"] = pct(st["max_drawdown"])
            if label.startswith("2023"):
                row["2023-2026 Sharpe"] = round(st["sharpe"], 2)
            if label.startswith("2018"):
                row["2018-2022 Sharpe"] = round(st["sharpe"], 2)
        row["option trades"] = len(log)
        rows.append(row)
    q = prices["close"][REGIME_TICKER].loc[curves["No options (revision 3)"].index]
    qrow = dict(variant="QQQ buy and hold")
    for label, (a, b) in PERIODS.items():
        st = stats(window(q, a, b))
        short = label.split(" (")[0]
        qrow[f"{short} return/yr" if "20" in short[:4] and "-" in short else f"{short} return"] = pct(
            st["cagr"] if "-" in short else st["total_return"])
        qrow[f"{short} max drop"] = pct(st["max_drawdown"])
        if label.startswith("2023"):
            qrow["2023-2026 Sharpe"] = round(st["sharpe"], 2)
        if label.startswith("2018"):
            qrow["2018-2022 Sharpe"] = round(st["sharpe"], 2)
    rows.append(qrow)
    table = pd.DataFrame(rows)

    last_q = prices["close"][REGIME_TICKER].dropna().iloc[-1]
    md = ["# Revision 4: covered calls and insurance puts on the QQQ holding", "",
          "Base: revision 3 (QQQ core, cash when QQQ is below its 200-day average, 25% emerging-tech sleeve). "
          "Options are on the QQQ part only, monthly 30-day covered calls and 60-day puts rolled at 30 days. "
          "Prices are Black-Scholes estimates: implied vol = 20-day realized vol x 1.15, puts x 1.25 and calls x 0.95 for skew, "
          "3% of premium paid each way. Positions are sized fractionally; real contracts cover 100 shares.", "",
          f"Minimum account for one real contract: 100 QQQ shares = ${100 * last_q:,.0f}, so about "
          f"${100 * last_q / 0.75:,.0f} with QQQ at 75% of the account. QQQM (same index, about 40% of QQQ's price) needs "
          f"about ${100 * last_q * 0.41 / 0.75:,.0f}.", "",
          table.to_markdown(index=False), ""]
    out = Path(__file__).resolve().parent / "results" / "revision4"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(curves).join(q.rename("QQQ")).to_csv(out / "equity.csv")
    (out / "REPORT.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
