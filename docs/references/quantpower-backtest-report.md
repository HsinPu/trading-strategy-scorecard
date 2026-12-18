# QuantPower — Read a Strategy Backtest Report

- 來源 URL: https://quantpower.tech/backtest-performance-metrics
- 擷取日期: 2026-12-18
- 類型: 網頁文章（純文字／Markdown 擷取）
- 備註: 僅供研究存檔；內容與版權屬原作者，請以原始 URL 為準。

---

# Read a Strategy Backtest Report
Share
Backtest Performance Metrics
Metric groups
Return, risk, risk-adjusted, trades, robustness
Expectancy
Average result per trade after costs
Profit factor
Gross profit ÷ gross loss
Calmar ratio
CAGR ÷ maximum drawdown

...

## Backtest metrics at a glance
| Group | Metric | What it answers |
| Return | Net profit, total return, CAGR | How much did the rules make? |
| Return | Expectancy | How much does an average trade make after costs? |
| Risk | Maximum drawdown and its length | What is the worst fall I would have lived through, and for how long? |
| Risk | Largest loss, longest losing streak | What will test my nerve and my margin? |
| Risk-adjusted | Sharpe, Sortino, Calmar | Was the return worth the ride? |
| Trades | Win rate, average win and loss, profit factor | How is the result made? |
| Trades | Number of trades, time in market | Is the sample large enough, and how much capital was used? |
| Robustness | Result on unseen days, by month, by weekday | Does the edge last, or did it come from one period? |

...

## A worked example
| Metric | Value |
| Starting capital | ₹10,00,000 |
| Ending capital | ₹15,20,000 |
| Total return | 52% |
| CAGR | 15.0% |
| Maximum drawdown | ₹1,85,000, or 14.2% |
| Trades | 312 |
| Win rate | 58% |
| Average winning trade | ₹6,200 |
| Average losing trade | −₹4,600 |
| Profit factor | 1.86 |
| Expectancy per trade | ₹1,665 |
| Sharpe ratio | 1.06 |
| Sortino ratio | 1.65 |
| Calmar ratio | 1.06 |
| Largest losing trade | −₹38,000 |
| Longest losing streak | 7 trades |
| Time in market | 41% |

...

## Return metrics
### Total return and CAGR
Total return is the overall gain as a percentage of starting capital. CAGR, the compound annual growth rate, converts it to a yearly rate so that strategies tested over different periods can be compared.
Formula
CAGR = (Ending capital ÷ Starting capital)^(1 ÷ years) − 1
In the example, (15.2 ÷ 10)^(1 ÷ 3) − 1 = 15.0% a year. A CAGR means little on its own: 15% with a 14% drawdown is a different proposition from 15% with a 40% drawdown.

### Expectancy
Expectancy is the average profit per trade after costs. It combines the win rate with the size of wins and losses.
Formula
Expectancy = Win rate × Average win − Loss rate × Average loss

...

## Risk-adjusted ratios
### Sharpe ratio
The Sharpe ratio is the return above the risk-free rate divided by the volatility of returns.
Formula
Sharpe = (Strategy return − Risk-free rate) ÷ Standard deviation of returns

...

**Annualising.** If you work from monthly returns, multiply the monthly ratio by the square root of 12; from daily returns, by the square root of about 250 trading days. A strategy that averages 1.2% a month with a monthly standard deviation of 2.6% has an annual Sharpe of about (1.2 − 0.54) ÷ 2.6 × √12 = 0.88, using a monthly risk-free rate of 0.54%.

...

### Calmar ratio
Calmar divides CAGR by maximum drawdown: 15.0 ÷ 14.2 = 1.06. It answers the question most traders ask first: how much return for each unit of the worst pain. A Calmar near or above 1 over three or more years is a reasonable bar.

### Recovery factor and Ulcer index
Two more measures appear in some reports. The recovery factor divides net profit by the maximum drawdown in rupees: in the first example, ₹5,20,000 ÷ ₹1,85,000 = 2.8, meaning the strategy earned its worst fall back almost three times over. The Ulcer index, proposed by Peter Martin in 1987, measures both how deep and how long the drawdowns were, by averaging the squared percentage falls below each peak.

...

## Trade metrics
### Win rate
The share of trades that made money. It is the most quoted metric and the least useful alone. Option-selling strategies often win 70% to 85% of the time and still lose money, because the losses are much larger than the wins. Trend-following strategies may win 35% of the time and make money because the wins are large.

### Profit factor
Gross profit divided by gross loss. In the example, ₹11.22 lakh ÷ ₹6.03 lakh = 1.86. A profit factor below about 1.2 leaves little room for costs and slippage that the backtest may have understated.

### Average win and average loss
The reward-to-risk ratio of the strategy as traded, not as planned. A strategy designed with a target twice the size of its stop often shows nearer 1.3 to 1 in the backtest, because many trades exit early on time or get stopped at a worse price.

...

## A second example: the high win rate that loses
| Metric | Value |
| Win rate | 82% |
| Average winning trade | ₹1,500 |
| Average losing trade | −₹8,200 |
| Expectancy | 0.82 × 1,500 − 0.18 × 8,200 = −₹246 per trade |
| Profit factor | (82 × 1,500) ÷ (18 × 8,200) = 0.83 |

...

## Comparing two strategies
| Metric | Strategy A | Strategy B |
| CAGR | 22% | 14% |
| Maximum drawdown | 31% | 9% |
| Calmar | 0.71 | 1.56 |
| Sharpe | 0.9 | 1.3 |
| Trades | 140 | 420 |
| Longest time below a peak | 11 months | 3 months |

...

## The metrics that decide
1. **Expectancy after realistic costs** must be clearly positive, with at least 100 trades behind it.
2. **Maximum drawdown** must be one you would actually sit through, with room to spare.
3. **Calmar or Sharpe** must hold up on days the rules were not built on.

...

## A ten-point checklist for any backtest report
1. **Costs.** Are brokerage, STT, exchange charges, stamp duty and GST included, at the rates for the period tested?
2. **Slippage.** Is there a slippage setting, and does the result survive twice that setting?
3. **Trades.** Are there at least 100, and does the trade list show entries and exits that follow the rules?
4. **Expectancy.** Is the average trade clearly positive after costs?
5.

...

## From backtest metrics to live metrics
* **Expectancy per trade.** If live expectancy runs well below the backtest, look at fills and costs first; that is where most of the gap usually comes from.
* **Win rate and average loss.** A win rate close to the backtest with a larger average loss points to slower or worse exits than the test assumed.
* **Drawdown.** A live drawdown beyond the backtest's maximum is the signal you wrote down in advance to pause and review.

...

## Metrics in QuantPower 's backtest reports
The report shows days tested, winning and losing days, win rate, net profit, gross profit and charges, average winning and losing day, best and worst day with dates, maximum drawdown with its start and end dates, the longest losing streak, results by month and by weekday, the reason each leg closed, the equity curve, and return and drawdown in per cent when you enter your capital.
* **The unseen-days check.** The option report holds back the last 30% of trading days and compares their average result with the first 70%, with a plain verdict such as "held up on unseen days" or "weaker on unseen days".
* **Plain warnings.** The report adds notes written from the numbers themselves, for example when the test covers fewer than 60 days, when one bad day took back more than half of the total profit, or when charges took more than 40% of the gross profit.
