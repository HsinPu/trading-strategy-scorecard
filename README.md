# Trading Strategy Scorecard

**v4.1.0** · English · [繁體中文](README.zh-TW.md) · [Changelog](CHANGELOG.md) · [Agent skill](skill/SKILL.md)

Evaluate strategy evidence across markets with 33 items, 1,000 points and an independent confidence measure. Inspect each verified item when a total cannot be issued. The originating backtester runs the strategy. This package builds replay paths, checks the returned evidence and explains the result.

## Evaluation summary · synthetic example

| Verdict | Official score /1,000 | Score /100 | Final grade | Human review |
|---|---:|---:|---|---|
| **Passed** | **928.87** | **92.887** | A | Eligible |

The [synthetic strategy](skill/templates/metrics-example.json) cleared the review threshold, completed all 19 replays and passed the execution checks. This example uses simulated forward evidence and does not authorize trading.

**Evidence confidence** is 100/100 for this fixture. It measures evidence coverage separately from strategy performance.

## 1. Install and run

Use Python 3.10 or later with its standard library. Run from the repository root. For an agent installation, copy the contents of [skill](skill) to the agent's skills directory under trading-strategy-scorecard. Keep scripts, references, templates and tests together.

```powershell
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --json
python -B -X utf8 skill/scripts/demo.py sample
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --plan
python -B -X utf8 skill/scripts/scorecard.py sample/full.json
```

The single-asset example above scores 181.504113/200 for risk control (G). The generator writes CSV tables and two JSON forms to the selected directory. Use a fresh output folder.

## 2. Prepare the evidence

Start with [blank settings](skill/templates/metrics-template.json). Read the [field contract](skill/references/scorecard.md), [English replay guide](skill/references/resilience.en.md) and [working example](skill/templates/metrics-example.json). Preserve the source, strategy and frozen parameter identifiers, account, UTC dates, currency, money precision, benchmark, actual expenses and fill rules. Supply asset tick sizes, clocks and point values. Confirm declarations about costs, bias, lookahead and selection with the strategy owner.

The CLI merges inline arrays with repeatable CSV flags matching their table names. Each trade needs a unique ID, signal, order, entry and exit times, fees, net P&L, initial risk and a classification known by signal time. Use timestamps with offsets. The daily equity table starts one day before the study. Reconcile closing less opening equity less net deposits against closed net plus the change in open P&L. Intraday marks replace peak drawdown, underwater duration, Calmar and both baseline drawdowns together. Keep the daily comparison.

Supply daily candidate return columns for DSR and PBO, chronological walk-forward windows, parameter and cost replays, simulation settings and scope-specific execution checks. Separately declare untouched or forward windows and their first use. Identical evidence is counted once. Conflicting rows, duplicate keys, invalid units and nonfinite numbers fail validation.

Supply `selection_audit` with rounds of decisions informed by the same evaluation period, walk_reused, stress_reused, total trials and a source. Missing disclosure withholds the total. A trial count that disagrees with the candidate columns is invalid. Set `fitted` and register all deployment changes and applicable retraining in [perturbations](skill/templates/perturbations-template.csv), recording the changes and training scope.

## 3. Adaptive and target replay

Use --plan to export a manifest with schedules and timestamped OHLC paths. Recompute entries, exits, execution, account equity, costs and funding in the source engine. Retain logs with plan_id and market_id. Import the primary [replay rows](skill/templates/scenarios-template.csv) through --scenarios. The same manifest is rebuilt from the original bars for validation.

For each clock group use the median range a of the last 5 completed sessions and b of the preceding 60. At levels 1.5, 2, 3, 5 and 10 use **1 + (k − 1) × clamp(b/a, 0.25, 2)**. Warmup and zero ranges use k with coverage flags. Today’s range affects later sessions only.

Each symbol has five increasing tick-aligned point targets or percentages of a price known at freeze. For example 10% of 200,000 is 20,000 points. W spans the highest high and lowest low of the previous five completed sessions. Apply **max(1, target/W)** to original price differences including gaps. Count up and down hits from synthetic closes against a persistent origin, reset after a hit and clear on an invalid window. A target can take multiple days. Require both directions on every stressed market. These scenarios do not estimate probability.

One asset requires five target runs. For M ≥ 2 use 5 × (M + 1) including joint and single-asset tests. Take the weakest G2 plus G3 **from the same run** per level. Check all funding events and peak risks. Include a 2× gap and a 2× execution shock and every preregistered extra run.

Replay every change on original prices, the highest adaptive level and all joint and individual highest targets. In each extreme market also double all-in costs while delaying both legs by one bar and then two bars. Recompute fills and equity. Reuse the market specified by `parent_id` and supply [new replay evidence](skill/templates/challenges-template.csv) via `--challenges`, with `frictions` recording each fill’s original and stressed total cost and both realized delays. P changes and H extreme markets add `P × (1 + H) + 2 × H` replays. Check `total_complete / total_required`. A shortfall on any required replay vetoes the score. Missing evidence keeps it pending.

## 4. Scoring

