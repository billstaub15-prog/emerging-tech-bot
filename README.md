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

## Robinhood dry run (weekly, places nothing)

Every Monday before the open, the "Weekly Robinhood dry run" workflow runs `propose_orders.py` and shows the
trades it would place on the run page (Actions tab > latest run > Summary). Keep `robinhood_account.json` in step
with the agentic account: account size and dollars held per symbol. No logins or account numbers go in it.

## Alpaca paper trading (optional, manual only)

`paper_trade.py` rebalances an **Alpaca paper account** weekly to the revision 3 targets. The broker URL is
hard-coded to Alpaca's paper endpoint, so it cannot place real trades.

Setup:
1. Create a free account at alpaca.markets, open the Paper account, and generate API keys.
2. In this GitHub repo: Settings > Secrets and variables > Actions > New repository secret. Add
   `ALPACA_API_KEY_ID` and `ALPACA_API_SECRET_KEY`. Never paste keys into code or chat.
3. Actions tab > "Weekly paper trade" > Run workflow (leave "execute" off) for a dry run.

The schedule then runs every Monday at 13:15 UTC and places paper orders that fill at the open.
Each run's targets and orders are saved as a downloadable artifact on the run page.
