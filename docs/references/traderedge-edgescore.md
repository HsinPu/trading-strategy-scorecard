# TraderEdge — What Is EdgeScore

- 來源 URL: https://traderedge.app/blog/what-is-edgescore
- 擷取日期: 2026-12-18
- 類型: 網頁文章（純文字／Markdown 擷取）
- 備註: 僅供研究存檔；內容與版權屬原作者，請以原始 URL 為準。

---

# What Is EdgeScore? The Formula, and What a Good Profit Factor Actually Is | TraderEdge Blog
URL: https://traderedge.app/blog/what-is-edgescore
Published: 2026-12-08
Author: TraderEdge Team

What Is EdgeScore? The Formula, and What a Good Profit Factor Actually Is | TraderEdge Blog

# What Is EdgeScore? The Formula, and What a Good Profit Factor Actually Is

EdgeScore is TraderEdge's 0 to 100 strategy score. This page publishes the exact formula: how profit factor, maximum drawdown and sample size are weighted, how to read the score, and what a good profit factor is in the first place.

TraderEdge Team

Backtesting basics/ Dec 8, 2026/ 5 min read

Every backtest ends with a pile of numbers: win rate, profit factor, drawdown, expectancy, streaks. Comparing two versions of a strategy across ten metrics is slow, and it invites cherry-picking whichever metric improved. EdgeScore exists to make that comparison honest and fast: one score, computed the same way every time, from the three things that decide whether a result means anything. This page publishes the exact formula, because a score you cannot check is a score you should not trust.

## The formula

EdgeScore runs from 0 to 100 and is the sum of three weighted components:

| Component | Weight | How it scores | |---|---|---| | Profit factor | 35 points | 1.0 scores 0. 2.0 or above scores the full 35. Everything between scales linearly, so 1.5 scores 17.5. | | Maximum drawdown | 35 points | 10% or less scores the full 35. 100% scores 0. Everything between scales linearly, so a 55% drawdown scores 17.5. | | Sample size | 30 points | One point per trade, up to 100 trades. 30 trades scores 9. 100 or more scores the full 30. |

The total is clamped between 0 and 100. One special case: a sample with zero losing trades has no measurable profit factor, so it is treated as a profit factor of 2.0 and scores the full profit component. That is generous, and it is why the sample component matters: a flawless 8-trade sample still scores at most 35 + 35 + 2.4, and a flawless short sample is exactly the kind of result that falls apart at trade 40.

TraderEdge flags any score under 50 in the product itself, with the plain label "poor performing backtest". That threshold is not marketing. Reaching 50 requires at least two of the three components to be genuinely decent, and no single flattering metric can carry a bad backtest over the line by itself.

## A worked example

Take the sample from our step-by-step backtesting guide: 100 trades, 42% win rate, profit factor 1.30. Say its maximum drawdown was 18%.

- Profit factor: 35 × (1.30 − 1.0) = 10.5 points. A 1.30 profit factor is real but thin, and the score says so.
- Drawdown: 35 × (1 − (18 − 10) / 90) = 31.9 points. An 18% drawdown is survivable, and the score rewards that.
- Sample size: 100 trades = 30 points.

EdgeScore: 72.4. Read it as the formula reads it: a modest edge, taken with discipline, on a sample big enough to mean something. Now change one input. The same strategy at a 45% maximum drawdown loses about 10 drawdown points and lands near 62. The same profit factor over only 25 trades loses 22.5 sample points and lands near 50, on the edge of the poor flag. Both variants "have a 1.30 profit factor". The score separates them, which is the entire point.

## What is a good profit factor?

Profit factor is gross profit divided by gross loss. It is the first component of EdgeScore and the most quoted number in backtesting, so it deserves its own honest bands:

