"""Daily price data. Downloads with yfinance and caches to CSV."""
from pathlib import Path

import pandas as pd

CACHE = Path(__file__).resolve().parent.parent / "data_cache"


def _from_yfinance(tickers, start, end):
    import yfinance as yf

    raw = yf.download(tickers, start=start, end=end, auto_adjust=True,
                      group_by="column", progress=False, threads=True)
    return {f: raw[f].reindex(columns=tickers) for f in ("Open", "Close", "Volume")}


def load_prices(tickers, start="2017-01-01", end=None, refresh=False, cache_dir=CACHE):
    """Return dict of DataFrames: open, close, volume (index=date, columns=tickers)."""
    cache_dir = Path(cache_dir)
    files = {k: cache_dir / f"{k}.csv" for k in ("open", "close", "volume")}
    if not refresh and all(p.exists() for p in files.values()):
        out = {k: pd.read_csv(p, index_col=0, parse_dates=True) for k, p in files.items()}
        if set(tickers) <= set(out["close"].columns):
            return {k: v[tickers] for k, v in out.items()}
    frames = _from_yfinance(list(tickers), start, end)
    out = {"open": frames["Open"], "close": frames["Close"], "volume": frames["Volume"]}
    cache_dir.mkdir(parents=True, exist_ok=True)
    for k, df in out.items():
        df.to_csv(files[k])
    return out