| Layer | Maximum | Items in order |
| --- | ---: | --- |
| A | 120 | 50, 40, 30 |
| B | 180 | 70, 40, 35, 35 |
| C | 100 | 40, 30, 30 |
| D | 120 | 15, 30, 15, 30, 30 |
| E | 180 | 40, 25, 35, 30, 25, 25 |
| F | 100 | 20, 20, 20, 10, 10, 10, 10 |
| G | 200 | 40, 50, 60, 30, 20 |

A measures excess return, expectancy and PF. B measures loss severity and duration. C covers risk-adjusted returns. D covers sample and selection quality. E covers robustness. F combines checks by instrument, trading traits and shared account. G covers risk control. The original [17 curves](skill/scripts/anchors.py) retain 95 nodes. Sum full precision. D4 rewards remaining net after removing the three largest positive trades, reaching 30 at 80% retention. E4 awards up to 10 and 20 at 1.5× and 2× costs using net retention when PF ≥ 1.10. E5 awards 25 times the fraction of profitable regimes with at least 30 closes, including empty groups in the denominator.

G1 checks enforcement, baseline P95, maximum for unchanged accounts and budget. A missing declared budget confirmed as none zeros G1 and uses 3% for G2. Each volatility group contributes 55. G2 scores retained net up to 5 per level within the lower of 3% and the budget. G3 splits 4 current and 2 cumulative points, declining to zero at 10%, 15%, 20%, 25% and 30%. Require max(30, ceil(N/5)) closes per run. Thin runs lose only their local points, while measured drawdown persists. G5 declines linearly from 20 to 0 as the risk ratio grows from 1.5 to 2. See [worked calculations](skill/references/resilience.en.md).

### v4.1.0 checks

| Item | Evidence and scoring |
| --- | --- |
| D2 and D5 | Preserve trial count for DSR and distinct paths for PBO. Multiply both curve scores by `1 − 0.25 × I(rounds ≥ 2 or walk_reused) − 0.25 × I(stress_reused)`. A single round of unrelated research adds no discount. Each indicator counts once. |
| E3 | Regular sensitivity earns 15 and the worst extreme sensitivity earns 20. Compare each fee-adjusted net with the unchanged strategy on the same prices. Score absolute relative deviation at full through 10%, half at 30% and zero from 60%. Interpolate between knots. A thin or nonpositive pair zeros its own component. |
| G1 | First award up to 40 for enforcing the planned limit, P95, maximum and budget. Apply the worst observed proportion above plan P, proportion above budget B and maximum loss / budget M across unchanged accounts. Multiply by `0.5 + 0.125(1−P) + 0.125(1−B) + 0.25 clip(2−M)`. A planned breach still loses all 40. |
| G4 | Gap, execution, adaptive compound and target compound earn up to 7.5 each, using the weakest result in each class. Retained net is multiplied by a drawdown reduction reaching zero at 25%. Compound runs use the worse of the two drawdown measures. |

Here I is 1 when the condition holds. Clip bounds ratios to [0,1]. All four policy choices and thresholds are project rules. Inspect `baseline.selection_audit`, `baseline.sensitivity`, `resilience.actual_risk` and `resilience.g4_points` for the calculations.

## 5. Eligibility and grade ceilings

| A+ | A | A− | B+ | B | B− | C+ | C | D |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ≥950 | ≥900 | ≥850 | ≥800 | ≥750 | ≥700 | ≥650 | ≥600 | <600 |

- Confirmed nonpositive baseline net, funding failure, failed core audit, same-close fills, no validation, less than one year, fewer than 30 closes, PF below 1.10, nonpositive expectancy or baseline peak drawdown above 50% veto the total. Missing mandatory evidence prevents grading. Retain the known reasons and independently verified details.
- Historical validation caps at B. Independent untouched evidence needs 90 calendar days and 30 complete trades for A−. Post-freeze forward evidence needs 180 days and 50 complete trades for A+. Exclude boundary-crossing trades from the sample count while retaining marked P&L. Any qualifying nonpositive validation period caps at B. Positive net with PF below 1.10 caps at B+.
- A− applies below 100 trades or with unverified F6 or F7. B+ applies to G below 150, unavailable DSR or PBO, no risk budget or unverified limit enforcement. B applies to unfrozen parameters, PBO ≥ 50%, budget breach, volatility outside coverage or a failed F2–F7. C applies to ruin probability ≥ 5%, projected margin exceeding equity or F1 failure.
- Single-trade risk above 3%, 5%, 10%, 20% caps at B+, B, C, D respectively. Stress drawdown above 25%, 40%, 60% caps at B, C, D. Keep all reasons and the lowest applicable grade. Ceilings leave points unchanged.

## 6. Read the result

Start each report with one summary row per strategy and period. State the main reason, validation stage and evidence confidence before the A–G layers and the 33 items. For a funding veto, include the scenario, first breach time, equity, funding line and shortfall when available.

Use `status` to determine whether a score exists and `summary.live_decision` to determine eligibility for human review. A scored strategy can still fail the review gate.

