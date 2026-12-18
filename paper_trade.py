"""Weekly paper-trading run. Prints planned orders; places them on Alpaca PAPER only with --execute.

Usage:
  ALPACA_API_KEY_ID=... ALPACA_API_SECRET_KEY=... python paper_trade.py            # dry run
  ALPACA_API_KEY_ID=... ALPACA_API_SECRET_KEY=... python paper_trade.py --execute  # place paper orders
"""
import argparse

from rhbot.anchored import AnchoredParams
from rhbot.config import REGIME_TICKER, WIDE_UNIVERSE
from rhbot.data import CACHE, load_prices

LIVE_CACHE = CACHE.parent / "data_cache_live"  # keep the backtest cache intact
from rhbot.paper import rebalance

# Settings chosen in revision 3 (results/revision3/REPORT.md)
PARAMS = AnchoredParams(regime="sma200", sleeve_weight=0.25, sleeve_top_n=3)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--execute", action="store_true", help="place orders on the Alpaca paper account")
    args = ap.parse_args()
    symbols = WIDE_UNIVERSE + [REGIME_TICKER]
    prices = load_prices(symbols, start="2024-01-01", refresh=True, cache_dir=LIVE_CACHE)
    rebalance(prices, PARAMS, allowed=symbols, execute=args.execute)
