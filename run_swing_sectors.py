"""Same short-term strategies across sectors. Usage: python run_swing_sectors.py"""
from dataclasses import replace
from pathlib import Path

import pandas as pd

from rhbot.config import WIDE_UNIVERSE
from rhbot.data import CACHE, load_prices
from rhbot.report import stats, window
from rhbot.swing import SwingParams, run_swing

SECTORS = {
    "Sector funds (ETFs)": ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC", "SMH", "XBI", "KRE", "IWM", "QQQ", "DIA", "GLD", "TLT"],
    "Energy": ["XOM", "CVX", "COP", "EOG", "SLB", "OXY", "PSX", "MPC", "VLO", "HAL", "DVN", "FANG", "KMI", "WMB", "OKE"],
    "Financials": ["JPM", "BAC", "WFC", "C", "GS", "MS", "SCHW", "AXP", "BLK", "USB", "PNC", "COF", "MET", "AIG", "PYPL"],
    "Healthcare": ["UNH", "JNJ", "LLY", "PFE", "MRK", "ABBV", "TMO", "ABT", "BMY", "AMGN", "GILD", "CVS", "MDT", "DHR", "MRNA"],
    "Consumer": ["AMZN", "WMT", "HD", "MCD", "NKE", "SBUX", "TGT", "LOW", "COST", "KO", "PEP", "DIS", "F", "GM", "CMG"],
    "Industrials": ["CAT", "DE", "BA", "GE", "HON", "UPS", "UNP", "LMT", "RTX", "MMM", "FDX", "EMR", "ETN", "CSX", "DAL"],
}
REG = "SPY"
PERIODS = {"2018-2022": ("2018-01-01", "2022-12-31"), "2023-2026": ("2023-01-01", "2026-12-31")}


def main():
    all_syms = sorted({s for v in SECTORS.values() for s in v} | {REG})
    pr = load_prices(all_syms, cache_dir=CACHE.parent / "data_cache_sectors")
    tech = load_prices(WIDE_UNIVERSE + ["QQQ"])
    rows = []
    groups = {"Emerging tech (your list)": (tech, "QQQ", WIDE_UNIVERSE)} | {k: (pr, REG, v) for k, v in SECTORS.items()}
    for g, (prices, reg, syms) in groups.items():
        sub = {k: v[[s for s in syms if s != reg] + [reg]] for k, v in prices.items()}
        etf = g.startswith("Sector funds")
        for kind in ("dip", "breakout"):
            p = SwingParams(kind=kind, min_avg_volume=500_000 if etf else 1_000_000)
            eq, t = run_swing(sub, p, regime=reg)
            r = dict(sector=g, strategy="Buy the dip" if kind == "dip" else "Breakout")
            for lab, (a, b) in PERIODS.items():
                s = stats(window(eq, a, b))
                r[f"{lab} return/yr"] = f"{s['cagr']:.1%}"
                r[f"{lab} worst drop"] = f"{s['max_drawdown']:.1%}"
                r[f"{lab} Sharpe"] = round(s["sharpe"], 2)
            r["trades"] = len(t)
            r["win rate"] = f"{(t.pnl > 0).mean():.0%}" if len(t) else ""
            r["avg trade"] = f"{t.ret.mean():.2%}" if len(t) else ""
            rows.append(r)
    spy = pr["close"][REG]
    for lab, s in (("Hold SPY", spy), ("Hold QQQ", tech["close"]["QQQ"])):
        r = dict(sector=lab, strategy="")
        for k, (a, b) in PERIODS.items():
            st = stats(window(s, a, b))
            r[f"{k} return/yr"], r[f"{k} worst drop"], r[f"{k} Sharpe"] = f"{st['cagr']:.1%}", f"{st['max_drawdown']:.1%}", round(st["sharpe"], 2)
        rows.append(r)
    df = pd.DataFrame(rows)
    out = Path(__file__).resolve().parent / "results" / "swing"
    out.mkdir(parents=True, exist_ok=True)
    md = "# Short-term strategies by sector ($300 cash account)\n\nUp to 3 positions held 1 to 5 days, 0.1% cost each way. " \
         "Market filter: SPY above its 200-day average (QQQ for tech). Stock lists are today's large companies, so somewhat biased toward survivors.\n\n" \
         + df.fillna("").to_markdown(index=False) + "\n"
    (out / "SECTORS.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