| Status | Review decision | Verdict | Score and final grade | CLI exit |
|---|---|---|---|---:|
| `scored` | `manual_review` | Passed, eligible for review | Show both scores and grade | 0 |
| `scored` | `not_ready` | Failed, give the blocking reason | Keep both scores and grade | 0 |
| `scored` | `insufficient_evidence` | Failed, further verification needed | Keep both scores and grade | 0 |
| `veto` | `not_ready` | Failed, lead with the veto reason | Score withheld, no grade | 1 |
| `incomplete` | See `review_reasons` | Pending evidence, identify what is missing | No score or grade yet | 1 |
| `invalid` | No decision | Input error on stderr, JSON when requested | No evaluation | 2 |

Read `overall_score`, `max_score`, `score_percent`, `raw_grade` and `quality_grade` from `summary`. Keep verified details even when a total is withheld. Never substitute zero, confidence or a partial sum for a missing total.

Human review requires an unrounded score of at least 850, a final grade of A− or better and verified forward evidence. All applicable execution checks must pass, with no remaining restrictions or unresolved warnings. No output authorizes trading.

## 7. Test and migrate

```powershell
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

Use the [v3.4.0 release](https://github.com/HsinPu/trading-strategy-scorecard/tree/v3.4.0) for [historical examples](examples/README.md). Rebuild v4 evidence from the original logs and new engine replays. Keep old results with their version. Pass several self-contained JSON files to compare them. Only matching scored v4 reports with the same denominator, weights, account, study period, market, costs and required scope receive an automatic difference. See [acceptance evidence](docs/acceptance-v4.1.md).

Keep v4.0.0 reports with their [original tag](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.0.0) and [acceptance record](docs/acceptance-v4.md). Migration requires the original market, a fresh plan, selection disclosure, parameter accounts and compound replays. A change in the scoring version alone can change results for an unchanged strategy.

## 8. References and license

These 16 publications and the [source index](docs/README.md) cover performance measurement, statistical methods and backtest interpretation. The five-session span, 5/60 windows, point targets, multiplier rules, weights, grade ceilings and example rates are project choices without cross-market calibration.

| Publication | Topic | Local archive |
| --- | --- | --- |
| Bailey, Borwein, López de Prado & Zhu · [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) | Overfitting probability and CSCV | [Copy](docs/references/bailey-backtest-overfitting.pdf) |
| Bailey & López de Prado · [The Deflated Sharpe Ratio](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf) | Multiple trials and non-normal returns | [Copy](docs/references/bailey-deflated-sharpe.pdf) |
| Harvey & Liu · [Evaluating Trading Strategies](https://www.stat.berkeley.edu/~aldous/157/Papers/harvey.pdf) | Evidence and statistical significance | [Copy](docs/references/harvey-liu-evaluating-trading-strategies.pdf) |
| CME Group · [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html) | Selection bias and backtest limits | [Copy](docs/references/cme-moving-beyond-backtests.md) |
| Portfolio Lab · [Deflated Sharpe ratio](https://portfolio-lab.net/knowledge/deflated-sharpe-ratio) | DSR interpretation | [Copy](docs/references/portfoliolab-deflated-sharpe.md) |
| ml4trading · [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/) | DSR implementation notes | [Copy](docs/references/ml4trading-deflated-sharpe.md) |
| Quant Memo · [Walk-Forward Efficiency Ratio](https://quantmemo.com/concepts/walk-forward-efficiency-ratio) | Walk-forward efficiency | [Copy](docs/references/quantmemo-walk-forward-efficiency.md) |
| QuantMonitor · [System Quality Number (SQN)](https://quantmonitor.net/system-quality-number-sqn/) | System Quality Number | [Copy](docs/references/quantmonitor-sqn.md) |
| Wikipedia · [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio) | Sharpe ratio definition | [Copy](docs/references/wikipedia-sharpe-ratio.md) |
| Investopedia · [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp) | Sharpe ratio interpretation | [Copy](docs/references/investopedia-good-sharpe.md) |
| TraderEdge · [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy) | Net expectancy and profit factor | [Copy](docs/references/traderedge-profit-factor.md) |
| BlockWest · [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained) | Risk and return measures | [Copy](docs/references/blockwest-performance-metrics.md) |
| Stratifyre · [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/) | Metric glossary | [Copy](docs/references/stratifyre-performance-metrics.md) |
| QuantPower · [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics) | Reading backtest reports | [Copy](docs/references/quantpower-backtest-report.md) |
| StrategyQuant · [Ranking (Fitness)](https://strategyquant.com/doc-new/ranking/) | Ranking and optimization criteria | [Copy](docs/references/strategyquant-ranking.md) |
| TraderEdge · [What Is EdgeScore?](https://traderedge.app/blog/what-is-edgescore) | An example of composite scoring | [Copy](docs/references/traderedge-edgescore.md) |

For Taiwan index futures, see the Taiwan Futures Exchange’s [contract specification](https://www.taifex.com.tw/cht/2/tX) for point value and [margin methodology](https://www.taifex.com.tw/cht/5/margingReqIndexFut?menuid1=12) for the link between contract exposure and margin. The synthetic margin fixture’s 10% and 5% are illustrative. Verify the rates and rules applicable to your own period.

The code and skill are distributed under the [MIT license](LICENSE). Archived sources belong to their respective owners. This tool supports research only.
