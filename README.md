# Trading Strategy Scorecard

**v3.2.0** · English | [繁體中文](README.zh-TW.md) · [Changelog](CHANGELOG.md) · [Agent instructions](skill/SKILL.md)

Evaluate a trading backtest locally with **Python 3.10+** and the standard library. Supply metrics or export evidence from your backtester. The scorecard calculates a 100-point quality score, limits the grade when risks warrant it, and identifies missing evidence and failed execution checks. It reads files locally and never places orders.

**New in 3.2** · Volatility tests now count through **10×**. A separate margin check compares projected requirements with equity at entry and while positions are open. A strategy can earn a high numeric score and still receive grade D. Read `summary.quality_grade` and `summary.live_decision` alongside the total.

## 1. Run a first review

```sh
git clone --branch v3.2.0 --depth 1 https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

The [synthetic example](skill/templates/metrics-example.json) scores **63.8/100 · C+**. Evidence coverage is **76.0/100**, execution is **6/10** with **4 of 7** checks passed, and stress resilience is **13.8/15**. The delay check failed. Native-platform reconciliation and paper trading are unverified. The decision is `not_ready`.

### See what changes the score

Run these from the repository root. Both examples keep net profit positive at every test point. Each CSV replaces the full set of scenarios in the example.

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/volatility-stress.csv --json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/margin-stress.csv --json
```

| Synthetic input | F / 10 | G / 15 | Score and grade | What changed |
| --- | ---: | ---: | --- | --- |
| [Standard](skill/templates/scenarios-example.csv) | 6 | 13.8 | 63.8/100 · C+ | Baseline drawdowns already exceed 10% and 20%. The three 30% checks pass. |
| [Risk breach at 2×](examples/volatility-stress.csv) | 6 | 7.4 | 57.4/100 · C | Initial risk reaches 2.1% against a 2% budget. Capital drawdown reaches 30%. |
| [Margin pressure at 10×](examples/margin-stress.csv) | 4 | 13.8 | 61.8/100 · C | Entry leverage reaches 22×. At the illustrative 5% rate, initial margin consumes 110% of equity. |

The risk breach costs 4 points in G1, 0.6 in G2 and 1.8 in G3. The margin case loses 2 points in F1. All three provide the same evidence, so coverage stays at 76.0/100. All three fail the delay check.

## 2. Install the skill or use the CLI

For an agent, copy **all of [skill/](skill/)** into a folder named `trading-strategy-scorecard` in the agent’s skills directory. For project-local Codex, use `.agents/skills/trading-strategy-scorecard/`. Keep the license and the internal directory structure. When upgrading, replace the packaged files together. Store your inputs and reports outside that folder.

For standalone use, run the CLI directly from the clone. The examples here use repository-root paths. Inside `skill/`, drop the `skill/` prefix. The CLI prints Chinese text by default. Add `--json` for machine-readable results with English field names. No API key, broker account or third-party package is required.

### How a report is built

| Component | Responsibility |
| --- | --- |
| [Agent instructions](skill/SKILL.md) and [templates](skill/templates/) | Collect confirmed assumptions and choose the input format. Repository adapters follow [AGENTS.md](AGENTS.md). |
| [scorecard.py](skill/scripts/scorecard.py) | Validate the request, merge evidence, reconcile P&L and render text or JSON. |
| [analytics.py](skill/scripts/analytics.py) | Calculate metrics from equity, trades, candidate returns, walk-forward windows and stress results. |
| [model.py](skill/scripts/model.py) and [anchors.py](skill/scripts/anchors.py) | Apply vetoes and scoring curves, combine the layers and determine grade, coverage and readiness. |
| [resilience.py](skill/scripts/resilience.py) and [margin.py](skill/scripts/margin.py) | Check risk limits, first drawdown crossings, volatility coverage and the ability to fund positions. |

The [scoring contract](skill/references/scorecard.md) details the formulas. The [stress guide](skill/references/resilience.en.md) explains how to prepare engine reruns. The backtester owns signals, orders, costs, margin calls and replacement fills.

## 3. Prepare your own evidence

Copy the [blank settings](skill/templates/metrics-template.json) to `settings.json`. Confirm the rules, fill timing, fees, slippage and data available at each decision. Freeze the evaluation window, capital, model, risk budget, sampling frequency and stress definitions before inspecting outcomes. Use `null` for unknowns, `false` for failed checks and `true` only with evidence.

