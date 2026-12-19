# Trading Strategy Scorecard

English · [繁體中文](README.zh-TW.md)

**v3.1.0** evaluates backtests locally with Python 3.10+ and the standard library. It reports strategy quality, evidence coverage, grade limits and execution readiness. No API key, broker connection or order submission.

## Quick start

```sh
git clone --branch v3.1.0 --depth 1 https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

The synthetic example scores **63.0/100 (C+)** for quality and **76.0/100** for evidence coverage. The delay check failed. Coverage includes completed checks even when they fail. It does not estimate the probability of profit.

Copy the [blank template](skill/templates/metrics-template.json) to `settings.json`. Confirm fees and slippage, fill rules, parameter freezing, look-ahead checks and out-of-sample evidence. Leave unknowns as `null`. See the [rules, formulas and sources](skill/references/scorecard.md) and [skill instructions](skill/SKILL.md).

## What changes in v3.1.0

A profitable stress test can still expose more capital than the strategy allows. v3.1.0 checks **initial risk at each volatility level** and **how much of the starting capital a drawdown consumes**. The seven weights and the 100-point scale stay the same. [Version history](CHANGELOG.md) · [Layer G guide](skill/references/resilience.en.md)

| Layer G | Points | What earns credit |
| --- | ---: | --- |
| G1 Initial risk | 4 | Check the declared limit, its enforcement, P95 and peak risk. A breach of the declared budget zeros G1. |
| G2 Volatility | 3 | One point each at 1.5×, 2× and 3×. Require positive net after costs, at least 20% of the baseline trade count and maximum initial risk within the limit. |
| G3 Drawdown thresholds | 3 | One point each for keeping both drawdowns below 10% through 1.5×, 20% through 2× and 30% through 3×. |
| G4 Gaps and execution | 3 | Test each kind independently at 2× or higher. Each kind earns 1.5 if all its runs meet the profit, activity and peak drawdown rules. |
| G5 Risk drift | 2 | Compare median initial risk in the last and first thirds. Earn 2 for a ratio ≤1.5, 1 for a ratio above 1.5 through 2 and 0 above 2. |

### When does a profitable run lose points?

**G2** uses the lower of the predeclared per-trade budget and 3% of opening capital. Equality passes. Without a budget, 3% still applies to G2 and the budget remains missing in G1. For example, with 150 baseline trades and a 2% budget, a profitable 2× run needs at least 30 trades and a peak initial risk of 2% or less. Other multiples help locate breaches but earn no extra G2 points.

**G3** uses opening capital `C`, marked equity `E` and running high `H` including `C`. Compute each percentage at every mark, then take each maximum independently.

| Measurement | Formula | Equity path 100 → 80 → 200 → 170 |
| --- | --- | --- |
| Peak drawdown | `max(100 × (H − E) / H)` | 20% on the first decline |
| Capital drawdown | `max(100 × (H − E) / C)` | 30% on the second decline |

A threshold counts as reached at equality. Include 1× and every earlier active observation, even an extra run at 1.75×. A later recovery cannot undo a breach. Each point requires every core run through its endpoint to have at least 20% of baseline trades and both drawdowns to be known along the observed path. Inspect inactive and thin runs separately.

### Try the same profitable run under higher risk

Both commands use synthetic data. The [second CSV](examples/volatility-stress.csv) changes just two values in the 2× volatility row. Peak initial risk rises from 1.7% to 2.1% against a 2% budget. Capital drawdown rises from 25% to 30%. Peak drawdown stays at 24%, net profit at 5,400 and trade count at 61.

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios skill/templates/scenarios-example.csv --json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/volatility-stress.csv --json
```

| v3.1.0 example | G1 | G2 | G3 | G4 | G5 | G total | Quality | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| Standard | 4 | 3 | 1 | 3 | 2 | 13/15 | 63.0/100 · C+ | 76.0/100 |
| Higher risk at 2× | 0 | 2 | 0 | 3 | 2 | 7/15 | 57.0/100 · C | 76.0/100 |

The budget breach costs four G1 points and one G2 point. Both runs start above 10% and 20% drawdown. Only the second reaches 30% of opening capital, losing the remaining G3 point. The same checks were supplied in both cases, so coverage stays constant. The six-point difference compares two inputs under v3.1.0. Changing only the scoring version on the higher-risk example costs **two points**, from 59.0 under v3.0.0 to 57.0.

### Read the JSON and decide what to retest

Inspect `summary.resilience`. For the higher-risk example, `volatility_risk_limit_pct` is 2 and `volatility_over_limit` is `[2]`. At the `"30"` threshold, `first_hit_multiple` is `null` while `first_capital_hit_multiple` is 2. A 1 means the baseline already crossed. A `null` means no crossing was observed. Check `missing`, `missing_capital_multiples`, `inactive` and `low_participation` before interpreting it.

