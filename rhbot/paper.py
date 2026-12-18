"""Weekly rebalance on an Alpaca PAPER account for the QQQ-anchored strategy.

Safety:
- The base URL is hard-coded to Alpaca's paper endpoint. This module cannot place real trades.
- Keys come from environment variables only (ALPACA_API_KEY_ID, ALPACA_API_SECRET_KEY), never from files.
- Orders are only printed unless --execute is passed.
- Refuses to trade on stale data, unknown symbols, or weights that break the limits.
"""
import json
import os
from dataclasses import dataclass

import pandas as pd

from .anchored import AnchoredParams, target_weights

PAPER_URL = "https://paper-api.alpaca.markets"


@dataclass
class Order:
    symbol: str
    side: str            # "buy" or "sell"
    notional: float      # dollars; 0 with close_all=True means close the whole position
    close_all: bool = False


class SafetyError(Exception):
    pass


def latest_targets(prices, p: AnchoredParams, today=None, max_age_days=5, regime_ticker="QQQ"):
    """Target weights from the most recent completed week."""
    tw = target_weights(prices, p, regime_ticker)
    if tw.empty:
        raise SafetyError("no target weights computed")
    last = tw.index[-1]
    today = pd.Timestamp(today or pd.Timestamp.now(tz="America/New_York").date())
    if (today - last).days > max_age_days:
        raise SafetyError(f"latest signal {last.date()} is older than {max_age_days} days")
    w = tw.iloc[-1].fillna(0.0)
    return last, w[w > 1e-6]


def check_weights(w: pd.Series, p: AnchoredParams, allowed, regime_ticker="QQQ"):
    bad = set(w.index) - set(allowed)
    if bad:
        raise SafetyError(f"unknown symbols {sorted(bad)}")
    if w.sum() > 1.0001:
        raise SafetyError(f"weights sum to {w.sum():.3f} > 1")
    sleeve = w.drop(regime_ticker, errors="ignore")
    if (sleeve > p.max_single + 1e-6).any():
        raise SafetyError("a sleeve stock is above the single-stock cap")
    if sleeve.sum() > p.sleeve_weight + 1e-6:
        raise SafetyError("sleeve above its allocation")


def plan_orders(equity, positions: dict, targets: pd.Series, min_trade=5.0, min_trade_pct=0.02):
    """positions: symbol -> market value. Sells first, then buys.

    Skips trades smaller than max(min_trade, 2% of the account). Robinhood fractional orders start at $1."""
    threshold = max(min_trade, equity * min_trade_pct)
    sells, buys = [], []
    for sym, mv in positions.items():
        if targets.get(sym, 0.0) <= 0 and mv > 0:
            sells.append(Order(sym, "sell", 0.0, close_all=True))
    for sym, wt in targets.items():
        diff = equity * wt - positions.get(sym, 0.0)
        if abs(diff) < threshold:
            continue
        (buys if diff > 0 else sells).append(Order(sym, "buy" if diff > 0 else "sell", round(abs(diff), 2)))
    return sells + buys


class AlpacaPaper:
    def __init__(self, key=None, secret=None, base_url=PAPER_URL):
        if base_url != PAPER_URL:
            raise SafetyError("only the Alpaca paper endpoint is allowed")
        self.base = base_url
        key = key or os.environ.get("ALPACA_API_KEY_ID")
        secret = secret or os.environ.get("ALPACA_API_SECRET_KEY")
        if not key or not secret:
            raise SafetyError("set ALPACA_API_KEY_ID and ALPACA_API_SECRET_KEY")
        self.headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}

    def _req(self, method, path, body=None):
        import requests

        r = requests.request(method, self.base + path, headers=self.headers, json=body, timeout=30)
        if r.status_code >= 400:
            raise RuntimeError(f"Alpaca {method} {path} -> {r.status_code}: {r.text[:300]}")
        return r.json() if r.text else {}

    def account(self):
        return self._req("GET", "/v2/account")

    def positions(self):
        return {p["symbol"]: float(p["market_value"]) for p in self._req("GET", "/v2/positions")}

    def cancel_open_orders(self):
        return self._req("DELETE", "/v2/orders")

    def submit(self, o: Order):
        if o.close_all:
            return self._req("DELETE", f"/v2/positions/{o.symbol}")
        return self._req("POST", "/v2/orders", dict(symbol=o.symbol, notional=str(o.notional), side=o.side,
                                                   type="market", time_in_force="day"))


def rebalance(prices, p: AnchoredParams, allowed, broker=None, execute=False, today=None, log=print):
    signal_date, w = latest_targets(prices, p, today)
    check_weights(w, p, allowed)
    broker = broker or AlpacaPaper()
    acct = broker.account()
    if acct.get("trading_blocked") or acct.get("account_blocked"):
        raise SafetyError("account is blocked")
    equity = float(acct["equity"])
    positions = broker.positions()
    orders = plan_orders(equity, positions, w)
    summary = dict(signal_date=str(signal_date.date()), equity=equity, targets=w.round(4).to_dict(),
                   positions=positions, orders=[o.__dict__ for o in orders], executed=execute)
    log(json.dumps(summary, indent=2))
    if execute:
        broker.cancel_open_orders()
        for o in orders:
            broker.submit(o)
    return summary
