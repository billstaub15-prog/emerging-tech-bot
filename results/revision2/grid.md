# Variant grid (wide stock list)

Chosen by best 2018-2022 Sharpe with 2018-2022 max drawdown no worse than 30%. Out-of-sample columns were not used to choose.

| options                       | sizing      | regime_exit   |   is_sharpe | is_cagr   | is_maxdd   |   oos_sharpe | oos_cagr   | oos_maxdd   |
|:------------------------------|:------------|:--------------|------------:|:----------|:-----------|-------------:|:-----------|:------------|
| no options                    | equal       | False         |        1.08 | 28.4%     | -31.2%     |         0.75 | 23.2%      | -36.3%      |
| no options                    | equal       | True          |        1.08 | 28.0%     | -30.1%     |         0.71 | 21.4%      | -33.4%      |
| no options                    | inverse_vol | False         |        1.1  | 21.9%     | -25.5%     |         0.89 | 21.0%      | -23.8%      |
| no options                    | inverse_vol | True          |        1.06 | 20.7%     | -25.3%     |         0.89 | 20.9%      | -23.6%      |
| pullback calls + puts (v1)    | equal       | False         |        1.01 | 27.4%     | -41.8%     |         0.63 | 18.5%      | -36.3%      |
| pullback calls + puts (v1)    | equal       | True          |        0.98 | 26.1%     | -40.8%     |         0.62 | 17.5%      | -36.2%      |
| pullback calls + puts (v1)    | inverse_vol | False         |        1.11 | 23.9%     | -27.6%     |         0.75 | 17.8%      | -25.5%      |
| pullback calls + puts (v1)    | inverse_vol | True          |        1.08 | 22.8%     | -27.2%     |         0.74 | 17.5%      | -25.2%      |
| pullback calls only           | equal       | False         |        1.01 | 27.1%     | -38.0%     |         0.69 | 21.0%      | -36.3%      |
| pullback calls only           | equal       | True          |        0.99 | 26.1%     | -37.5%     |         0.66 | 19.2%      | -36.2%      |
| pullback calls only           | inverse_vol | False         |        1.13 | 24.0%     | -25.6%     |         0.83 | 20.4%      | -25.3%      |
| pullback calls only           | inverse_vol | True          |        1.08 | 22.5%     | -25.9%     |         0.84 | 20.6%      | -25.0%      |
| long-dated calls on top names | equal       | False         |        1.1  | 32.1%     | -41.2%     |         0.81 | 29.4%      | -38.7%      |
| long-dated calls on top names | equal       | True          |        1.07 | 30.9%     | -40.7%     |         0.61 | 18.3%      | -38.9%      |
| long-dated calls on top names | inverse_vol | False         |        1.25 | 31.2%     | -25.4%     |         0.65 | 17.6%      | -41.2%      |
| long-dated calls on top names | inverse_vol | True          |        1.04 | 24.5%     | -27.8%     |         0.64 | 16.5%      | -36.3%      |

Chosen: long-dated calls on top names, sizing=inverse_vol, regime_exit=False
