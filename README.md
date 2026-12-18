# Emerging-tech momentum bot

Weekly rules-based strategy on ~20 emerging-tech stocks: shares of the strongest trends,
calls on pullbacks in the top names, puts on breakdowns when QQQ is below its 200-day average.
Plan: backtest -> Alpaca paper trading -> Robinhood dry run -> small live via Robinhood's agentic account.

No credentials, passwords or account numbers belong in this repo.

## Layout

- `rhbot/config.py` – universe, signal parameters, risk limits (every number in the plan)
- `rhbot/signals.py` – weekly signal rules, computed from data up to the signal date only
- `rhbot/risk.py` – risk checks shared by the backtest and (later) the live order proposer
- `rhbot/options_model.py` – Black-Scholes estimates for option prices
- `rhbot/backtest.py` – daily event loop: signals at Friday close, fills at Monday open
- `run_backtest.py` – full run, out-of-sample split, sensitivity grid, writes `results/REPORT.md`

## Run

```
pip install -r requirements.txt
python -m pytest -q
python run_backtest.py          # downloads daily prices with yfinance, caches to data_cache/
```

## Known limits of the backtest

- Option prices are modeled (realized vol x 1.15), not historical quotes. Real option data (e.g. Alpaca, from Feb 2024) is the next step.
- The universe is today's list of emerging-tech names, so it is biased toward winners (survivorship bias).
- Earnings dates are not modeled; live trading will close options before earnings.
- Option exits are checked at each close and filled the next open.
