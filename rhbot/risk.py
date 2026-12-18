"""Risk limits. Shared by the backtest and the live order proposer: an order that fails is dropped."""
from dataclasses import dataclass

from .config import Params


@dataclass
class AccountState:
    equity: float
    cash: float
    peak_equity: float
    last_week_equity: float
    premium_held: float          # market value of open options
    position_values: dict        # name -> market value of shares
    paused_weeks_left: int = 0


def entries_allowed(acct: AccountState, p: Params):
    """Return (allowed, reason). Exits are always allowed."""
    if acct.paused_weeks_left > 0:
        return False, "drawdown pause"
    if acct.equity < acct.peak_equity * (1 - p.drawdown_pause):
        return False, "drawdown limit hit"
    if acct.last_week_equity > 0 and acct.equity < acct.last_week_equity * (1 - p.weekly_loss_stop):
        return False, "weekly loss stop"
    return True, ""


def check_stock_buy(acct: AccountState, name, value, p: Params):
    held = acct.position_values.get(name, 0.0)
    if held + value > acct.equity * p.max_single_position + 1e-6:
        return False, "single position limit"
    if acct.cash - value < acct.equity * p.min_cash - 1e-6:
        return False, "minimum cash"
    return True, ""


def check_option_buy(acct: AccountState, cost, p: Params):
    if acct.premium_held + cost > acct.equity * p.max_total_premium + 1e-6:
        return False, "total premium limit"
    if acct.cash - cost < acct.equity * p.min_cash - 1e-6:
        return False, "minimum cash"
    return True, ""
