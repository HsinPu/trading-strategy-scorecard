# TraderEdge — Profit Factor, Win Rate & Expectancy

- 來源 URL: https://traderedge.app/blog/profit-factor-win-rate-expectancy
- 擷取日期: 2026-12-18
- 類型: 網頁文章（純文字／Markdown 擷取）
- 備註: 僅供研究存檔；內容與版權屬原作者，請以原始 URL 為準。

---

# Profit Factor, Win Rate & Expectancy Explained (With Worked Examples) | TraderEdge Blog
URL: https://traderedge.app/blog/profit-factor-win-rate-expectancy
Published: 2026-12-11
Author: TraderEdge Team

Profit Factor, Win Rate & Expectancy Explained (With Worked Examples) | TraderEdge Blog

# Profit Factor, Win Rate & Expectancy Explained (With Worked Examples)

Win rate, profit factor and expectancy are three views of the same trade record, and any one of them alone will mislead you. This hub defines each one, shows the formulas, and works one 100-trade sample all the way through.

TraderEdge Team

Backtesting basics/ Dec 11, 2026/ 5 min read

Every backtest report leads with the same three numbers, and most traders read exactly one of them: whichever is biggest. That is how a 70% win rate that loses money gets traded live, and how a 42% win rate that makes money gets abandoned in testing. Win rate, profit factor and expectancy are not three separate judgements. They are three arithmetic views of one trade record, and each one hides something the other two expose. This page defines all three, works one sample through all of them, and shows the two failure shapes to watch for.

## The three definitions

| Metric | Formula | What it actually tells you | |---|---|---| | Win rate | Winning trades ÷ all trades | How often you win. Nothing about how much. | | Profit factor | Gross profit ÷ gross loss | How many dollars (or R) the wins produced for each 1 the losses took. | | Expectancy | (Win rate × average win) − (loss rate × average loss) | The average result of one trade, in money or in R. |

Work in R wherever you can. R is the amount risked on a trade, so a result stated in R is comparable across pairs, position sizes and account sizes, while a result stated in dollars mostly describes how big you traded. Every example on this page is in R for that reason.

## One sample, worked all the way through

Take the sample from our step-by-step backtesting guide: 100 trades, 42 wins with an average win of 1.8R, 58 losses of 1R each.

- Win rate: 42 ÷ 100 = 42%. Read alone, it sounds like a strategy that is wrong most of the time, because it is.
- Profit factor: (42 × 1.8) ÷ (58 × 1.0) = 75.6 ÷ 58 = 1.30. The wins produced $1.30 for every $1 the losses took.
- Expectancy: (0.42 × 1.8) − (0.58 × 1.0) = 0.756 − 0.58 = +0.176R per trade, roughly +17.6R across the sample.

Same record, three readings. The win rate is the least informative of the three, and it is the one most traders quote. The strategy makes money because its average win is 1.8 times its average loss, and that asymmetry, not the hit rate, is the edge. Our EdgeScore page goes deeper on profit factor bands specifically: 1.2 to 2.0 over 100+ trades, after costs, is the realistic range for a strategy worth trading, and anything above 3.0 gets investigated, not celebrated.

## The trap: a high win rate that loses money

Now the mirror image. A scalping style wins 70% of its trades, with an average win of 0.4R and an average loss of 1R, because the stop is far and the target is near:

- Win rate: 70%. It feels excellent to trade.
- Profit factor: (70 × 0.4) ÷ (30 × 1.0) = 28 ÷ 30 = 0.93. Below 1.0: the sample lost money.
- Expectancy: (0.70 × 0.4) − (0.30 × 1.0) = 0.28 − 0.30 = −0.02R per trade.

Seventy percent winners, and the account shrinks. This is not a contrived shape: it is the natural result of cutting winners early and letting losers run to the stop, and it survives casual inspection precisely because the win rate looks strong. The break-even arithmetic exposes it instantly. At an average win of 0.4R against an average loss of 1R, the strategy needs to win more than 71% of its trades just to stand still before costs. It wins 70%. There is no version of position sizing that rescues a negative expectancy; sizing only changes how fast the result arrives.