- **Audit** · Confirm `costs_included`, `lookahead_checked`, `has_oos`, `rules_clear`, `params_frozen` and `known_bias`. Record `fill_rule` as `next_open`, `next_bar_open`, `next_close` or `mixed_next_bar`. For mixed fills, supply `fill_details`.
- **Validation** · Use `historical` for a walk-forward history already used to select the strategy, `untouched` for reserved data never used in selection, or `forward` for new observations after freezing the rules.
- **Units** · Enter 2 for 2% in percentage fields and 0.02 for a probability of 2%. Use consistent cash units. DSR requires `trials_k` and a matching `trial_sharpes_daily` series. Record all trials, including repeated paths.

### File formats and commands

Run the first command after creating the listed files. It uses a zero-return annual benchmark. The second compares two metrics files. Only scored cases sharing a profile receive a difference from the first case. Align dates, capital, costs and scorecard version yourself.

```sh
python -B -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --scenarios scenarios.csv --json
python -B -X utf8 skill/scripts/scorecard.py baseline.json candidate.json --json
```

| File | Columns | Meaning |
| --- | --- | --- |
| `equity.csv` | `date,equity` | Start with capital on the preceding day. Supply positive marked equity for each calendar day. |
| `trades.csv` | `date,pnl,risk`, optional `regime` | Exit date, net cash P&L and positive initial cash risk in exit order. |
| `candidates.csv` | `date` and one column per trial | Decimal daily returns aligned with equity returns, including the target and at least two distinct paths. |
| `folds.csv` | `train_end,start,end,is_cagr,oos_cagr` | Non-overlapping test windows after training, with annualized decimal returns. |
| `stress.csv` | `kind,variant,net,pf` | Parameter perturbations and cost reruns at `1.5x` and `2x` with net cash profit and profit factor. |
| `scenarios.csv` | [Ten-column template](skill/templates/scenarios-template.csv) | One engine rerun per distinct pair of `kind` and `multiple`. |

Use UTF-8 and `YYYY-MM-DD`. CSV calculations replace matching JSON values. CSV mode accepts one settings file. Only `--scenarios` can run independently of `--equity` and `--benchmark-pp`. With trades, `--maintenance` accepts a fixed cash threshold strictly between zero and opening capital. It feeds the bootstrap diagnostics separately from the F1 margin screen.

The full export supports rolling 3/6/12/24-month returns, profit concentration, deflated Sharpe ratio (DSR), probability of backtest overfitting (PBO), walk-forward efficiency (WFE) and 1/5/10-trade block resampling. The defaults are `--runs 10000 --seed 161`. Inspect `diagnostics.unreconciled_pnl` when you supply equity and trades. Keep the entire report. Reusing `metrics` alone discards reconciliation evidence.

## 4. How the 100 points work

A scored report sums the seven layers once. F already includes execution. Evidence coverage is separate. Numeric metrics use the [scoring curves](skill/scripts/anchors.py) and the weights below.

| Layer | Max | Components in scoring order |
| --- | ---: | --- |
| A · Profitability | 12 | Annual excess return 5, net expectancy in risk units 4, profit factor 3 |
| B · Drawdown and losses | 20 | Maximum drawdown 8, underwater duration 4, worst month 4, longest losing streak 4 |
| C · Risk-adjusted returns | 10 | Sharpe 4, Sortino 3, Calmar 3 |
| D · Statistical quality | 13 | Trade count 2, DSR 3, SQN 2, removal of the three largest winners 3, PBO 3 |
| E · Robustness | 20 | Positive walk-forward windows 4, WFE 3, parameters 4, costs 3, regimes 3, resampling 3 |
| F · Execution | 10 | Seven profile-specific checks weighted 2, 2, 2, 1, 1, 1, 1 |
| G · Capital risk and stress | 15 | Initial risk 4, volatility 3, reverse stress 3, gaps and execution 3, risk drift 2 |

### Select a profile for F

Set `profile` and use its keys inside `execution`. Every profile ends with F6 `native` for native-platform reconciliation and F7 `paper` for paper trading. The first three checks are worth two points each. A failed check blocks live readiness.

