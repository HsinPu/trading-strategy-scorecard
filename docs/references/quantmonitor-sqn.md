# QuantMonitor — System Quality Number (SQN)

- 來源 URL: https://quantmonitor.net/system-quality-number-sqn/
- 擷取日期: 2026-12-18
- 類型: 網頁文章（純文字／Markdown 擷取）
- 備註: 僅供研究存檔；內容與版權屬原作者，請以原始 URL 為準。

---

# System Quality Number (SQN): Formula and What’s a Good Value
## What is a good System Quality Number (SQN)?
**A good System Quality Number (SQN) is 2.5 or higher, measured over at least 100 trades.** Below about 1.6 the edge is weak or hard to tell apart from random; 2.5–2.9 is good, 3.0–5.0 is excellent, and a genuine reading above 7 is rare enough that you should double-check for overfitting.
| SQN | Van Tharp rating | What it means |
| Below 1.6 | Poor | Weak edge, or hard to distinguish from random |
| 1.6 – 1.9 | Below average | Tradeable but shaky |
| 2.0 – 2.4 | Average | A workable system |
| 2.5 – 2.9 | Good | A solid, reliable system |
| 3.0 – 5.0 | Excellent | Strong, consistent edge |
| 5.0 – 6.9 | Superb | Rare |
| 7.0 and above | “Holy grail” | Verify carefully for overfitting |
You need at least 30 trades for any signal and 100+ for the ratings to apply reliably.

## The SQN formula
System Quality Number (SQN) formula: expectancy in R divided by the standard deviation of R, times the square root of N (trades capped at 100)
SQN = (Expectancy in R / Standard deviation of R) × √N, where N = min(number of trades, 100).
In words, the System Quality Number takes your [R-expectancy](https://quantmonitor.net/r-expectancy/) (the average result per trade in units of risk), divides it by how much those per-trade results vary, and scales it by the square root of the number of trades. Van Tharp caps N at 100 so a system cannot inflate its score simply by taking more trades — this cap is what makes the rating table meaningful, and most glossary pages leave it out.

## SQN in StrategyQuant
StrategyQuant reports SQN in its databank and ranking, and it is one of the metrics we optimise toward when building robust strategies, because it rewards consistency rather than a few lucky trades. New to the software? See our guide to [trialling StrategyQuant for free](https://quantmonitor.net/strategyquant-trial/) .

...

## Frequently asked questions
### How is SQN different from R-expectancy?
[R-expectancy](https://quantmonitor.net/r-expectancy/) is the average result per trade in units of risk. SQN builds on it by also factoring in the consistency of those results (their standard deviation) and the sample size, so it rewards steady edges over lucky ones.

...

### Can SQN be negative?
Read SQN alongside [R-expectancy](https://quantmonitor.net/r-expectancy/) , [profit factor](https://quantmonitor.net/profit-factor/) , [the Sharpe ratio](https://quantmonitor.net/sharpe-ratio-understanding-using-investing-decisions/) and [Z-score](https://quantmonitor.net/z-score/) , and see how our strategies perform on real money in the [live trading portfolio](https://quantmonitor.net/blog/) .

## Your move: hold your systems to a number
Here's the challenge: stop judging a strategy by its equity curve and start judging it by its SQN, measured over at least 100 trades. Anything under about 1.6 is barely distinguishable from random; a solid, tradeable edge starts around 2.5. Run the number on your own systems — and only trade the ones that clear the bar.

...

### Get Free Resources
#### Latest Post
6. 9. 2026 No Comments
[](https://quantmonitor.net/learning-how-walk-forward-analysis-separates-skill-from-illusion/)
[Learning How Walk-Forward Analysis Separates Skill from Illusion](https://quantmonitor.net/learning-how-walk-forward-analysis-separates-skill-from-illusion/)

...

Trading involves substantial risk and may result in the loss of some or all invested capital. Past performance, backtests, simulations, demo results and individual user experiences are not indicative of future results. Individual results vary.
