"""Robinhood dry run: propose this week's trades WITHOUT placing anything.

Reads the account size and current holdings from robinhood_account.json (edit it to match your
Robinhood agentic account; no login or account numbers go in it), computes the QQQ-anchored targets
from last week's close, applies the safety checks, and prints the trades the bot would place.

Usage: python propose_orders.py [--account robinhood_account.json]
"""
import argparse
import json
import os
from pathlib import Path

import pandas as pd

from paper_trade import PARAMS
from rhbot.config import REGIME_TICKER, WIDE_UNIVERSE
from rhbot.data import CACHE, load_prices

LIVE_CACHE = CACHE.parent / "data_cache_live"  # keep the backtest cache intact
from rhbot.paper import check_weights, latest_targets, plan_orders


def to_markdown(signal_date, equity, regime_on, targets, prices_last, orders):
    lines = [f"# Proposed Robinhood trades, week of signal {signal_date}", "",
             "**Dry run: nothing was placed.**", "",
             f"Account size: ${equity:,.2f}. QQQ trend: {'up (invested)' if regime_on else 'down (stay in cash)'}.", ""]
    if len(targets):
        t = pd.DataFrame({"weight": targets.map("{:.1%}".format),
                          "dollars": (targets * equity).map("${:,.2f}".format),
                          "last close": prices_last.reindex(targets.index).map("${:,.2f}".format)})
        lines += ["## Target holdings", "", t.to_markdown(), ""]
    else:
        lines += ["## Target holdings", "", "All cash.", ""]
    lines += ["## Trades the bot would place", ""]
    if orders:
        lines += [f"- {o.side.upper()} {o.symbol}: " + ("entire position" if o.close_all else f"${o.notional:,.2f}")
                  for o in orders]
    else:
        lines += ["None this week."]
    return "\n".join(lines) + "\n"


def main(account_file):
    acct = json.loads(Path(account_file).read_text())
    equity = float(acct["account_size"])
    positions = {k: float(v) for k, v in acct.get("holdings_dollars", {}).items()}
    symbols = WIDE_UNIVERSE + [REGIME_TICKER]
    prices = load_prices(symbols, start="2024-01-01", refresh=True, cache_dir=LIVE_CACHE)
    signal_date, w = latest_targets(prices, PARAMS)
    check_weights(w, PARAMS, symbols)
    q = prices["close"][REGIME_TICKER].dropna()
    regime_on = bool(q.iloc[-1] > q.rolling(200).mean().iloc[-1])
    orders = plan_orders(equity, positions, w)
    md = to_markdown(signal_date.date(), equity, regime_on, w, prices["close"].ffill().iloc[-1], orders)
    print(md)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(md)
    Path("proposal.md").write_text(md)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--account", default="robinhood_account.json")
    main(ap.parse_args().account)