| Profile | F1 | F2 | F3 | F4 | F5 |
| --- | --- | --- | --- | --- | --- |
| `generic` | `capital` | `gap` | `delay` | `liquidity` | `data_gap` |
| `stocks` | `cash_limit` | `corporate_actions` | `delay` | `liquidity` | `survivorship` |
| `txf` | `margin` | `overnight_gap` | `delay` | `rollover` | `data_gap` |
| `crypto_spot` | `cash_limit` | `flash_crash` | `delay` | `liquidity` | `exchange_outage` |
| `crypto_perp` | `liquidation` | `funding` | `delay` | `liquidity` | `exchange_outage` |
| `intraday` | `margin` | `session_close` | `delay` | `liquidity` | `data_gap` |
| `portfolio` | `shared_capital` | `joint_drawdown` | `delay` | `correlation` | `data_gap` |

### Test margin capacity at the time of exposure

The margin screen applies to `txf`, `intraday` and `crypto_perp`. Other profiles opt in by supplying non-null values in `risk_control.margin_stress`. This example belongs inside `risk_control`. Replace the illustrative rates and ratios with documented assumptions and observations.

```json
{
  "margin_stress": {
    "initial_rate_pct": 5,
    "maintenance_rate_pct": 4,
    "entry_leverage": 1.2,
    "holding_leverage": 1.25
  }
}
```

1. For each entry divide gross opening notional by equity immediately before entry. For each holding mark divide gross position value by simultaneous marked equity. Aggregate concurrent exposures. Take the maximum of each series separately for the baseline and for each rerun.
2. Multiply `entry_leverage` by `initial_rate_pct` and `holding_leverage` by `maintenance_rate_pct`. Each result is a percentage of equity. Rates must satisfy 0 < maintenance ≤ initial ≤ 100.
3. If either percentage exceeds 100% at baseline or any volatility point, F1 fails, the grade is capped at C and the decision is `not_ready`. Exactly 100% passes this boundary. Incomplete evidence withholds F1. A screen pass still requires a confirmed execution check. Compare `declared_capital_check` and `effective_capital_check` in `summary.resilience.margin_stress`.

A projected breach tests whether the observed order path could be financed under the assumed rates. A confirmed engine shortfall must be reported as `capital_shortfall=true` and vetoes the score. Simulate order rejection, liquidation and replacement fills separately in the trading engine.

## 5. Build the five volatility tests

Use the [scenario template](skill/templates/scenarios-template.csv). Here is the 10× row from the standard example.

```csv
kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage
volatility,10,28,900,35,2,false,29,12,13.2
```

Multiply price changes under a documented convention, keep OHLC prices valid, round to the tick and rebuild linked timeframes. A parallel price shift preserves point differences while changing notional exposure. Multiplying all prices by ten scales point moves as well. Keep distinct experiments separate. Recompute the frozen strategy at each level. Multiplying recorded profits cannot reproduce new trades.

| Volatility | 1.5× | 2× | 3× | 5× | 10× |
| --- | ---: | ---: | ---: | ---: | ---: |
| G2 points available at that level | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 |
| G3 requires both drawdowns to stay below | 10% | 20% | 30% | 30% | 30% |
| G3 points available through that level | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 |

- **G1** · A declared budget, baseline P95 and maximum risk are required. A breach of budget zeros G1. Otherwise award one each for verified enforcement, P95 ≤2%, peak risk ≤3% and budget ≤3%.
- **G2** · At each required point, net profit after costs must be positive, trade count at least 20% of baseline and maximum initial risk no higher than the smaller of 3% of opening capital and the declared budget. Without a budget, the 3% ceiling applies and the budget stays missing.
- **G3** · Start at 1×. Include every earlier active observation, even an extra run at 4×. Reaching the threshold on either measure loses that checkpoint. Every required run through the endpoint needs at least 20% of baseline trades. Missing capital marks along the active path block the affected points.
- **G4** · Run `gap` and `execution` separately at 2× or above. Each kind earns 1.5 if all its observations have positive net, at least 20% of baseline trades and peak drawdown ≤25%.
- **G5** · Compare median initial risk in the last and first thirds of trades. A ratio ≤1.5 earns 2, above 1.5 through 2 earns 1, and a higher or missing ratio earns 0.

### Why report two drawdowns?

At each mark let `C` be opening capital, `E` equity and `H` the running high including `C`. Take the two maxima independently. Daily observations can miss intraday declines. Match the marking frequency across all runs.

| Equity sequence 100 → 80 → 200 → 170 | Formula | Maximum |
| --- | --- | --- |
| Peak drawdown | `max(100 × (H − E) / H)` | 20% on the first decline |
| Drawdown relative to opening capital | `max(100 × (H − E) / C)` | 30% on the second decline |