Supply `risk_control.current_multiple` using the same volatility measure and reference window as the tests. If it reaches 4× while the highest active run is 3×, `outside_range` and `revalidation_required` become true and the grade is capped at B+. Extend the grid in the original engine with frozen rules and inspect the new results. The skill reads supplied observations only. It cannot establish a safe range beyond them.

## Upgrade from v3.0.0 or v2

1. Keep the original report with its version. Match the evaluation period, opening capital, costs, order rules and equity sampling frequency across reruns. Start with the [blank metrics](skill/templates/metrics-template.json) and [scenario CSV](skill/templates/scenarios-template.csv).
2. Set baseline `max_drawdown_pct` and `risk_control.drawdown_capital_pct`. With `--equity` both come from daily equity. Daily marks may miss intraday losses. Recompute both at the same frequency for each scenario. Enter 2 for 2%.
3. Rerun signals, orders, stops, costs and equity using stressed inputs. Add `drawdown_capital_pct` to each row. Leave untested runs out. Scaling historical P&L cannot reproduce the new trades. `--scenarios` replaces the entire embedded list. `--stress` still handles cost and parameter tests.
4. Older JSON and seven-column CSV files load. Missing capital drawdowns withhold affected G3 points. If the eighth column is present, each row needs a number. Capital drawdown must be at least peak drawdown, and both must be zero together. Use the original equity path to recover missing values.
5. Compare candidates under one version. G contributes 10 of 100 coverage points across 15 checks, including the baseline and three core capital drawdowns. With no G evidence, G scores zero, the total cannot exceed 85 and the grade is capped at B+.

## Final assessment

Each scored strategy ends with its **overall score out of 100**, strategy quality grade (final and raw), evidence coverage out of 100, execution points out of 10, checks passed out of seven, blockers and a live trading assessment. The overall score sums layers A–G. Execution already counts in F. Coverage stays separate. G adds 15 points for risk limits and stress evidence, including the first observed drawdown crossings.

| `summary.live_decision` | When it applies | Next step |
| --- | --- | --- |
| `not_ready` | Audit veto or any failed execution check, even with a high score | Resolve the failures and retest before considering live use |
| `insufficient_evidence` | Invalid or incomplete input, or a scored run with missing evidence, warnings, a grade cap or no forward validation | Defer live use and address the outstanding issues |
| `manual_review` | Forward validation with all checks complete and no unresolved issues | Review quality, risk and operating constraints manually. The tool never authorizes trading |

For the example above, the final assessment is **63.0/100 · C+ · coverage 76.0/100 · execution 6/10 (4/7 passed) · not ready**. The delay check failed. Native platform reconciliation and paper trading evidence are missing.

Text reports close with this assessment for each strategy. JSON includes `summary` and retains the original fields. Check `failed`, `missing`, `caps` and `notes` for details. Invalid, incomplete and vetoed inputs receive no numeric score. Exit code 0 only means scoring succeeded.

## Run a full review and compare versions

```sh
python -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --scenarios scenarios.csv --json
python -X utf8 skill/scripts/scorecard.py baseline.json candidate.json
```

The first command uses a zero-return benchmark. Except for standalone scenario imports, CSV mode requires `--equity` and `--benchmark-pp`. Other CSVs are optional. Calculated values replace their matching JSON fields. Dates use `YYYY-MM-DD`. The [tests](tests/test_scorecard.py) generate examples of the five baseline inputs. [Scenario tests](tests/test_resilience.py) cover the sixth.

| File | Required columns | Units and order |
| --- | --- | --- |
| `equity.csv` | `date,equity` | Opening capital on the preceding day, then daily equity for every calendar day |
| `trades.csv` | `date,pnl,risk` | Exit date, net cash P&L and initial cash risk. Optional market label `regime` |
| `candidates.csv` | `date` + one column per trial | Decimal daily returns including the target, aligned with equity returns |
| `folds.csv` | `train_end,start,end,is_cagr,oos_cagr` | Chronological non-overlapping test windows and decimal annualized returns |
| `stress.csv` | `kind,variant,net,pf` | Parameter and cost reruns from the original engine, net cash P&L and profit factor |
| `scenarios.csv` | `kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct` | Independent volatility, gap and execution reruns |

With the relevant inputs, JSON output includes rolling 3/6/12/24-month results, profit concentration, bootstrap results for 1/5/10-trade blocks, DSR, PBO across four CSCV partitions and WFE. With `--trades`, use `--maintenance` for a fixed maintenance amount above zero and below opening capital. Daily marks miss intraday drawdowns. Closed trades alone cannot reproduce new fills.

The second command compares one metrics JSON per strategy. Match the period, capital, costs and profile. For a saved JSON report, extract the `metrics` object first.

## Scoring and grade limits

Choose a `profile` for the execution checklist. Options are general (`generic`), stocks (`stocks`), Taiwan index futures (`txf`), spot crypto (`crypto_spot`), perpetual contracts (`crypto_perp`), intraday (`intraday`) and portfolio (`portfolio`).

