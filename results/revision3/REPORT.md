# Revision 3: QQQ-anchored (sma200, sleeve 25%, top 3)

Mostly QQQ, cash when QQQ is in a downtrend, plus an emerging-tech sleeve (wide list, inverse-volatility sizing). No options. Settings chosen on 2018-2022 Sharpe only. Idle cash earns 0% (conservative).

## Pass criteria

- [ ] Sharpe above QQQ out of sample
- [x] Max drawdown no worse than 30%
- [x] Smaller drawdown than QQQ out of sample

## Performance

| period                          | who              | total_return   | cagr   | max_drawdown   |   sharpe |
|:--------------------------------|:-----------------|:---------------|:-------|:---------------|---------:|
| 2018-2022 (tuning)              | Strategy         | 171.9%         | 22.2%  | -29.9%         |     0.96 |
| 2018-2022 (tuning)              | QQQ buy and hold | 73.9%          | 11.7%  | -35.1%         |     0.55 |
| 2023-2026 (out of sample)       | Strategy         | 148.6%         | 25.9%  | -20.5%         |     1.03 |
| 2023-2026 (out of sample)       | QQQ buy and hold | 157.1%         | 27.0%  | -22.8%         |     1.23 |
| 2020 Covid crash (Feb-Mar 2020) | Strategy         | -9.5%          | -34.4% | -29.9%         |    -0.62 |
| 2020 Covid crash (Feb-Mar 2020) | QQQ buy and hold | -1.4%          | -5.5%  | -28.6%         |     0.21 |
| 2022 bear market                | Strategy         | -15.1%         | -15.3% | -15.9%         |    -1.95 |
| 2022 bear market                | QQQ buy and hold | -33.2%         | -33.5% | -34.8%         |    -1.1  |
| Full period                     | Strategy         | 576.1%         | 23.8%  | -29.9%         |     0.99 |
| Full period                     | QQQ buy and hold | 344.1%         | 18.1%  | -35.1%         |     0.81 |

Rebalances with trades: 382 over the full period.

## All settings tested

| regime      |   sleeve |   top_n |   is_sharpe | is_cagr   | is_maxdd   |   oos_sharpe | oos_cagr   | oos_maxdd   |
|:------------|---------:|--------:|------------:|:----------|:-----------|-------------:|:-----------|:------------|
| none        |     0    |       3 |        0.57 | 11.8%     | -36.7%     |         1.24 | 26.4%      | -24.2%      |
| none        |     0.15 |       3 |        0.75 | 18.4%     | -40.1%     |         1.22 | 31.4%      | -29.5%      |
| none        |     0.15 |       5 |        0.71 | 17.0%     | -38.6%     |         1.24 | 31.1%      | -28.1%      |
| none        |     0.25 |       3 |        0.81 | 21.5%     | -43.6%     |         1.13 | 32.5%      | -33.5%      |
| none        |     0.25 |       5 |        0.75 | 19.2%     | -41.3%     |         1.19 | 33.2%      | -30.6%      |
| none        |     0.35 |       3 |        0.81 | 22.4%     | -45.4%     |         1.05 | 32.0%      | -35.7%      |
| none        |     0.35 |       5 |        0.78 | 21.4%     | -43.2%     |         1.13 | 34.6%      | -32.9%      |
| sma200      |     0    |       3 |        0.76 | 13.3%     | -26.4%     |         1.1  | 18.7%      | -15.6%      |
| sma200      |     0.15 |       3 |        0.91 | 18.8%     | -28.5%     |         1.09 | 24.0%      | -16.6%      |
| sma200      |     0.15 |       5 |        0.88 | 17.7%     | -28.6%     |         1.14 | 24.0%      | -16.9%      |
| sma200      |     0.25 |       3 |        0.96 | 22.2%     | -29.9%     |         1.03 | 25.9%      | -20.5%      |
| sma200      |     0.25 |       5 |        0.93 | 20.3%     | -30.0%     |         1.11 | 27.0%      | -18.2%      |
| sma200      |     0.35 |       3 |        0.96 | 23.2%     | -31.1%     |         0.97 | 26.3%      | -22.4%      |
| sma200      |     0.35 |       5 |        0.96 | 22.9%     | -31.5%     |         1.08 | 29.4%      | -20.9%      |
| sma200_band |     0    |       3 |        0.69 | 11.8%     | -27.9%     |         1.07 | 18.0%      | -15.6%      |
| sma200_band |     0.15 |       3 |        0.84 | 16.9%     | -29.9%     |         1.07 | 23.4%      | -17.3%      |
| sma200_band |     0.15 |       5 |        0.81 | 15.9%     | -29.9%     |         1.11 | 23.3%      | -16.9%      |
| sma200_band |     0.25 |       3 |        0.89 | 20.0%     | -31.4%     |         1.01 | 25.3%      | -21.2%      |
| sma200_band |     0.25 |       5 |        0.86 | 18.3%     | -31.2%     |         1.09 | 26.3%      | -18.4%      |
| sma200_band |     0.35 |       3 |        0.89 | 20.9%     | -32.5%     |         0.95 | 25.7%      | -23.2%      |
| sma200_band |     0.35 |       5 |        0.89 | 20.7%     | -32.9%     |         1.06 | 28.6%      | -20.9%      |