In `summary.resilience`, compare `first_hit_multiple` with `first_capital_hit_multiple`. A 1 means the baseline reached the threshold. A `null` means no crossing was observed. Check `missing`, `inactive`, `low_participation` and `missing_capital_multiples`. A later recovery never erases an earlier crossing.

Supply `risk_control.current_multiple` only when measured against the same reference. If current volatility exceeds the highest run with trades, `outside_range` and `revalidation_required` become true. Extend the tests beyond 10× if needed. The CLI has no live feed. Without a current reading, `outside_range` is unknown.

## 6. Interpret a result

| Raw grade | A+ | A | B+ | B | C+ | C | D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Minimum score | 93 | 85 | 78 | 70 | 62 | 55 | 0 |

The lowest applicable ceiling determines `quality_grade`. The numeric total and `raw_grade` remain visible. Peak risk includes baseline and every scenario. Volatility limits use the larger of the two drawdowns at any tested volatility level above 1×.

| Ceiling | Any one condition applies |
| --- | --- |
| B+ | Historical validation, DSR or PBO missing, required G or margin evidence missing, unverified limit, G below 12/15 or peak risk >3% |
| B | Parameters unfrozen, fewer than 100 trades, PBO ≥50%, peak risk above budget or >5%, volatility drawdown >25%, or current volatility above the active range |
| C | Failed capital check, projected margin above equity, simulated ruin ≥5%, peak risk >10% or volatility drawdown >40% |
| D | Peak risk >20% or volatility drawdown >60% |

**Coverage** measures evidence supplied. Statistics and robustness account for 30 points, 19 G evidence items for 10, execution for 20, freezing for 10, sample size for 10 and validation type for up to 20. Failed checks also count toward coverage. A coverage of 76 does not imply a 76% chance of profit.

### When the CLI withholds a score

A confirmed scenario shortfall or a peak drawdown of at least 100% in any scenario vetoes scoring, even with other mandatory fields missing. A decline equal to opening capital alone can leave positive equity after gains.

The remaining vetoes cover costs excluded, look-ahead checks marked false, absent out-of-sample validation, unclear rules, known bias, same-close fills, `validation=none`, less than one year, fewer than 30 trades, nonpositive net expectancy, profit factor below 1.1 or baseline drawdown above 50%. Leave unknown fields null so required gaps are reported as incomplete.

| Exit | Status | Meaning |
| --- | --- | --- |
| 0 | `scored` | Read the numeric result and decision. Success only confirms the calculation. |
| 1 | `incomplete` or `veto` | No numeric result. Inspect `missing` or `veto`. |
| 2 | `invalid` | Correct types, duplicate keys, units or contradictory evidence. JSON errors go to stderr. |

**Live decision** · `not_ready` follows a veto or failed execution check. `insufficient_evidence` calls for more evidence or resolution of caps, warnings or validation gaps. `manual_review` requires forward validation with complete checks and no unresolved issues. A human still decides whether the strategy is suitable.

## 7. Upgrade and verify

When migrating from 3.1, rerun 5× and 10×, populate both leverage columns and supply the baseline margin object where applicable. Legacy seven- and eight-column files load. Missing observations cannot earn the affected points. Zero-trade rows require zero net, drawdowns, risk and both leverage ratios when supplied. Omit untested runs. Older reports need their original version for reproduction. Recompute comparisons under one policy.

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

Run both suites from the repository root. The [repository tests](tests/) exercise the CLI, documentation and examples. The [packaged tests](skill/tests/) verify boundary conditions, older inputs and the margin screen. To report a problem, include the Python version, command and minimal synthetic inputs in [Issues](https://github.com/HsinPu/trading-strategy-scorecard/issues). Keep account data private.

## 8. References and licensing

The following 16 references informed the metric definitions, statistical methods and backtest interpretation. The [archive index](docs/README.md) records the original sources. **Weights, grade limits, volatility checkpoints, example margin rates and readiness rules are project research choices.** They have no cross-market calibration.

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

For Taiwan index futures, see the Taiwan Futures Exchange’s [contract specification](https://www.taifex.com.tw/cht/2/tX) for point value and [margin methodology](https://www.taifex.com.tw/cht/5/margingReqIndexFut?menuid1=12) for the link between contract exposure and margin. The demo’s 5% and 4% are illustrative. Verify the rates and rules applicable to your own period.

The code and skill are distributed under the [MIT license](LICENSE). Archived sources belong to their respective owners. This tool supports research only.
