"""Revision 2: wider stock list, downturn exits, sizing and options variants.

Settings are chosen on 2018-2022 only, then checked once on 2023-2026.
Usage: python run_revision.py [--refresh]
"""
import argparse
from dataclasses import replace
from pathlib import Path

import pandas as pd

import run_backtest
from rhbot.backtest import run_backtest as backtest
from rhbot.config import REGIME_TICKER, WIDE_UNIVERSE, Params
from rhbot.data import load_prices
from rhbot.report import stats, window

OPTION_VARIANTS = {
    "no options": dict(enable_calls=False, enable_puts=False),
    "pullback calls + puts (v1)": dict(),
    "pullback calls only": dict(enable_puts=False),
    "long-dated calls on top names": dict(
        enable_puts=False, call_require_pullback=False, call_delta=0.80, call_dte=120,
        call_exit_dte=60, take_profit=9.99, stop_loss=-0.40, call_exit_on_rule=True,
        call_premium_pct=0.04),
}


def main(refresh=False):
    prices = load_prices(WIDE_UNIVERSE + [REGIME_TICKER], refresh=refresh)
    base = Params(universe=list(WIDE_UNIVERSE))
    rows = []
    for oname, ov in OPTION_VARIANTS.items():
        for sizing in ("equal", "inverse_vol"):
            for regime_exit in (False, True):
                p = replace(base, sizing=sizing, regime_exit=regime_exit, **ov)
                eq = backtest(prices, p).equity
                ins, oos = stats(window(eq, *run_backtest.IN_SAMPLE)), stats(window(eq, *run_backtest.OUT_SAMPLE))
                rows.append(dict(options=oname, sizing=sizing, regime_exit=regime_exit,
                                 is_sharpe=ins["sharpe"], is_cagr=ins["cagr"], is_maxdd=ins["max_drawdown"],
                                 oos_sharpe=oos["sharpe"], oos_cagr=oos["cagr"], oos_maxdd=oos["max_drawdown"],
                                 params=p))
    grid = pd.DataFrame(rows)
    ok = grid[grid.is_maxdd >= -0.30]
    best = (ok if not ok.empty else grid).sort_values("is_sharpe", ascending=False).iloc[0]

    out = Path(__file__).resolve().parent / "results" / "revision2"
    out.mkdir(parents=True, exist_ok=True)
    show = grid.drop(columns="params").copy()
    for c in show.columns:
        if c.endswith(("cagr", "maxdd")):
            show[c] = show[c].map("{:.1%}".format)
        elif c.endswith("sharpe"):
            show[c] = show[c].round(2)
    (out / "grid.md").write_text(
        "# Variant grid (wide stock list)\n\nChosen by best 2018-2022 Sharpe with 2018-2022 max drawdown no worse than 30%. "
        "Out-of-sample columns were not used to choose.\n\n" + show.to_markdown(index=False) +
        f"\n\nChosen: {best.options}, sizing={best.sizing}, regime_exit={best.regime_exit}\n")
    print((out / "grid.md").read_text())
    run_backtest.main(prices=prices, out_dir=out, p=best.params, universe=list(WIDE_UNIVERSE),
                      title=f"Revision 2 report: {best.options}, {best.sizing} sizing, regime exit {best.regime_exit}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    main(ap.parse_args().refresh)
