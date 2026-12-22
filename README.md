# Trading Strategy Scorecard v4.3.0

[繁體中文](README.zh-TW.md) · [Skill](skill/SKILL.md) · [Changelog](CHANGELOG.md) · [Acceptance](docs/acceptance-v4.3.md)

## Evaluation summary · synthetic examples

| Review gate | Official /1,000 | /100 | Final grade | Eligible for manual review | Example |
|---|---:|---:|---|---|---|
| Failed | 749.00 | 74.900 | B− | No | [Default](skill/templates/metrics-example.json) |
| Passed | 930.23 | 93.023 | A | Yes | Nested selection with dense trades |

**Why does the first example lose 173.67 points?** Both accounts returned all 42 required runs between them. In a two-bar delay test they closed just 26 and 24 trades, below the 30 required on each. The 922.67 subtotal therefore hits a 749 ceiling. Both examples have confidence of 100/100. Confidence measures evidence completeness separately from performance. The second fixture uses different synthetic trades. Neither example authorizes trading or estimates the probability of profit.

Use this open scoring workflow for one instrument or a shared portfolio. It assesses a fixed model alongside a walk-forward account using the same market history. Bring your own backtest engine and transaction records.

[Run the example](#quickstart) · [Eight changes](#changes) · [Inputs](#inputs) · [Stress paths](#paths) · [Scoring](#points) · [Decisions](#decisions) · [Migration](#migration) · [Sources](#sources)

<a id="quickstart"></a>

## 1. Reproduce both outcomes

Use Python 3.10+ with the standard library. Run from the repository root in a fresh checkout. For agent use, copy the entire [skill directory](skill) into your agent’s skills folder under `trading-strategy-scorecard`. Run the first two commands for the default text and JSON reports. The next three generate a separate synthetic study, display its plan and evaluate its receipts.

```powershell
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --json
python -B -X utf8 skill/scripts/demo.py sample --nested --dense
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --plan
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --json
```

Run the same nested study as CSV tables. Each supplied table replaces the entire matching array. Omit selection replays for static mode.

```powershell
python -B -X utf8 skill/scripts/scorecard.py sample/settings.json --assets sample/assets.csv --bars sample/bars.csv --equity sample/equity.csv --trades sample/trades.csv --walk sample/walk.csv --stress sample/stress.csv --candidates sample/candidates.csv --stages sample/stages.csv --execution sample/execution.csv --scenarios sample/scenarios.csv --perturbations sample/perturbations.csv --challenges sample/challenges.csv --platform-costs sample/platform_costs.csv --selection-replays sample/selection_replays.csv --json
```

<a id="changes"></a>

## 2. Eight changes in v4.3.0

These [research rules](skill/references/review.en.md) affect different decisions. A missing receipt can withhold a score. A completed run with too few trades can earn zero locally and impose a ceiling. When multiple ceilings apply, take the lowest. For example, 10,000 historical trials, two rounds and reuse of walk and stress results give `799 − 40 − 25 − 25 = 709` before other limits.

### 1 · Validation and the official total

A veto takes priority over missing evidence. Withhold the official score and grade in either case. Otherwise take the minimum of the unrounded subtotal and every applicable numerical ceiling. Divide that result by ten for the percentage score. Grade it and apply the tightest grade restriction. Show confidence separately.

| Eligible evidence | Ceiling | Grade limit |
|---|---:|---|
| Historical only | 799, further limited by search | B |
| Untouched holdout with at least 90 calendar days and 30 trades | 899 | A− |
| Forward period with at least 180 days and 50 trades | 1,000 | A+ |
| Any eligible period has nonpositive net | 799 | B |
| Eligible, positive net, finite PF below 1.10 | 849 | B+ |

Match strategy and parameters, first disclosure after freeze, unused data and reconciled books. Require a stage start strictly after review_plan.used_through. A forward stage must also start after freeze. Attribute trades by signal and disclose carryovers. The validation label alone cannot elevate a stage. Only eligible forward validation, at least 850 and A−, complete execution checks and no outstanding limits or alerts can reach manual review. This is never trading authorization.

### 2 · Search exposure

In review_plan supply mode, source, used_through, universe, training and batches. The cutoff is the last UTC day used in design, selection feedback or rule changes. List positive integer trials and source per batch. Reconcile to selection_audit.trials and max(1, rounds) batches, including the original search if there was no feedback. Keep repeated candidates. See [The Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf) for multiple testing background.

Without an eligible independent period apply this ceiling even when D2 and D5 already earn zero. Retain the existing discounts for those two items. Count historical reuse once. Trial count includes correlated trials.

```text
size = 10 × min(10, floor(log10(trials)))
reuse = 25 × I(rounds ≥ 2 or walk_reused)
stress = 25 × I(stress_reused)
ceiling = 799 − size − reuse − stress
```

### 3 · Repeating selection

- static requires an unfitted single fixed rule designed before the first test with at most one batch and no feedback. Send empty universe, training and selection_replays. Ordinary WFE applies.
- nested requires a frozen procedure designed before the first outer test, every candidate ID in universe and an outer window of at most 366 days. Training only sees bars and labels completed through train_end. Supply every trial in every fold. Require at least two different IDs. Rank eligible candidates by highest net per trade, break ties by ascending ID and choose CASH if none qualifies.
- reconstruction is a historically selected procedure whose full search cannot be repeated inside each training cutoff. Submit empty universe and empty candidates in each receipt. Retain observed WFE but give E2 zero and limit the score to 749 and B−. Treat it as research only.

The design uses chronological [time splits](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) and [nested selection](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html). Use [build_nested](skill/scripts/selection.py) from the trusted engine. Assign provisional model IDs in walk_spec.windows. The replay callback receives only a candidate ID and its own copy of the training prefix. The deployment callback supplies the winner's module records. Register each returned model_id before exporting the final plan. Run the outer account separately. Never load executable code from an evidence file.

Each selection_replays row gives fold_id, model_id, source, prefix_id, candidates, active_modules and modules. Use the manifest's prefix fingerprint of UTC-normalized bars. Each candidate supplies model_id and trades. Match its selected net to the training CAGR. The outer walk trade carries fold_id, model_id and module_id from its signal. A missing candidate or fold withholds the total. Inconsistent winners, timestamps, cutoffs or plan IDs invalidate the submission. A digest alone cannot establish that an engine never read other files.

### 4 · Training under the deployed rule

Set training.min_trades ≥ 16, min_pf ≥ 1.10 and min_expectancy ≥ 0 in account currency. Require mean net strictly above min_expectancy. No losses leaves PF null. Count and expectancy still apply.

For every enabled module submit module_id, rule_id computed by selection.rule_identity(model_id, module), trades under the actual rule in isolation and shared trades after competition for capital. Include enabled modules with no entries. Use unique shared IDs. Nested shared receipts must reproduce every order of the winning training account. Each order includes trade_id, symbol, signal_at, entry_at, exit_at, units, gross, fees, slippage and pnl. Supply turnover for proportional costs and actual in-bound features for both module samples.

Multiply D3 by the lesser of the weakest in-bound share on either account and the weakest isolated training pass rate over enabled folds per module. Any isolated or shared failure limits the result to 749 and B−. Report counts, net, PF, mean net and qualification for both samples.

### 5 · Reversal, rotation and observed volatility

Require path-inverse and path-rotation for both accounts. The former uses reciprocal prices throughout. The latter starts in the original direction and switches every five sessions per symbol. Start both bases at the first raw open. At each switch use the previous raw and synthetic closes as P and S. Apply S × price ÷ P or S × P ÷ price, respectively. Swap high and low sources on reversal and round to the nearest tick, half up. Preserve timestamps, gaps and execution constraints and reverse directional volume consistently. Recompute signals and orders. No opposite close-to-close move during the active period limits the score to 749 and B−. Nonpositive net or finite PF below 1.10 on either path limits it to 799 and B.

Classify original trades only. Use the most recent session start by signal time. Compare the immediately preceding completed session of that clock group using (high − low) / open against the 45th sorted observation of the preceding 60, excluding the session tested. Require positive range, a nonconstant reference and a value at or above the threshold. Count warmup separately. Require max(30, ceil(symbol trades / 5)) qualifying trades per account and symbol. Thin evidence, nonpositive net or finite PF below 1.10 limits the result to 799 and B.

### 6 · Stress coverage

Missing runs or absent two-sided target evidence withhold the score. Observed insolvency vetoes it. Primary and compound stress replays need max(30, ceil(ledger trades / 5)) trades each. A completed but thin or empty replay limits the result to 749 and B−. Give the corresponding G2, G3 or G4 component zero where applicable. E3 handles perturbations. The single-symbol example needs 14 primary replays, three perturbation runs and four compound runs per account, 42 in total.

Record the raw minimum, first nonpositive quote and affected bar count before applying a one-tick floor for the engine. An invalid path earns no affected stress credit and limits the result to 749 and B−. Raw target hit counts on an invalid path provide diagnostics only and cannot establish mandatory coverage. Register assets.entry_ceiling where a fixed entry limit exists. If at least 90% of synthetic closes exceed it, cap at 749 and B−. Check actual rejected orders separately.

### 7 · Last 30 and 50 trades

Sort each account by UTC exit time and trade ID. Move each window one trade at a time. Rebase each closed-trade equity path at original capital. Track first failure, worst net, maximum drawdown, failure count and latest observation. Preserve intraday checks separately. Require net above zero, finite PF at least 1.10 when losses exist and absolute drawdown below 10% of opening capital. One failing latest window limits the result to 799 and B. Both failing on a single account limit it to 749 and B−. An unavailable window limits it to 849 and B+. Earlier failures remain visible. Overlapping observations are dependent.

### 8 · Platform reconciliation

In cost_spec supply basis, source and rates keyed by symbol. Round-trip fee and slippage are per unit. Each amount is its fixed rate times units plus fee_bps or slippage_bps times two-sided turnover divided by 10,000. Reconcile gross before friction minus fees and slippage to pnl on both accounts and training fills within half a currency unit plus floating-point tolerance. Avoid charging embedded slippage twice. Missing ledgers withhold the total. Contradictions inside the engine ledger invalidate it.

- platform supplies every fixed trade by ID with symbol, signal_at, entry_at, exit_at, units, gross, fees, slippage, pnl and source. For each of clock, volume and roll give an [engine, platform] pair of source labels in cost_spec.alignment. Only matching evidence can preserve existing F6 credit.
- aggregate supplies start, end, trades, pnl and source for disjoint periods covering all fixed exits by UTC day. Align cross-period allocations first. A match still limits the total to 849 and B+ and F6 earns zero.
- assumed supplies no platform rows. Limit the result to 849 and B+ and F6 to zero.

Mismatches limit the result to 749 and B−. Infer equivalent total cost per unit from gross minus statement net divided by total units only if trade counts agree. An annual report cannot establish the fee and slippage breakdown.

<a id="inputs"></a>

## 3. Assemble two ledgers

Start with the [blank schema](skill/templates/metrics-template.json). Freeze rules, instrument universe, cost model and selection history before evaluation. Use UTC timestamps and reconcile daily equity with completed trades. Preserve signal, order, entry and exit times, `stop_distance`, initial risk, units, gross P&L, fees and slippage. Never fill unknowns from the demo.

The fixed account replays the final model over history. The [walk-forward account](skill/references/walkforward.md) activates each model only after its training cutoff. Link each trade to the [registered window](skill/scripts/walkforward.py). Compare on matching signal dates. Keep independent holdouts apart from historical reconstruction. See the [scoring contract](skill/references/scorecard.md).

<a id="paths"></a>

## 4. Connect a replay engine

1. Run `--plan` on the study. Save `plan_id`, `walk_plan_id` and market IDs. The [demo](skill/scripts/demo.py) illustrates how to return evidence.
2. Follow the [replay protocol](skill/references/resilience.en.md). Feed generated prices to the original engine and rebuild signals, orders, fills, costs, open equity and funding events. Restart directional target counts at walk deployment.
3. Return [scenarios](skill/templates/scenarios-template.csv), [perturbations](skill/templates/perturbations-template.csv) and [challenges](skill/templates/challenges-template.csv) against their parent IDs. Compare `dual.total_complete` with `dual.total_required`, then inspect counts and invalid prices per run.

<a id="points"></a>

## 5. Reconstruct all 1,000 points

| Layer | Maximum | Items and weights |
| --- | ---: | --- |
| A · Profitability | 120 | A1 annual excess return 50 · A2 net expectancy in risk units 40 · A3 profit factor 30 |
| B · Losses | 180 | B1 maximum drawdown 70 · B2 time underwater 40 · B3 worst month 35 · B4 losing streak 35 |
| C · Risk-adjusted return | 100 | C1 Sharpe 40 · C2 Sortino 30 · C3 Calmar 30 |
| D · Statistical evidence | 120 | D1 closed trades 15 · D2 DSR 30 · D3 system quality number 15 · D4 removing the three largest winners 30 · D5 PBO 30 |
| E · Robustness | 180 | E1 profitable walk-forward windows 40 · E2 walk-forward efficiency 25 · E3 sensitivity 35 · E4 costs 30 · E5 market regimes 25 · E6 Monte Carlo 25 |
| F · Execution | 100 | F1 capital 20 · F2 market risk 20 · F3 delays 20 · F4 exposure 10 · F5 data and outages 10 · F6 native platform 10 · F7 paper trading 10 |
| G · Risk control | 200 | G1 planned and realized risk 40 · G2 profit retention under volatility 50 · G3 drawdown tolerance 60 · G4 gap and execution stresses 30 · G5 risk drift and volatility scaling 20 |

The [17 curves](skill/scripts/anchors.py) interpolate linearly between anchors and hold the endpoint outside the range. Sum the 33 items at full precision, apply any numeric cap, then divide the official total by ten for the percentage scale. The eight changes above act on these underlying rules.

- **D2 and D5.** Record `selection_audit.rounds`, `trials`, `walk_reused`, `stress_reused` and `source`. Count all trials for the Deflated Sharpe Ratio (DSR) and distinct return paths for the Probability of Backtest Overfitting (PBO). Deduct 25% of each item's initial points once for two or more rounds or walk reuse and a further 25% for stress reuse. Two deductions retain half. Raw statistics remain visible.
- **D4 and E3.** D4 removes up to three largest winners from walk net B and awards `30 × clip(remaining net / B / 0.8)`. E3 compares each parameter result with its unchanged parent on identical prices. The worst absolute percentage deviation receives full credit through 10%, half at 30% and zero from 60%. A nonpositive or undersampled pair zeros its component. Use the [specific sample rules](skill/references/resilience.en.md) for extreme variants.
- **E4–E6.** The two higher-cost runs need PF ≥ 1.10, then earn up to 10 and 20 points by clipped net retention. E5 awards 25 times the share of preregistered regimes with at least 30 trades and positive net. Declare at least three regimes and retain empty ones. E6 scores single-trade resampling and reports blocks of five and ten as additional evidence.
- **F1–F7.** Combine [profiles and traits](skill/scripts/margin.py) such as `stocks` with `intraday`. Check `@account` for portfolios. For margined products, apply the initial rate to pre-entry leverage and maintenance to marked holding leverage. A projected utilization above 100% fails F1. An observed funding shortfall vetoes the score.
- **G1.** Award 15 for verified risk-limit enforcement, 10 for baseline 95th-percentile initial risk ≤ 2%, 10 for peak planned risk ≤ 3% and 5 for a declared budget ≤ 3%, measured against opening capital. A breach or confirmed absent budget gives zero. An unknown budget needs evidence. Let P and B be the worst realized loss-over-plan and loss-over-budget fractions and M the worst loss divided by budget, each maximized separately over the baseline, primary and compound runs. Multiply planned points by `0.5 + 0.125(1−P) + 0.125(1−B) + 0.25 × clip(2−M)`.
- **G2 and G3.** Each volatility family contributes 55 points. At each level G2 earns `5 × clip(net / baseline net)`, zero if initial risk exceeds the lower of the budget and 3% (use 3% with no budget). Let D be the worse drawdown against peak equity or opening capital and H the worst through this level including intervening tests. With L at 10%, 15%, 20%, 25% and 30%, G3 earns `4 × clip(1−D/L) + 2 × clip(1−H/L)`. Fewer than `max(30, ceil(0.20 × baseline trades))` closes zeros this level only. The drawdown stays in H.
- **G4.** Gap, execution, compound adaptive and compound target each contribute at most 7.5. For each run multiply 7.5 by clipped net retention and `clip(1 − drawdown / 25%)`. Use peak drawdown for the first two categories and the worse denominator for compounds. A thin run earns zero locally. The compound cases delay entry and exit by one and two actual bars at double all-in cost. Retain each category minimum.

<a id="decisions"></a>

## 6. Read the decision before the score

Open each assessment with the [summary](skill/references/scorecard.md#評分總結). Report verdict, both scores, final grade, review eligibility, decisive evidence, validation stage and confidence before the detail. Read `summary.review_reasons`, `caps` and `score_caps`.

| CLI result | Exit | Interpretation |
| --- | ---: | --- |
| `scored` + `manual_review` | 0 | Eligible for human review only. |
| `scored` + `not_ready` or `insufficient_evidence` | 0 | Retain the official score. State the failed checks or missing qualifications. |
| `incomplete` | 1 | Show the evidence gap and verified items. Withhold score and grade. |
| `veto` | 1 | A confirmed disqualifier takes priority over missing evidence. Withhold score and grade. |
| `invalid` | 2 | Correct the malformed input. With `--json` read the diagnostic on stderr. |

Audit failures, known bias, a same-close fill or no validation can veto a study. Both baselines must meet the duration rule (at least 1.0 year using 365.25 days), 30 trades, positive net and expectancy, PF ≥ 1.10 and peak drawdown ≤ 50%. Check for insufficient funds everywhere. A verified item can survive a veto.

| A+ | A | A− | B+ | B | B− | C+ | C | D |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ≥950 | ≥900 | ≥850 | ≥800 | ≥750 | ≥700 | ≥650 | ≥600 | <600 |

Read `summary.uncapped_score` alongside `summary.score_caps`. The binding limits appear in `summary.capped_by`. Apply grade ceilings after grading the unrounded official score. Check `review.recent`, `review.real_high` and `diagnostics.deterioration` before reading `summary.live_decision`. Only `manual_review` clears the review gate.

<a id="migration"></a>

## 7. Migrate historical studies

Rebuild the plans, selection evidence, platform reconciliation and engine receipts. Changing the version string alone will fail validation. Compare only scored studies with matching versions, denominators and `comparison_key`. Keep [v4.2.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.2.0) with its [acceptance record](docs/acceptance-v4.2.md).

Keep older reports with their original code. See [v4.1.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.1.0) and its [acceptance record](docs/acceptance-v4.1.md), [v4.0.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.0.0) and its [record](docs/acceptance-v4.md), or [v3.4.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v3.4.0) for the [historical examples](examples/README.md).

<a id="sources"></a>

## 8. References and license

The [source index](docs/README.md) preserves 16 publications and the exchange links below. They document statistical concepts, market conventions and limitations. The weights, cutoff values, retention factors, stress schedules and score caps are project policies. They have no universal calibration.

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
