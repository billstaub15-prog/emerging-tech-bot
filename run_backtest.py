"""Run the full backtest and write results/REPORT.md.

Usage: python run_backtest.py [--refresh]
"""
import argparse
from dataclasses import replace
from pathlib import Path

import pandas as pd

from rhbot.backtest import run_backtest
from rhbot.config import REGIME_TICKER, UNIVERSE, Params
from rhbot.data import load_prices
from rhbot.report import pass_check, stats, trade_stats, window

IN_SAMPLE = ("2018-01-01", "2022-12-31")
OUT_SAMPLE = ("2023-01-01", "2026-12-31")
CRASH = ("2022-01-01", "2022-12-31")
OUT = Path(__file__).resolve().parent / "results"


def fmt(d):
    return {k: (f"{v:.1%}" if k != "sharpe" else f"{v:.2f}") for k, v in d.items()}


def main(prices=None, out_dir=OUT, p=None, universe=UNIVERSE, refresh=False, title="Backtest report"):
    p = p or Params()
    if prices is None:
        prices = load_prices(universe + [REGIME_TICKER], refresh=refresh)
    res = run_backtest(prices, p)
    bench = prices["close"][REGIME_TICKER].loc[res.equity.index]
    bench = bench / bench.iloc[0] * p.start_cash

    rows = []
    for label, (a, b) in [("2018-2022 (tuning)", IN_SAMPLE), ("2023-2026 (out of sample)", OUT_SAMPLE),
                          ("2022 crash", CRASH), ("Full period", ("2018-01-01", "2026-12-31"))]:
        rows.append({"period": label, "who": "Strategy", **fmt(stats(window(res.equity, a, b)))})
        rows.append({"period": label, "who": "QQQ buy and hold", **fmt(stats(window(bench, a, b)))})
    perf = pd.DataFrame(rows)

    t = res.trades
    oos_trades = t[t.exit_date >= pd.Timestamp(OUT_SAMPLE[0])] if not t.empty else t
    legs_all = trade_stats(t)
    legs_oos = trade_stats(oos_trades)

    sens = []
    for sma in (40, 50, 60):
        for mom in (105, 126, 147):
            r = run_backtest(prices, replace(p, trend_sma=sma, momentum_days=mom))
            s = stats(window(r.equity, *OUT_SAMPLE))
            sens.append(dict(trend_sma=sma, momentum_days=mom, sharpe=round(s["sharpe"], 2),
                             cagr=f"{s['cagr']:.1%}", max_drawdown=f"{s['max_drawdown']:.1%}"))
    sens = pd.DataFrame(sens)

    no_opts = run_backtest(prices, replace(p, call_premium_pct=0.0, put_premium_pct=0.0))
    shares_only = fmt(stats(window(no_opts.equity, *OUT_SAMPLE)))

    checks = pass_check(window(res.equity, *OUT_SAMPLE), window(bench, *OUT_SAMPLE),
                        len(oos_trades), list(sens.sharpe))

    out_dir.mkdir(exist_ok=True)
    res.equity.to_frame().join(bench.rename("qqq")).to_csv(out_dir / "equity.csv")
    t.to_csv(out_dir / "trades.csv", index=False)
    res.blocked.to_csv(out_dir / "blocked_orders.csv", index=False)

    md = [f"# {title}", "",
          f"Start capital ${p.start_cash:,.0f}. Data {res.equity.index[0].date()} to {res.equity.index[-1].date()}. "
          "Option prices are Black-Scholes estimates (realized volatility x "
          f"{p.iv_markup}), not real quotes.", "",
          "## Pass criteria", ""]
    md += [f"- [{'x' if ok else ' '}] {name}" for name, ok in checks.items()]
    md += ["", "## Performance", "", perf.to_markdown(index=False), "",
           "## Shares leg only (options turned off), out of sample", "",
           ", ".join(f"{k}: {v}" for k, v in shares_only.items()), "",
           "## Trades by leg, full period", "", legs_all.round(2).to_markdown(), "",
           "## Trades by leg, out of sample", "", legs_oos.round(2).to_markdown(), "",
           "## Parameter sensitivity, out of sample", "", sens.to_markdown(index=False), "",
           f"## Orders blocked by risk limits: {len(res.blocked)}", "",
           (res.blocked.reason.value_counts().to_markdown() if not res.blocked.empty else "None"), ""]
    (out_dir / "REPORT.md").write_text("\n".join(md))
    print("\n".join(md))
    return res, checks


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="re-download prices")
    main(refresh=ap.parse_args().refresh)
