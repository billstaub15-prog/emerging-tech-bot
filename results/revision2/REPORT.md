# Revision 2 report: long-dated calls on top names, inverse_vol sizing, regime exit False

Start capital $10,000. Data 2018-01-02 to 2026-12-18. Option prices are Black-Scholes estimates (realized volatility x 1.15), not real quotes.

## Pass criteria

- [ ] Sharpe above QQQ out of sample
- [ ] Max drawdown no worse than 30%
- [x] At least 50 trades out of sample
- [ ] Holds up when parameters shift

## Performance

| period                    | who              | total_return   | cagr   | max_drawdown   |   sharpe |
|:--------------------------|:-----------------|:---------------|:-------|:---------------|---------:|
| 2018-2022 (tuning)        | Strategy         | 287.3%         | 31.2%  | -25.4%         |     1.25 |
| 2018-2022 (tuning)        | QQQ buy and hold | 73.9%          | 11.7%  | -35.1%         |     0.55 |
| 2023-2026 (out of sample) | Strategy         | 90.1%          | 17.6%  | -41.2%         |     0.65 |
| 2023-2026 (out of sample) | QQQ buy and hold | 157.1%         | 27.0%  | -22.8%         |     1.23 |
| 2022 crash                | Strategy         | -7.4%          | -7.5%  | -8.0%          |    -2.35 |
| 2022 crash                | QQQ buy and hold | -33.2%         | -33.5% | -34.8%         |    -1.1  |
| Full period               | Strategy         | 636.2%         | 25.0%  | -41.2%         |     0.92 |
| Full period               | QQQ buy and hold | 344.1%         | 18.1%  | -35.1%         |     0.81 |

## Shares leg only (options turned off), out of sample

total_return: 112.5%, cagr: 21.0%, max_drawdown: -23.8%, sharpe: 0.89

## Trades by leg, full period

| leg    |   trades |   win_rate |   avg_pnl |   total_pnl |   avg_return |
|:-------|---------:|-----------:|----------:|------------:|-------------:|
| call   |       98 |       0.34 |     61.59 |     6035.98 |         0.24 |
| shares |      340 |       0.42 |    169.38 |    57588.9  |         0.09 |

## Trades by leg, out of sample

| leg    |   trades |   win_rate |   avg_pnl |   total_pnl |   avg_return |
|:-------|---------:|-----------:|----------:|------------:|-------------:|
| call   |       64 |       0.28 |    -67.14 |    -4296.76 |         0.06 |
| shares |      178 |       0.42 |    220.18 |    39191.4  |         0.08 |

## Parameter sensitivity, out of sample

|   trend_sma |   momentum_days |   sharpe | cagr   | max_drawdown   |
|------------:|----------------:|---------:|:-------|:---------------|
|          40 |             105 |     0.61 | 15.7%  | -40.9%         |
|          40 |             126 |     0.77 | 21.3%  | -34.4%         |
|          40 |             147 |     0.66 | 18.1%  | -34.8%         |
|          50 |             105 |     0.61 | 16.3%  | -40.2%         |
|          50 |             126 |     0.65 | 17.6%  | -41.2%         |
|          50 |             147 |     0.57 | 15.0%  | -37.2%         |
|          60 |             105 |     0.78 | 24.0%  | -33.4%         |
|          60 |             126 |     0.82 | 25.7%  | -33.8%         |
|          60 |             147 |     0.57 | 15.2%  | -32.7%         |

## Orders blocked by risk limits: 580

| reason                             |   count |
|:-----------------------------------|--------:|
| account too small for one contract |     307 |
| drawdown pause                     |     117 |
| weekly loss stop                   |      66 |
| drawdown limit hit                 |      39 |
| minimum cash                       |      38 |
| total premium limit                |      13 |
