# BlockWest — Measuring performance

- 來源 URL: https://blockwest.co/learn/trading-performance-metrics-explained/
- 擷取日期: 2026-12-18
- 類型: 網頁文章（純文字／Markdown 擷取）
- 備註: 僅供研究存檔；內容與版權屬原作者，請以原始 URL 為準。

---

[Market Analysis Course](https://blockwest.co/learn/market-analysis-course/) _/_ Module 5: Statistics, system design and testing _/_ **Lesson 5.5** 38 of 61 [← 5.4](https://blockwest.co/learn/backtesting-explained/) [5.6 →](https://blockwest.co/learn/trading-journal-explained/)

...

# Measuring performance: expectancy, Sharpe ratio, drawdown and profit factor
The numbers that tell you whether a strategy or a track record is any good: expectancy, profit factor, CAGR, maximum drawdown, the Sharpe and Sortino ratios and the Calmar ratio. Lesson 5.5 of the BlockWest Market Analysis Course.

...

## Key takeaways
* Expectancy, win rate times average win minus loss rate times average loss, shows whether a system has an edge per trade.
* Return alone is not enough: measure it against volatility (Sharpe, Sortino) and against drawdown (Calmar).
* Maximum drawdown is the number that decides whether you can actually stick with a strategy.
* Judge any track record on enough trades, after costs, across different market regimes.
[BlockWest Market Analysis Course](https://blockwest.co/learn/market-analysis-course/) · Module 5: Statistics, system design and testing · Lesson 5.5

## Per-trade metrics
* **Win rate:** share of trades that make money. Meaningless alone.
* **Average win and average loss** , ideally in R-multiples (Lesson 1.6).
* **Expectancy:** (win rate x average win) – (loss rate x average loss). A 40% win rate with 3R winners and 1R losers gives 0.4 x 3 – 0.6 x 1 = **0.6R** per trade. Multiply by the number of trades for the expected total.
* **Profit factor:** gross profits / gross losses. 120R of wins against 60R of losses is 2.0.
Below 1.0 the system loses money.

## Portfolio metrics
| Metric | Formula | What it tells you |
| CAGR | (End value / start value)^(1 / years) – 1 | Compound annual growth rate |
| Maximum drawdown | Largest peak-to-trough fall in equity | The worst pain you would have endured |
| Sharpe ratio | (Return – risk-free rate) / volatility | Return per unit of total risk |
| Sortino ratio | (Return – risk-free rate) / downside deviation | Return per unit of harmful risk |
| Calmar ratio | CAGR / maximum drawdown | Return per unit of drawdown pain |
The Sharpe ratio, introduced by Nobel laureate William Sharpe, is the industry standard. A strategy returning 15% with 20% volatility while cash pays 4% has a Sharpe of (15 – 4) / 20 = 0.55. Because it uses volatility, it treats big upside months as “risk”, which is why Sortino is often preferred for trend-following and crypto strategies with lopsided gains.

## Reading a track record
* **Sample size:** 20 trades prove little. Hundreds of trades across regimes are more convincing.
* **After costs:** fees, spreads, slippage and funding included.
* **Drawdown versus return:** a 30% CAGR with a 70% drawdown is very hard to live through.
* **Consistency:** results spread across years and assets, not one lucky trade.
* **Comparison:** against simply holding the benchmark, such as the S&P 500 or bitcoin.

## Worked example: two strategies
Illustrative only. Strategy A: 25% CAGR, 45% volatility, 60% maximum drawdown, Sharpe about 0.47 with 4% cash. Strategy B: 14% CAGR, 15% volatility, 18% maximum drawdown, Sharpe about 0.67. A made more money, but B delivered more return per unit of risk and a drawdown most people could survive. With modest leverage, B could match A’s return with less pain, the core idea behind risk-adjusted thinking (Module 8).

...

## Key terms
* **Expectancy:** average expected result per trade
* **Profit factor:** gross profit divided by gross loss
* **Maximum drawdown:** largest peak-to-trough equity decline
* **Sharpe ratio:** excess return divided by volatility
