"""Performance stats and the pass/fail check from the plan."""
import numpy as np
import pandas as pd


def stats(equity: pd.Series):
    equity = equity.dropna()
    if len(equity) < 2:
        return {}
    rets = equity.pct_change().dropna()
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    cagr = (equity.iloc[-1] / equity.iloc[0]) ** (1 / years) - 1 if years > 0 else np.nan
    dd = (equity / equity.cummax() - 1).min()
    sharpe = rets.mean() / rets.std() * np.sqrt(252) if rets.std() > 0 else np.nan
    return dict(total_return=equity.iloc[-1] / equity.iloc[0] - 1, cagr=cagr, max_drawdown=dd, sharpe=sharpe)


def trade_stats(trades: pd.DataFrame):
    if trades.empty:
        return pd.DataFrame()
    g = trades.groupby("leg")
    return pd.DataFrame(dict(
        trades=g.size(),
        win_rate=g.apply(lambda t: (t.pnl > 0).mean()),
        avg_pnl=g.pnl.mean(),
        total_pnl=g.pnl.sum(),
        avg_return=g.ret.mean(),
    ))


def window(series, start, end):
    return series[(series.index >= pd.Timestamp(start)) & (series.index <= pd.Timestamp(end))]


def pass_check(strategy_oos, benchmark_oos, oos_trades, sensitivity_sharpes):
    s, b = stats(strategy_oos), stats(benchmark_oos)
    checks = {
        "Sharpe above QQQ out of sample": s["sharpe"] > b["sharpe"],
        "Max drawdown no worse than 30%": s["max_drawdown"] >= -0.30,
        "At least 50 trades out of sample": oos_trades >= 50,
        "Holds up when parameters shift": min(sensitivity_sharpes) > 0.75 * max(sensitivity_sharpes)
        if sensitivity_sharpes else False,
    }
    return checks
