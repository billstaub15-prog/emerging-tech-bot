# Backtest report

Start capital $10,000. Data 2018-01-02 to 2026-12-18. Option prices are Black-Scholes estimates (realized volatility x 1.15), not real quotes.

## Pass criteria

- [ ] Sharpe above QQQ out of sample
- [ ] Max drawdown no worse than 30%
- [x] At least 50 trades out of sample
- [ ] Holds up when parameters shift

## Performance

| period                    | who              | total_return   | cagr   | max_drawdown   |   sharpe |
|:--------------------------|:-----------------|:---------------|:-------|:---------------|---------:|
| 2018-2022 (tuning)        | Strategy         | 189.6%         | 23.7%  | -25.9%         |     1.09 |
| 2018-2022 (tuning)        | QQQ buy and hold | 73.9%          | 11.7%  | -35.1%         |     0.55 |
| 2023-2026 (out of sample) | Strategy         | 267.0%         | 38.9%  | -33.5%         |     1.07 |
| 2023-2026 (out of sample) | QQQ buy and hold | 157.1%         | 27.0%  | -22.8%         |     1.23 |
| 2022 crash                | Strategy         | -7.1%          | -7.2%  | -13.4%         |    -0.95 |
| 2022 crash                | QQQ buy and hold | -33.2%         | -33.5% | -34.8%         |    -1.1  |
| Full period               | Strategy         | 962.8%         | 30.2%  | -33.5%         |     1.05 |
| Full period               | QQQ buy and hold | 344.1%         | 18.1%  | -35.1%         |     0.81 |

## Shares leg only (options turned off), out of sample

total_return: 244.5%, cagr: 36.7%, max_drawdown: -31.9%, sharpe: 1.04

## Trades by leg, full period

| leg    |   trades |   win_rate |   avg_pnl |   total_pnl |   avg_return |
|:-------|---------:|-----------:|----------:|------------:|-------------:|
| call   |       34 |       0.41 |    -90.08 |    -3062.69 |         0.14 |
| put    |       18 |       0.5  |    -42.4  |     -763.22 |        -0.09 |
| shares |      227 |       0.45 |    442.49 |   100446    |         0.11 |

## Trades by leg, out of sample

| leg    |   trades |   win_rate |   avg_pnl |   total_pnl |   avg_return |
|:-------|---------:|-----------:|----------:|------------:|-------------:|
| call   |       12 |       0.25 |   -289.01 |    -3468.08 |         0.07 |
| put    |        2 |       0    |   -446.05 |     -892.09 |        -0.4  |
| shares |      125 |       0.42 |    656.19 |    82023.2  |         0.11 |

## Parameter sensitivity, out of sample

|   trend_sma |   momentum_days |   sharpe | cagr   | max_drawdown   |
|------------:|----------------:|---------:|:-------|:---------------|
|          40 |             105 |     1.19 | 42.5%  | -31.2%         |
|          40 |             126 |     1.21 | 46.0%  | -30.9%         |
|          40 |             147 |     1.3  | 58.5%  | -39.1%         |
|          50 |             105 |     1.15 | 41.7%  | -29.8%         |
|          50 |             126 |     1.07 | 38.9%  | -33.5%         |
|          50 |             147 |     1.31 | 53.2%  | -31.1%         |
|          60 |             105 |     1.32 | 51.2%  | -26.9%         |
|          60 |             126 |     0.82 | 25.2%  | -31.4%         |
|          60 |             147 |     1.32 | 55.2%  | -27.7%         |

## Orders blocked by risk limits: 374

| reason                             |   count |
|:-----------------------------------|--------:|
| minimum cash                       |     172 |
| drawdown pause                     |      87 |
| weekly loss stop                   |      44 |
| account too small for one contract |      41 |
| drawdown limit hit                 |      30 |
