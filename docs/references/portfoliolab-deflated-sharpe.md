# Portfolio Lab — Deflated Sharpe ratio

- 來源 URL: https://portfolio-lab.net/knowledge/deflated-sharpe-ratio
- 擷取日期: 2026-12-18
- 類型: 網頁文章（純文字／Markdown 擷取）
- 備註: 僅供研究存檔；內容與版權屬原作者，請以原始 URL 為準。

---

# Deflated Sharpe ratio: how much skill is in a Sharpe ratio?
The **deflated Sharpe ratio** (DSR) answers a question that a measured Sharpe ratio on its own leaves open: how likely is it that the result reflects genuine skill rather than luck, a short history, skewed returns or the best of many variants tried?

...

## Why a Sharpe ratio alone is not enough
A [Sharpe ratio](https://portfolio-lab.net/knowledge/sharpe-ratio) from historical returns is an estimate. Three things make it more uncertain than it looks: the history is short, the returns are not normally distributed, and the strategy shown is often the best of many tested.

...

## The standard error with skewness and kurtosis
σ ^ ( SR ) = T − 1 1 − γ ^ ​ 3 ​ × SR + 4 γ ^ ​ 4 ​ − 1 ​ × SR 2 ​ ​
SR
estimated Sharpe ratio per period, not annualized
γ ^ ​ 3 ​
skewness of the returns
γ ^ ​ 4 ​
kurtosis of the returns, 3 for the normal distribution (not the excess kurtosis)
T
number of periods

...

Ten years of monthly data, Sharpe ratio 1.0 p.a. (illustrative figures)
Skewness −0.8, kurtosis 6 (excess kurtosis 3), T = 120 months.
| Sharpe ratio per month: 1.0 / √12 | 0.289 |
| Numerator under the normal distribution: 1 + SR̂² / 2 | 1.042 |
| Numerator with skewness and kurtosis: 1 + 0.8 × SR̂ + 5 / 4 × SR̂² | 1.335 |
| Standard error per month: √(1.042 / 119) or √(1.335 / 119) | 0.094 or 0.106 |
| Standard error p.a. (× √12) | 0.32 or 0.37 |

...

## Probabilistic Sharpe ratio
The **[probabilistic Sharpe ratio](https://portfolio-lab.net/knowledge/glossary/p)** (PSR) of Bailey and López de Prado (2012) is the probability that the true Sharpe ratio lies above a threshold SR*, given the estimated Sharpe ratio, the length of the series, and the skewness and kurtosis:
PSR ( SR ∗ ) = Φ ​ ( SR − SR ∗ ) × 1 − γ ^ ​ 3 ​ × SR + 4 γ ^ ​ 4 ​ − 1 ​ × SR 2 ​ T − 1 ​ ​ ​
SR ∗
threshold per period, e.g. 0 or the Sharpe ratio of a benchmark portfolio
Φ
cumulative distribution function of the standard normal distribution
PSR in the example
| PSR(0), normally distributed / with skewness and kurtosis | 99.90% / 99.68% |
| Threshold 0.5 p.a., per month: 0.5 / √12 | 0.144 |
| PSR(0.5 p.a.), normally distributed / with skewness and kurtosis | 93.86% / 91.35% |

...

## Minimum track record length
Solving the PSR for T gives the **[minimum track record length](https://portfolio-lab.net/knowledge/glossary/m)** (MinTRL): the number of periods after which a measured Sharpe ratio lies above the threshold with confidence 1 − α ( Bailey and López de Prado 2012 ) .

...

## Deflated Sharpe ratio: accounting for many trials
SR 0 ​ = V [ SR n ​ ] ​ × ( ( 1 − γ ) × Φ − 1 ( 1 − 1/ N ) + γ × Φ − 1 ( 1 − 1/ ( N × e ) ) )
DSR = PSR ( SR 0 ​ )
V [ SR n ​ ]
variance of the Sharpe ratios of all tested variants (per period)
N
Number of independent trials

...

| Dispersion per month: 0.3 / √12 | 0.087 |
| Φ⁻¹(1 − 1/20) and Φ⁻¹(1 − 1/(20 × e)) | 1.645 and 2.088 |
| SR₀ = 0.087 × (0.4228 × 1.645 + 0.5772 × 2.088) | 0.165 per month = 0.57 p.a. |
| DSR = Φ((0.289 − 0.165) / 0.106) | 87.9% |

...

Sharpe ratio 1.0 p.a., ten years of monthly data, skewness −0.8, kurtosis 6 as in the example. The more variants were tested and the more widely their Sharpe ratios are dispersed, the less the same Sharpe ratio is worth.

...

## The Harvey and Liu haircut
| t-statistic: Sharpe ratio p.a. × √years = 1.0 × √10 | 3.16 |
| p-value (two-sided) | 0.157% |
| Bonferroni: p-value × 20 | 3.13% |
| corresponding t-statistic | 2.15 |
| adjusted Sharpe ratio: 2.15 / √10 | 0.68 |
| Haircut: 1 − adjusted / measured Sharpe ratio | 31.9% |

...

## How Portfolio Lab calculates
In the [buy-and-hold backtest](https://portfolio-lab.net/buy-and-hold) results, the **Overfitting check** section calculates for each portfolio the standard error of the Sharpe ratio with skewness and kurtosis, the PSR, the minimum track record length and the DSR.

...

The metrics table in the backtest also shows the ingredients: the annualized Sharpe ratio from the excess returns per period, the skewness and the “Excess kurtosis” of the period returns, and the start and end dates. For the formulas, divide the Sharpe ratio by √12 for monthly data (by √252 for daily data) and add 3 to the excess kurtosis.

...

**How Portfolio Lab calculates** All assumptions, formulas and defaults of the tool are documented in the methodology. [Metrics methodology: how Portfolio Lab measures return and risk →](https://portfolio-lab.net/knowledge/methodology/metrics)

## Frequently asked questions
### What is the deflated Sharpe ratio?
The probability that a measured Sharpe ratio reflects genuine skill once you have taken into account the number of variants tested, the length of the series, and the skewness and kurtosis of the returns. It is the probabilistic Sharpe ratio with the expected best Sharpe ratio from chance as the threshold.

### How do you calculate the probabilistic Sharpe ratio?
With the Sharpe ratio per period, the number of periods, the skewness and the kurtosis: PSR = Φ((SR − threshold) × √(T − 1) / √(1 − skewness × SR + (kurtosis − 1) / 4 × SR²)). With an SR of 1.0 p.a. over ten years and a threshold of zero, it comes to 99.7% in the example.

...

## Read more
[**Sharpe ratio: return per unit of risk** The Sharpe ratio measures the excess return over the risk-free rate per unit of volatility.

...

[**Metrics methodology: how Portfolio Lab measures return and risk** All Portfolio Lab metrics with formulas: CAGR, volatility, Sharpe, Sortino, Calmar, drawdown, VaR, beta, alpha, tracking error, capture ratios and withdrawal rates.](https://portfolio-lab.net/knowledge/methodology/metrics)
