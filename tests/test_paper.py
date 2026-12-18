import pandas as pd
import pytest

from rhbot.anchored import AnchoredParams
from rhbot.paper import AlpacaPaper, SafetyError, check_weights, plan_orders, rebalance
from tests.test_backtest import synthetic_prices


class FakeBroker:
    def __init__(self, equity=10_000, positions=None):
        self.equity, self.pos, self.sent = equity, positions or {}, []

    def account(self):
        return {"equity": str(self.equity)}

    def positions(self):
        return dict(self.pos)

    def cancel_open_orders(self):
        pass

    def submit(self, o):
        self.sent.append(o)


def test_live_endpoint_refused():
    with pytest.raises(SafetyError):
        AlpacaPaper("k", "s", base_url="https://api.alpaca.markets")


def test_plan_orders_sells_first_and_skips_small():
    t = pd.Series({"QQQ": 0.75, "AAA": 0.10})
    orders = plan_orders(10_000, {"QQQ": 7_480, "OLD": 500}, t)
    assert orders[0].symbol == "OLD" and orders[0].close_all
    assert [o.symbol for o in orders] == ["OLD", "AAA"]       # QQQ diff $20 is below threshold
    assert orders[1].side == "buy" and orders[1].notional == 1000.0


def test_check_weights_rejects_bad_targets():
    p = AnchoredParams()
    with pytest.raises(SafetyError):
        check_weights(pd.Series({"QQQ": 0.75, "XYZ1": 0.25}), p, allowed=["QQQ"])
    with pytest.raises(SafetyError):
        check_weights(pd.Series({"QQQ": 0.70, "AAA": 0.30}), p, allowed=["QQQ", "AAA"])


def test_rebalance_dry_run_places_nothing():
    prices = synthetic_prices()
    b = FakeBroker()
    s = rebalance(prices, AnchoredParams(min_avg_volume=0), allowed=list(prices["close"].columns),
                  broker=b, execute=False, today=prices["close"].index[-1], log=lambda *_: None)
    assert b.sent == [] and s["executed"] is False


def test_rebalance_stale_data_refused():
    prices = synthetic_prices()
    with pytest.raises(SafetyError):
        rebalance(prices, AnchoredParams(), allowed=list(prices["close"].columns), broker=FakeBroker(),
                  today=prices["close"].index[-1] + pd.Timedelta(days=30), log=lambda *_: None)


def test_proposal_markdown_lists_trades():
    from propose_orders import to_markdown
    t = pd.Series({"QQQ": 0.75, "AAA": 0.10})
    orders = plan_orders(10_000, {"OLD": 500}, t)
    md = to_markdown("2026-12-18", 10_000, True, t, pd.Series({"QQQ": 600.0, "AAA": 50.0}), orders)
    assert "Dry run" in md and "SELL OLD: entire position" in md and "BUY QQQ: $7,500.00" in md
