"""Strategy parameters and risk limits. Every number in the plan lives here."""
from dataclasses import dataclass, field

UNIVERSE = [
    # AI chips and hardware
    "NVDA", "AMD", "AVGO", "TSM", "ARM", "MU", "SMCI",
    # AI and cloud software
    "PLTR", "SNOW", "CRWD", "NET", "SHOP", "SOUN",
    # Autonomy, robotics, surgical robots
    "TSLA", "SYM", "ISRG",
    # Quantum
    "IONQ", "RGTI",
    # Space
    "RKLB", "ASTS",
]

# Emerging-tech names that were popular at some point since 2017 and later faded.
# Added to cut hindsight bias: the original list only holds names we now know did well.
# Still missing: names that were delisted or went bankrupt (no price history available).
FADED = [
    "SPCE", "PLUG", "FSLY", "ZM", "PTON", "U", "AI", "PATH", "LCID", "NIO",
    "DOCU", "TWLO", "ENPH", "SEDG", "CRSP", "BB", "OKTA", "TDOC", "QS", "CHPT",
    "BLNK", "XYZ", "SNAP", "PINS", "UPST", "AFRM", "BIDU",
]
WIDE_UNIVERSE = UNIVERSE + FADED
REGIME_TICKER = "QQQ"


@dataclass
class Params:
    start_cash: float = 10_000.0

    # Signals
    momentum_days: int = 126          # about 6 months
    trend_sma: int = 50
    regime_sma: int = 200
    core_top_n: int = 5               # buy the top 5
    core_keep_n: int = 8              # keep while still in the top 8
    min_avg_volume: float = 2_000_000
    call_candidates: int = 2          # top 2 names are eligible for calls
    pullback_min: float = -0.08       # 5-day return between -8% ...
    pullback_max: float = -0.03       # ... and -3%

    # Downturns and sizing
    regime_exit: bool = False         # sell all shares when QQQ is below its 200-day average
    sizing: str = "equal"             # "equal" or "inverse_vol"
    base_weight: float = 0.12         # inverse_vol: weight of a stock at ref_vol
    ref_vol: float = 0.40

    # Options
    enable_calls: bool = True
    enable_puts: bool = True
    call_require_pullback: bool = True
    call_exit_on_rule: bool = False   # also close a call when its stock leaves the core list
    option_dte: int = 52              # calendar days at entry (45 to 60 window)
    call_dte: int = 52
    call_exit_dte: int = 21
    call_delta: float = 0.60
    put_delta: float = -0.50
    take_profit: float = 1.00         # +100% premium
    stop_loss: float = -0.50          # -50% premium
    exit_dte: int = 21
    iv_markup: float = 1.15           # implied vol = realized vol x markup
    iv_floor: float = 0.20
    risk_free: float = 0.04

    # Sizing
    core_max_alloc: float = 0.60      # all shares together
    call_premium_pct: float = 0.03    # premium per call trade, of account
    put_premium_pct: float = 0.02     # premium per put trade, of account

    # Costs
    stock_slippage: float = 0.0005    # 0.05%
    option_half_spread: float = 0.05  # pay 5% of premium each way (10% spread)
    option_fee_per_contract: float = 0.03

    # Risk limits
    max_total_premium: float = 0.15
    max_single_position: float = 0.15
    min_cash: float = 0.25
    weekly_loss_stop: float = 0.05
    drawdown_pause: float = 0.15
    pause_weeks: int = 4
    max_orders_per_week: int = 10

    universe: list = field(default_factory=lambda: list(UNIVERSE))
