# StrategyQuant — Ranking (Fitness)

- 來源 URL: https://strategyquant.com/doc-new/ranking/
- 擷取日期: 2026-12-18
- 類型: 網頁文章（純文字／Markdown 擷取）
- 備註: 僅供研究存檔；內容與版權屬原作者，請以原始 URL 為準。

---

# Ranking - StrategyQuant
URL: https://strategyquant.com/doc-new/ranking/
Published: 2017-11-23

Ranking - StrategyQuant

# Documentation & User Guides

Learn the basics, or refine your skills with tutorials designed to inspire.

Last updated on 23. 11. 2017 by Kornel Mazur

# Ranking

Page contents

Settings → Ranking

The Ranking tab controls how StrategyQuant X evaluates, filters, and stores generated strategies based on their performance metrics. It governs fitness calculation, databank population, and automated filtering rules.

Maximum Strategies to Store in Databank

- Sets the upper limit of strategies retained in the databank.
- StrategyQuant may generate thousands of strategies per hour; this setting ensures only the top performers are saved.

Stop Generation When

- Choose whether the build process: 

- Stops automatically when the databank is full, or
- Continues indefinitely until manually stopped

What is Fitness?

Fitness is a normalized score (range: 0 to 1) used to represent the quality of a strategy. It is derived from backtest results using selected performance criteria.

Use (Main Data Backtest / Cross Checks)

- Choose the data source for fitness evaluation: 

- Main Data (default): Fitness is computed from a single-symbol backtest.
- Portfolio: Fitness is computed across all symbols if using multi-symbol testing. Falls back to main data if no additional datasets are defined.

Determine Best Strategies By

- Select from predefined metrics (e.g., Profit Factor, Net Profit, Return/Drawdown Ratio), or
- Create a custom fitness formula by combining multiple metrics with individual weights.

Caution: Overcomplicating the fitness function may result in conflicting objectives and suboptimal selection.

3. Strategy Filtering Conditions

Used to automatically discard strategies that don’t meet minimum performance criteria.

Automatic Filters

- Quickly eliminate: 

- Strategies with zero trades
- Unprofitable strategies
- Strategies with no filled orders
- Designed for rapid dismissal of obviously invalid results.

Custom Filters

- Define user-specific rules using logical conditions.
- Filters can evaluate results in: 

- In Sample (IS)
- Out of Sample (OOS)
- Robustness Tests (RT)
- Portfolio results (P)

Supported result types:

- Money, Percent, or Pips
- Evaluated independently for Long, Short, or combined trade directions

Example:

Dismiss all strategies where Net Profit (OOS) < 0 and Avg. Trades Per Month (IS) <= 2

## Fit Strategy to Existing Portfolio

Fit Strategy to Existing Portfolio is a feature introduced in StrategyQuant X Build 130 that enables you to evaluate new strategies in the context of an existing strategy portfolio. The goal is to identify strategies that not only perform well individually but also complement your current portfolio by improving overall performance and reducing correlation.

### Overview

This feature allows you to:

- Compute fitness of new strategies based on how they impact your existing portfolio
- Filter out correlated strategies to avoid redundancy and improve diversification

This functionality is particularly valuable for users managing multi-strategy portfolios and seeking to maintain robust, diversified performance profiles.

### How to Use the Feature

1. Access the Configuration

- Navigate to Settings → Ranking tab in the Builder module.
- Ensure you are using a StrategyQuant version Build 130 or later.
- Locate the Existing Portfolio databank and load your existing strategies into it.
2. Load Existing Strategies

- Import several previously developed or selected strategies into the Existing Portfolio databank.
- These will be used as the reference portfolio against which new strategies will be evaluated.

### Compute Fitness Based on Existing Portfolio

To calculate a new strategy’s fitness based on how it fits into your existing portfolio:

1. Open Fitness Configuration in the Builder settings.
2. Set Use = Existing Portfolio.

This setting triggers a portfolio simulation, combining the newly generated strategy with the existing portfolio, and computes fitness metrics based on the combined portfolio performance.

This allows you to prioritize strategies that enhance the overall portfolio, rather than selecting those that perform well in isolation.

### Dismiss Correlated Strategies

To avoid adding strategies that are highly correlated with your existing ones:

1. Scroll to the bottom of the Filtering Conditions section.
2. Enable the correlation filter under the Fit Strategy to Portfolio section.
3. Configure the filter by setting: 

- Maximum allowed correlation threshold
- Correlation type (e.g., Profit/Loss by day, week, or month)
- Additional parameters such as the minimum number of overlapping data points

When active, this filter compares each newly generated strategy to all strategies in your Existing Portfolio databank. If the correlation exceeds the defined threshold, the strategy is automatically discarded.

This functionality helps you maintain a balanced and uncorrelated portfolio, which is critical for reducing risk and avoiding performance clustering across strategies.
