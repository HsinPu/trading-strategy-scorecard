# Quant Memo — Walk-Forward Efficiency Ratio

- 來源 URL: https://quantmemo.com/concepts/walk-forward-efficiency-ratio
- 擷取日期: 2026-12-18
- 類型: 網頁文章（純文字／Markdown 擷取）
- 備註: 僅供研究存檔；內容與版權屬原作者，請以原始 URL 為準。

---

# Walk-Forward Efficiency Ratio
[research-backtesting](https://quantmemo.com/tags/research-backtesting) [overfitting-validation](https://quantmemo.com/tags/overfitting-validation) [walk-forward-analysis](https://quantmemo.com/tags/walk-forward-analysis) [backtesting](https://quantmemo.com/tags/backtesting)
Beginner Advanced
The walk-forward efficiency ratio asks one simple question: how much of the good result from tuning a strategy survives on new data?

## Practice on old data, test on new data
A trading strategy has settings, like how quickly it reacts to price moves. You pick the settings that worked best on one stretch of past prices. That stretch is the **in-sample** period, the data you learned from.
Then you freeze those settings and run them on the next stretch of prices, which they have never seen. That is the **out-of-sample** period. Slide the window forward and repeat the whole process many times. This is **walk-forward testing** .

...

The walk-forward efficiency ratio measures how much of the greenhouse height survived the move outdoors. It compares the growth on the test data with the growth on the practice data.

...

## Two averages, one ratio
Enter the average yearly return on the practice (in-sample) periods and on the new (out-of-sample) periods.
Practice-period return a year 22% New-period return a year 9%
Efficiency ratio
41%
Profit a year on practice data Profit a year on new data

...

The curve shows the efficiency ratio for every possible new-period return, with the practice-period return set by the slider.
Practice-period return a year 22%
efficiency ratio
Ratio at a 9% new-period return
41%
New return needed for 100%
22%

...

## What the ratio does not tell you
**A high ratio is not proof that the strategy works.** It only says the strategy held up on the test periods. Those periods can be lucky too, so the ratio is a screen, not a verdict.

...

Efficiency ratio
New-data result divided by practice-data result, shown as a percentage.
Overfitting
Tuning so closely to past data that the settings only capture its noise.
Ready for the full picture?

...

A single number comparing how a strategy performed on out-of-sample walk-forward periods versus its in-sample optimization periods, used as a quick check for how much of a backtest's apparent edge survives outside the data it was tuned on.
Walk-forward testing repeatedly optimizes a strategy's parameters on one window of data, then tests those fixed parameters on the following out-of-sample window, rolling forward through history. The walk-forward efficiency ratio boils all those out-of-sample runs down to one summary number: how much of the in-sample performance actually showed up out-of-sample.

## The calculation
It's typically computed as the average out-of-sample return (or Sharpe ratio) across all walk-forward windows, divided by the average in-sample return across the same windows, often expressed as a percentage. A ratio near 100% means the strategy performs about as well on unseen data as it did during optimization, a good sign. A ratio well below 100%, or negative, means the optimization is finding parameters that fit the in-sample noise and don't generalize.
The ratio from window averages
WFE is the mean out-of-sample return divided by the mean in-sample return across all walk-forward windows.
Mean in-sample return IS 22% Mean out-of-sample return OOS 9%
WFE = OOS / IS
41%
Share of IS edge lost = 1 - WFE
59%
Gap = IS - OOS
13%

...

## Worked example
The walk-forward efficiency ratio divides average out-of-sample performance by average in-sample performance across rolling walk-forward windows; a low ratio flags a strategy whose optimized parameters are fitting in-sample noise rather than a pattern that persists out of sample.
The out-of-sample line as a fraction of the in-sample line
If the ratio WFE is held fixed across in-sample levels, the out-of-sample mean is a straight line through the origin: OOS = WFE x IS.
WFE 41%
OOS = IS (WFE 100%) OOS = WFE x IS
OOS at IS = 22%
9%

...

## Test yourself
1. Question 1, a warm-up
What does the walk-forward efficiency ratio actually tell you about a strategy?
a.
How much of the in-sample performance showed up again on out-of-sample windows b.
How many parameters the optimizer managed to tune c.
How large the strategy's maximum drawdown was across all windows d.
How often the strategy trades inside each window
Show the working
2. Question 2, a warm-up
Across your walk-forward windows, the average in-sample return is 18% a year and the average out-of-sample return is 12% a year. What's the walk-forward efficiency ratio, as a percentage? Nearest whole number is fine.
% Check it
Show the working
3. Question 3, a step up
A strategy is optimized on windows where it earns 24% annualized on average.