## What none of the three numbers shows you

All three are blind to the path. Two strategies with identical win rate, profit factor and expectancy can have completely different maximum drawdowns, because drawdown depends on the order the wins and losses arrived in, and none of these formulas looks at order. A strategy whose losses cluster into one 18% drawdown is a different live proposition from one whose worst stretch was 6%, even when every headline number matches. That is why drawdown carries equal weight with profit factor in EdgeScore, and why the backtesting mistakes catalogue treats a pooled, order-blind read as one of the standard ways results lie.

Sample size is the second blind spot. Every formula on this page gets more reliable as the sample grows and is close to meaningless when it is small: 30 trades have barely met a strategy's losing streaks, let alone its bad regime. The working rules are unglamorous. Require roughly 100 trades before quoting any of the three numbers as a finding. Split the sample into blocks by period or regime and require expectancy to be positive and profit factor above your gate in every block, not just pooled. Then stress the parameters and add real costs, in that order, before believing any of it. The full method is in how to backtest a forex strategy.

## Reading the three together: a checklist

1. Expectancy first. If it is not positive after costs, stop. No other number on the page can rescue the strategy.
2. Profit factor for margin. 1.2 to 1.5 is workable, 1.5 to 2.0 is strong, above 3.0 is a prompt to audit the test, not to size up.
3. Win rate for temperament. It tells you what trading the strategy feels like: a 42% win rate means long stretches of being wrong, and a trader who cannot sit through them will not collect the expectancy the formula promises.
4. Drawdown and sample size before any of it counts. Under 100 trades, or a drawdown you could not actually sit through live, and the other three numbers are a draft, not a result.

Every saved backtest in TraderEdge reports win rate, profit factor, expectancy and maximum drawdown side by side, with the sample size on the same screen, and compresses the profitability, risk and consistency judgement into EdgeScore for comparing two versions of a strategy tested the same way. The workflow is walked through in how to backtest on TraderEdge, and the interactive demo runs in your browser with no signup if you want to see a real report before committing to anything.

## Frequently asked questions

### What is profit factor in trading?

Profit factor is gross profit divided by gross loss over a sample of trades. Above 1.0 the sample made money. Between 1.2 and 2.0, measured after costs over at least 100 trades, is the realistic range for a strategy worth trading. Above 3.0 on a backtest usually means a small sample, missing costs or fitted rules, and should be investigated rather than celebrated.

### What is expectancy in trading?

Expectancy is the average result per trade: (win rate x average win) minus (loss rate x average loss). In R terms, a strategy with a 42% win rate, an average win of 1.8R and an average loss of 1R has an expectancy of +0.176R per trade, roughly +17.6R over a 100-trade sample. Positive expectancy in every sample block, not just pooled, is the test that matters.

### What is a good win rate for a trading strategy?

There is no good win rate on its own, because win rate ignores the size of wins and losses. A 70% win rate with an average win of 0.4R and an average loss of 1R loses money (expectancy -0.02R, profit factor 0.93). A 42% win rate with an average win of 1.8R makes money (expectancy +0.176R, profit factor 1.30). Judge win rate only next to the average win and loss it came with.

### How many trades do I need before these numbers mean anything?

Treat anything under about 100 trades as provisional. A profit factor of 2.0 over 30 trades in one favourable period usually means the sample has not met the strategy's losing streaks yet. Split larger samples into blocks by period or regime and require the numbers to hold in every block, not just on average.

### What is the difference between profit factor and expectancy?

Profit factor is a ratio (gross profit over gross loss) and says nothing about how many trades produced it. Expectancy is an average per trade and says nothing about the path, in particular the drawdown. Read them together, with maximum drawdown and sample size, which is exactly the combination TraderEdge compresses into EdgeScore.

support@traderedge.app

© 2026 TraderEdge™. All rights reserved. TraderEdge provides backtesting and educational tools, not financial advice. Past performance, simulated or otherwise, does not guarantee future results.