| Profit factor | Read | |---|---| | Below 1.0 | The strategy loses money. No other metric rescues this. | | 1.0 to 1.2 | Technically profitable, with no margin for real-world costs. Spread, slippage and a worse week can erase it. | | 1.2 to 1.5 | Workable, if it holds after costs, over 100+ trades, in more than one regime. | | 1.5 to 2.0 | Strong. This is the range a durable strategy usually lives in. | | 2.0 to 3.0 | Excellent on paper. Check the sample size and the costs before believing it. | | Above 3.0 | Investigate. On a decent sample this usually means fitted rules, missing costs or a handful of outlier winners carrying the result. |

Two qualifiers matter more than the bands. First, sample size: a 2.5 profit factor over 30 trades is a weaker claim than 1.35 over 300 trades, because the small sample has barely met the strategy's losing streaks yet. Second, regime: a profit factor earned in one trending year says little about the ranging year that follows. This is why EdgeScore gives sample size its own 30 points and why our guide to backtesting a forex strategy splits samples into hostile blocks instead of pooling them. A good profit factor is one that survives both qualifiers.

## How to use the score, and how not to

Use EdgeScore to compare two versions of the same strategy tested the same way: same pairs, same blocks, same rules for taking signals. The higher score is the better candidate for forward testing, and the component breakdown tells you why it won. Use it per block, not pooled: a strategy scoring 78, 74 and 41 across three regimes has a regime problem that a pooled 64 hides.

Do not use it as a pass mark on its own. The components are always displayed next to the score (win rate, profit factor, maximum drawdown and expectancy per trade), and a variant that wins on score while doubling the drawdown is a trade-off to make with open eyes, not a verdict. The score also says nothing about execution quality, spread realism or whether the rules were followed honestly during the test. Those are testing-discipline questions, and we cover the failure modes in backtesting mistakes that make your results lie. For the three component metrics defined and worked through on one sample, see profit factor, win rate and expectancy explained.

## Where you see it

Every saved backtest in TraderEdge carries its EdgeScore alongside the equity curve and the full stats, on every plan (the free plan shows limited EdgeScore analytics; paid plans show the full breakdown). Sessions save automatically, so the comparison between your baseline and your variant is always between two records kept the same way. The workflow is walked through in how to backtest on TraderEdge, and the plans are on the pricing page. If you want to see a score before you commit to anything, the interactive demo runs in your browser with no signup.

## Frequently asked questions

### What is EdgeScore?

EdgeScore is TraderEdge's single 0 to 100 score for a backtest or strategy. It combines three things: profit factor (35 points), maximum drawdown (35 points) and sample size (30 points). A score under 50 is flagged in the product as a poor performing backtest. The full formula is published on this page.

### How is EdgeScore calculated?

Profit factor is normalised from 1.0 (zero points) to 2.0 or above (full 35 points). Maximum drawdown is normalised from 10% or less (full 35 points) down to 100% (zero points). Sample size scores one point per trade up to 100 trades (full 30 points). The three are added and the total is clamped between 0 and 100.

### What is a good profit factor?

Above 1.0 a strategy made money. Between 1.2 and 2.0, measured after costs over at least 100 trades and across more than one market regime, is the realistic range for a strategy worth trading. Above 3.0 on a backtest usually means a small sample, missing costs or rules fitted to the past, and it should be investigated rather than celebrated.

### What is a good EdgeScore?

The product flags anything under 50 as poor. Scores in the 70s and above mean all three components are pulling their weight: a real profit factor, a drawdown under roughly 20% and a sample near or past 100 trades. Read the score per sample block, not pooled, and always read the three components underneath it before trusting it.

### Can a strategy game its EdgeScore?

It can inflate one component at a time, and the formula is built so that doing so costs the others. Cutting losers early to protect drawdown usually cuts profit factor. Trading more often to fill the sample component usually dilutes both. The score is a summary, and the underlying win rate, profit factor, drawdown and expectancy are always shown next to it for exactly this reason.

support@traderedge.app

© 2026 TraderEdge™. All rights reserved. TraderEdge provides backtesting and educational tools, not financial advice. Past performance, simulated or otherwise, does not guarantee future results.