| Quality layer | Points |
| --- | ---: |
| A · Profitability | 12 |
| B · Drawdown and losses | 20 |
| C · Risk-adjusted efficiency | 10 |
| D · Statistical quality | 13 |
| E · Robustness | 20 |
| F · Execution evidence | 10 |
| G · Capital risk and stress tests | 15 |

| Raw grade | A+ | A | B+ | B | C+ | C | D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Minimum points | 93 | 85 | 78 | 70 | 62 | 55 | 0 |

The strictest applicable grade limit applies without changing the numeric score. These research defaults have no cross-market calibration. The two volatility limits below use the worse of the two drawdowns at any tested volatility multiple above 1× through 2×, including extra observations.

| Maximum grade | Any one condition triggers the limit |
| --- | --- |
| B+ | Historical validation only, missing DSR or PBO, missing required G evidence, G below 12/15, unverified risk limit, peak initial risk >3% or current volatility above the highest active test (baseline 1×) |
| B | Parameters unfrozen, fewer than 100 trades, PBO ≥50%, peak initial risk above the declared budget or >5%, or volatility drawdown >25% in the specified range |
| C | Failed capital check, simulated ruin rate ≥5% or volatility drawdown >40% in the specified range |

**Scenario veto.** A funding shortfall or peak drawdown ≥100% in any scenario stops scoring. Capital drawdown reaching 100% by itself does not prove insolvency because the equity peak may have risen above opening capital.

## Sources

Metric definitions, thresholds and method notes draw on public sources. Archived copies (retrieved 2026-12-18) live in [`docs/`](docs/README.md):

- Stratifyre — [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/) · [archive](docs/references/stratifyre-performance-metrics.md)
- CME Group — [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html) · [archive](docs/references/cme-moving-beyond-backtests.md)
- TraderEdge — [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy) · [archive](docs/references/traderedge-profit-factor.md)
- TraderEdge — [What Is EdgeScore?](https://traderedge.app/blog/what-is-edgescore) · [archive](docs/references/traderedge-edgescore.md)
- StrategyQuant — [Ranking (Fitness)](https://strategyquant.com/doc-new/ranking/) · [archive](docs/references/strategyquant-ranking.md)
- QuantMonitor — [System Quality Number (SQN)](https://quantmonitor.net/system-quality-number-sqn/) · [archive](docs/references/quantmonitor-sqn.md)
- Quant Memo — [Walk-Forward Efficiency Ratio](https://quantmemo.com/concepts/walk-forward-efficiency-ratio) · [archive](docs/references/quantmemo-walk-forward-efficiency.md)
- Portfolio Lab — [Deflated Sharpe ratio](https://portfolio-lab.net/knowledge/deflated-sharpe-ratio) · [archive](docs/references/portfoliolab-deflated-sharpe.md)
- Bailey, Borwein, López de Prado & Zhu — [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) · [archive](docs/references/bailey-backtest-overfitting.pdf)
- Bailey & López de Prado — [The Deflated Sharpe Ratio](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf) · [archive](docs/references/bailey-deflated-sharpe.pdf)
- Harvey & Liu — [Evaluating Trading Strategies](https://www.stat.berkeley.edu/~aldous/157/Papers/harvey.pdf) · [archive](docs/references/harvey-liu-evaluating-trading-strategies.pdf)
- BlockWest — [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained/) · [archive](docs/references/blockwest-performance-metrics.md)
- QuantPower — [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics) · [archive](docs/references/quantpower-backtest-report.md)
- Wikipedia — [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio) · [archive](docs/references/wikipedia-sharpe-ratio.md)
- ml4trading — [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/) · [archive](docs/references/ml4trading-deflated-sharpe.md)
- Investopedia — [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp) · [archive](docs/references/investopedia-good-sharpe.md)

Weights, anchors, profiles, grade caps and score thresholds are this project's research defaults, not copied from any single source. Archived copies remain the property of their authors.

## Migrating from v1.6

- Rebuild inputs with the new template. Set `profile`, `validation` and the applicable `execution` checks. Replace Monte Carlo and parameter sensitivity labels with numeric evidence. A supplied DSR requires `trials_k` and a matching `trial_sharpes_daily` array.
- Use JSON booleans and finite numbers. For 18%, enter `0.18` in probability fields and `18` in percentage fields. Missing core risk inputs prevent scoring. Do not compare totals across scoring versions.
- Exit codes are `0` for scored, `1` for incomplete or vetoed, and `2` for invalid input.

## Install and test

Copy the entire [skill directory](skill) as `trading-strategy-scorecard/` in your agent’s skills directory. For project-local Codex use `.agents/skills/`. Repository adapters follow [AGENTS.md](AGENTS.md). Include the [MIT license](LICENSE) when redistributing.

To upgrade an existing installation, replace its packaged files together. Keep personal settings and reports outside the installation folder. Check that [VERSION](VERSION), [skill metadata](skill/SKILL.md) and [the scoring model](skill/scripts/model.py) agree. Run both test suites from the repository root.

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

Report issues with synthetic inputs and the Python version. Never post account data. For research only.

Source material is archived under [docs/](docs/README.md).
