"""Build dashboard/data.json for the Edge Desk page from cached prices and backtest results."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from rhbot.anchored import AnchoredParams, run_anchored, target_weights
from rhbot.config import FADED, REGIME_TICKER, UNIVERSE, WIDE_UNIVERSE
from rhbot.data import load_prices
from rhbot.report import stats, window

ROOT = Path(__file__).resolve().parent.parent
P = AnchoredParams(regime="sma200", sleeve_weight=0.25, sleeve_top_n=3)


def r(x, n=4):
    return None if x is None or not np.isfinite(x) else round(float(x), n)


def main():
    syms = WIDE_UNIVERSE + [REGIME_TICKER]
    pr = load_prices(syms)
    c, o = pr["close"].ffill(), pr["open"].ffill()
    last = c.index[-1]

    # Strategy equity vs QQQ, weekly points
    eq, _ = run_anchored(pr, P)
    q = c[REGIME_TICKER].loc[eq.index]
    q = q / q.iloc[0] * eq.iloc[0]
    wk = pd.DataFrame({"s": eq, "q": q}).resample("W-FRI").last().dropna()
    curve = [[d.strftime("%Y-%m-%d"), round(a), round(b)] for d, a, b in wk.itertuples()]

    # This week's targets
    tw = target_weights(pr, P)
    w = tw.iloc[-1]
    w = w[w > 1e-6]
    qc = c[REGIME_TICKER]
    sma200 = qc.rolling(200).mean().iloc[-1]

    # Momentum ranking (what the sleeve would pick if QQQ were in an uptrend)
    names = [s for s in WIDE_UNIVERSE]
    mom = c[names].iloc[-1] / c[names].iloc[-1 - P.momentum_days] - 1
    above50 = c[names].iloc[-1] > c[names].rolling(50).mean().iloc[-1]
    eligible = mom[above50 & mom.notna()].sort_values(ascending=False)

    sw = pd.read_csv(ROOT / "results" / "trend_switch" / "by_stock.csv")
    tickers = []
    for s in syms:
        cs = c[s].dropna()
        if len(cs) < 210:
            continue
        smas = {n: cs.rolling(n).mean().iloc[-1] for n in (50, 100, 200)}
        row = sw[(sw.stock == s)]
        def pick(period, col):
            v = row[row.period == period][col]
            return r(v.iloc[0]) if len(v) else None
        spark = cs.iloc[-252:].resample("W-FRI").last().dropna()
        tickers.append(dict(
            t=s, group="Index" if s == REGIME_TICKER else ("Faded" if s in FADED else "Core"),
            close=r(cs.iloc[-1], 2), sma50=r(smas[50], 2), sma100=r(smas[100], 2), sma200=r(smas[200], 2),
            mom6=r(cs.iloc[-1] / cs.iloc[-1 - 126] - 1) if len(cs) > 127 else None,
            ret1y=r(cs.iloc[-1] / cs.iloc[-253] - 1) if len(cs) > 253 else None,
            rank=(eligible.index.get_loc(s) + 1) if s in eligible.index else None,
            sw_full=dict(s=pick("2018-2026", "switch_cagr"), h=pick("2018-2026", "hold_cagr"),
                         sd=pick("2018-2026", "switch_dd"), hd=pick("2018-2026", "hold_dd"),
                         ss=pick("2018-2026", "switch_sharpe"), hs=pick("2018-2026", "hold_sharpe")),
            sw_oos=dict(s=pick("2023-2026", "switch_cagr"), h=pick("2023-2026", "hold_cagr"),
                        sd=pick("2023-2026", "switch_dd"), hd=pick("2023-2026", "hold_dd"),
                        ss=pick("2023-2026", "switch_sharpe"), hs=pick("2023-2026", "hold_sharpe")),
            spark=[r(v, 2) for v in spark.values],
        ))

    st_oos, q_oos = stats(window(eq, "2023-01-01", "2026-12-31")), stats(window(q, "2023-01-01", "2026-12-31"))
    data = dict(
        asof=last.strftime("%Y-%m-%d"),
        qqq=dict(close=r(qc.iloc[-1], 2), sma200=r(sma200, 2), up=bool(qc.iloc[-1] > sma200)),
        account_size=json.loads((ROOT / "robinhood_account.json").read_text())["account_size"],
        targets={k: r(v) for k, v in w.items()},
        watch=[dict(t=t, mom6=r(m)) for t, m in eligible.head(3).items()],
        curve=curve,
        strat=dict(cagr=r(st_oos["cagr"]), dd=r(st_oos["max_drawdown"]), sharpe=r(st_oos["sharpe"], 2)),
        bench=dict(cagr=r(q_oos["cagr"]), dd=r(q_oos["max_drawdown"]), sharpe=r(q_oos["sharpe"], 2)),
        tickers=tickers,
    )
    (ROOT / "dashboard" / "data.json").write_text(json.dumps(data, separators=(",", ":")))
    print(len(tickers), "tickers;", data["asof"], data["qqq"], data["watch"], data["strat"], data["bench"])


if __name__ == "__main__":
    main()
