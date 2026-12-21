# Trading Strategy Scorecard

**v4.2.0** · English · [繁體中文](README.zh-TW.md) · [Installable skill](skill/SKILL.md) · [Changelog](CHANGELOG.md) · [Release checks](docs/acceptance-v4.2.md)

How much of a backtest survives when each trade uses only the model available at the time? This Python tool answers that question by reconciling two accounts on the same market history. The **fixed account** replays the final design. The **walk-forward account** deploys the model frozen before each test window. Your own engine executes orders and records equity. The scorecard builds the stress plan, checks the evidence and allocates 1,000 points across 33 items.

## Evaluation summary · synthetic example

| Strategy and period | Verdict | Official /1,000 | Score /100 | Final grade | Human review |
| --- | --- | ---: | ---: | --- | --- |
| [Single asset](skill/templates/metrics-example.json) · 2020-01-01 to 2021-02-03 | **Passed** | **922.67** | **92.267** | **A** | Eligible |

The fixture clears the 850-point and A− thresholds with all execution checks recorded, no remaining restrictions and **38/38** required replays. Its risk score is **174.84/200**. The forward stage and execution records are synthetic. Confidence **100/100** describes evidence coverage. A pass allows human review only.

[Run the example](#quickstart) · [Seven changes](#changes) · [Inputs](#inputs) · [Stress paths](#paths) · [Scoring](#points) · [Decisions](#decisions) · [Migration](#migration) · [Sources](#sources)

<a id="quickstart"></a>

## 1. Run a complete example

Use Python 3.10 or newer. The scorer uses the standard library. From the repository root, run the text report, then inspect the same result as JSON.

```powershell
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --json
```

To install the agent skill, copy the entire [skill directory](skill) into your agent's skills directory under the name `trading-strategy-scorecard`. Keep the scripts, templates, references, tests and license together. When working inside the installed directory, omit the `skill/` prefix.

Generate a fresh `sample` directory to inspect the synthetic engine's inputs. The plan contains the price paths and all required tests. The final command scores the results that the example generator has already produced.

```powershell
python -B -X utf8 skill/scripts/demo.py sample
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --plan
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --json
```

The split-file call below gives the same JSON result. The nested `walk_spec` and `walk_account` stay in `settings.json`. The CSV files supply the top-level tables.

```powershell
python -B -X utf8 skill/scripts/scorecard.py sample/settings.json --assets sample/assets.csv --bars sample/bars.csv --equity sample/equity.csv --trades sample/trades.csv --walk sample/walk.csv --stress sample/stress.csv --candidates sample/candidates.csv --stages sample/stages.csv --execution sample/execution.csv --scenarios sample/scenarios.csv --perturbations sample/perturbations.csv --challenges sample/challenges.csv --json
```

For your own study start from [blank settings](skill/templates/metrics-template.json). Use original data, actual model records and your engine's execution evidence. Never copy the fixture's audit answers.

<a id="changes"></a>

## 2. Seven changes in v4.2.0

Follow [the paired-account contract](skill/references/walkforward.md) and [implementation](skill/scripts/walkforward.py). Each example below names the output to inspect. Unless stated otherwise, example arithmetic illustrates the rule independently of the packaged fixture. `clip(x)` limits a value to the interval [0, 1].

### 1 · Score the decisions that could have been made

A final model can benefit from seeing the entire development period. Keep that replay for comparison. For eligibility and performance, reconstruct each decision from the model trained before its window. At least two consecutive test windows must reach the end of the evaluation. Assign a trade by **signal time** and keep the original model on a carried position. Retrain on truncated data and check that every training label, including the latest allowed exit, was observable by the cutoff.

| Evidence | What it determines |
| --- | --- |
| `walk_baseline` | A–C, D1, D3, D4 and E4–E6. This includes return, drawdown, losing streak, trade count, costs and simulations. |
| `baseline` | The fixed research family for D2/D5 and the independent validation stages. |
| `diagnostics` and `dual` | Matched-window deterioration, module evidence and the combined stress points. |

In the example the fixed ledger contains 134 trades. Deployment starts on 2020-01-31 and produces 124 trades. D1 uses **124** and earns **14.88/15**. The date difference makes comparing the two full-period net profits misleading. Use the matched interval in change 2. Missing walk trades cannot be replaced with the fixed account's PF. Reusing historical windows to select a design keeps them historical.

### 2 · Charge for deterioration and dependence on a single window

**E2 · 25 points.** For each window pair convert the training and test growth rates to annualized decimals. For each side, weight `log(1 + CAGR)` by test-window calendar days, take the weighted mean, then exponentiate and subtract one. Walk-forward efficiency (WFE) divides test growth by training growth. Compute it once for all windows and again after dropping each training/test pair. A nonpositive remaining training rate gives that omission zero. The complete training aggregate must be positive.

Use the smallest of these efficiencies on the [E2 curve](skill/scripts/anchors.py). Then compare closed trades whose signals fall in the common deployment period. Let `Rnet` be walk net divided by fixed net and `Rtrade` be walk mean net per trade divided by fixed mean net per trade. Each ratio is clipped separately and a nonpositive denominator gives zero.

**E2 = curve(minimum WFE) × min(clip(Rnet), clip(Rtrade)).** For example, full WFE of 0.80 falls to 0.40 when the best window is omitted. The curve gives 8.3333 points. If total net retention is 60% and per-trade retention is 45%, the result is **3.75/25**. Inspect `diagnostics.deterioration` for the paired profits, window records and `omit_wfe`. A high full-period ratio can now coexist with a low score.

### 3 · Stress both accounts and keep the weaker evidence

Execute every task and challenge twice, once per account. Share `market_id` and prices. The fixed receipts use `plan_id`. The walk receipts place `walk_plan_id` in their own `plan_id` field. Warm-up history can establish a volatility scale. Only eligible prices after deployment count toward walk target hits. Verify actual orders and the model used in each window separately from the hashes.

| Component | How two sets of evidence produce one score |
| --- | --- |
| E3 | Take the lower of the two regular scores out of 15 and the lower extreme score out of 20. Add them. |
| F1 and G1 | Check margin utilization on both accounts. Keep the lower G1 after realized losses. |
| G2 and G3 | At each level retain the entire lower-scoring **pair**. For portfolios take the weakest joint or single-asset pair within each account first. |
| G4 and G5 | Use the lower score in each of four G4 categories, then add them. Apply change 5 to the lower G5 drift score. |

If the accounts earn (4, 1) and (2, 4) on G2/G3, keep **(4, 1)** because 5 is less than 6. Mixing those two runs would create a pair no account experienced. Check `dual.selected`, `dual.g4` and `items.E3.raw`. A missing mandatory replay withholds the score. An actual funding shortfall vetoes it even on an unselected variant.

### 4 · Check whether deployed signals were covered by training

**D3 · 15 points.** Before testing, declare each entry module and its training eligibility rules in `walk_spec.modules[].bounds`. Numeric limits are inclusive. Categorical values use a list of strings. Every baseline trade in both accounts supplies exactly those features and a timestamp no later than the order. A fitted module requires explicit bounds. A non-fitted rule may use an empty bounds object.

A trade is covered only if every feature satisfies the declared rules. Compute the covered fraction per module and per account. An empty module has zero coverage. Multiply walk SQN curve points by the **lowest** fraction. Coverage below 100% caps the grade at B. For example, if training required at least three votes and 8 of 40 orders used only one or two, that module covers 80%. A 12-point SQN becomes **9.60/15** if this is the weakest group.

Look up `diagnostics.walk.modules` and `diagnostics.fixed.modules` for `outside_ids`, counts and net results. A trade outside the training range is measurable evidence. A missing feature or future observation is an input problem. Matching declared bounds alone cannot establish statistical similarity.

### 5 · Measure stop distance against volatility known before the order

**G5 · 20 points.** A fixed monetary risk limit can stay unchanged while the market moves much farther inside the same time interval. Record positive `stop_distance` and `volatility` in identical units. Document the estimator and lookback in `volatility_source`. If there is no explicit stop, document and substantiate an equivalent initial loss distance before the test. Leave the evidence missing if no defensible measure exists.

1. In each account, calculate the original risk drift score. Divide median initial risk in the last third of trades by that in the first third, ordered by entry. Score 20 up to 1.5, zero from 2 and `40 × (2 − ratio)` in between.
2. Independently group by module and symbol. Sort by pre-order volatility, breaking ties by trade ID. Take `floor(N/3)` observations at each end. Let L and H be the medians of the individual stop-to-volatility ratios in the low and high groups.
3. Multiply the lower account drift score by the weakest `min(L/H, H/L)` across all groups. A group with constant volatility or fewer than three observations provides zero scale credit.

In the example the walk group has 124 trades, with 41 per tail. L = 2 and H = 1.3333. The weakest factor is two thirds, so **G5 = 13.33/20**. See `diagnostics.walk.stop_scales` and its fixed counterpart. The ratio measures consistency. It cannot identify a profitable stop distance.

### 6 · Evaluate each entry module on its own

**E1 · 40 points.** First score the proportion of profitable windows for the entire walk account. Next count profitable windows for each registered module on the same calendar. Inactive and break-even windows stay in the denominator. A module has zero reliability if it has fewer than 30 walk trades, nonpositive net or a defined profit factor (PF) below 1.10. Otherwise its reliability equals its fraction of profitable windows.

Multiply the pooled curve score by the weakest module's reliability. Zero reliability caps the grade at B. If the portfolio profits in all five windows and its weaker eligible module profits in three, E1 becomes **40 × 3/5 = 24**. Read `diagnostics.walk.modules` for each module's counts, net, PF, `folds` and `profitable_folds`. Register all entry families in advance so a weak family cannot disappear after inspection.

### 7 · Cap the official score after a qualifying validation failure

A large historical subtotal can hide recent losses. First reconcile the held-out or forward window against the frozen strategy and parameter IDs, evidence of independence, dates, trade count and first use. Only eligible stages activate these numeric limits.

| Eligible stage result | Official points at most | Grade at most |
| --- | ---: | --- |
| Net ≤ 0 after costs | 799 | B |
| Net > 0 and defined PF < 1.10 | 849 | B+ |
| Net > 0 and PF ≥ 1.10 | No additional numeric cap | Other limits still apply |

For a subtotal of 912, a qualifying loss yields **799/1,000 and 79.9/100**. A smaller subtotal stays smaller. If multiple limits apply, use the strictest. Neither failure permits human review. Read `summary.uncapped_score`, `score_caps` and `overall_score` together. An undersized stage cannot prove success. A historical-only evaluation does not invent later observations. Nonpositive net for either entire account still vetoes the total.

<a id="inputs"></a>

## 3. Build the two ledgers

Use `version = "4.2.0"`, `schema_version = 4` and `max_score = 1000`. See the [full schema](skill/references/scorecard.md), [replay protocol](skill/references/resilience.en.md) and [synthetic engine](skill/scripts/demo.py). Keep unknown assertions null or absent and verify audit statements with the strategy owner.

| Where | What to supply |
| --- | --- |
| Top-level settings | Strategy and parameter IDs, freeze and first-use records, account, currency, positive starting capital, reconciliation unit, benchmark in annual percentage points, sizing, costs, fill rule and exceptions. Record inclusive UTC accounting dates and offset-aware ISO timestamps. |
| `assets` and `bars` | Instrument profile and traits, tick, point value, session start and label, unmodified OHLC, target mode and levels. Keep a common start for sessions crossing midnight. Preserve warm-up bars. |
| `walk_spec` | `source`, `volatility_source`, `modules` with unique IDs and bounds, and ordered `windows`. Each window carries a unique string `fold_id`, a frozen `model_id` and ISO dates `train_end < start ≤ end`. A static design can reuse its model ID. |
| `walk`, `candidates` and `stages` | Match the registered dates exactly. Add `is_cagr` and `oos_cagr` as decimals. Align daily candidate returns with the fixed account including the evaluated path. Document independence and observation times for each validation stage. |
| Each account | `equity`, `trades`, `stress`, `base_exposures`, `base_shortfall`, any `first_shortfall_at`, `scenarios` and `challenges`. The fixed account is at the root. The nested `walk_account` adds its own `source` and `plan_id`. Use identical capital, asset terms and fill assumptions. |
| Optional intraday valuation | Supply both `intraday` arrays or pair `--intraday` with `--walk-intraday`. Recalculate peak drawdown, duration, Calmar and both G3 denominators. Keep the daily comparison. |
| Execution and simulations | Source each applicable `execution` check. Record `simulation.runs`, `seed` and `maintenance`. Reprice the 1.5× and 2× cost cases in the engine and reconcile the ordinary parameter runs to each account's `stress` table. |

For every closed trade retain the unique ID, symbol, signal, order, entry and exit times, net P&L, fees, initial risk, regime and regime classification time. Add the following fields to both ledgers, with `fold_id` required on the walk side. This fragment illustrates one module registered with `{"id":"entry","bounds":{"prior_move":{"min":0}}}`.

```json
{
  "fold_id": "2",
  "module_id": "entry",
  "features": {
    "prior_move": 12
  },
  "observed_at": "2020-10-02T08:00:00Z",
  "stop_distance": 24,
  "volatility": 12
}
```

**Reconciliation.** Start each daily series with the preceding day's opening capital row. Include every calendar date, net flow and open P&L. Ending equity less opening equity and net deposits must equal closed net plus the change in open P&L within `unit`. Check both full periods and each active window. For a test window of d days, use `(1 + window net / original capital)^(365.25/d) − 1`. Continue the ledger across windows. Reset only the denominator for this annualization.

<a id="paths"></a>

## 4. Rebuild the market and return receipts

Register `fitted`, the search record and [parameter changes](skill/templates/perturbations-template.csv) before examining results. Include deployment changes and, for fitted models, training changes. Run `--plan` and resolve `missing`. Use the original execution engine to recalculate signals, risk, fills, costs, positions and marked equity on every path.

**Adaptive volatility.** Group completed sessions by instrument and session label. Let a be the median range of the latest five completed sessions and b the median of the preceding 60. For each nominal k in 1.5, 2, 3, 5 and 10, apply `1 + (k − 1) × min(2, max(0.25, b/a))`. With a = 200, b = 100 and k = 5, the effective multiplier is 3. Mark warm-up and zero-range fallbacks at k. Every session group needs usable history. Inspect `coverage` to see how far the tests actually reached.

**Bidirectional targets.** Register five increasing positive moves per asset in points or percentages of a reference price known at freeze time. Check that tick rounding preserves five distinct levels. A 10% move from 200,000 equals 20,000 points. Compute W as the highest high less the lowest low of the previous five complete sessions across labels. Use `max(1, target/W)`. When the span is unavailable or zero, use one and clear the measurement reference.

For both path families, move each original OHLC price relative to the previous original close, multiply the difference, add the previous synthetic close and round to tick. The target anchor influences nominal exposure. Starting at the first eligible synthetic open, measure closes across sessions. Reset to a qualifying close on each hit. A 200,000 → 220,000 → 200,000 sequence can fulfill both directions over several sessions. An intrabar touch alone earns no hit. Check `directions` and `walk_directions` for every stressed symbol. The stress design estimates conditional performance without forecasting the date or probability of a move.

**Replay count.** Each account needs five adaptive tests, five target levels, a doubled gap and doubled execution stress. A portfolio with M ≥ 2 symbols needs the joint target run plus M single-symbol runs per level, always trading the full portfolio. For P perturbations and H extreme parents (the highest adaptive and all highest targets), add `P × (1 + H) + 2 × H` replays per account.

| Example with one perturbation | Primary | H | Parameter | Compound | Per account | Both accounts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| One instrument | 12 | 2 | 3 | 4 | 19 | **38** |
| Two instruments | 22 | 4 | 5 | 8 | 35 | **70** |

Both baselines and the E4 cost summaries are separate. Inspect `dual.total_complete` and `dual.total_required`. For each [scenario](skill/templates/scenarios-template.csv) and [challenge](skill/templates/challenges-template.csv), return IDs, source, fills, path, open P&L change, exposures and shortfall timing. Match `parent_id` to its control. Verify the actual delay on **both** legs and doubled total friction for compound tests. Return neither prices nor direction counters in result rows. Keep original orders and full paths for independent checks.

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

The [17 curves](skill/scripts/anchors.py) interpolate linearly between anchors and hold the endpoint outside the range. Sum the 33 items at full precision, apply any numeric cap, then divide the official total by ten for the percentage scale. The seven changes above act on these underlying rules.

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

Use the unrounded official score for the raw grade, then apply the strictest grade ceiling. Historical validation is capped at B. An independent untouched period needs **90 calendar days and 30 complete trades** for an A− ceiling. Forward validation needs **180 days and 50 complete trades** from newly observed data after freeze for an A+ ceiling. Reconcile both stages and document first use, independence and matching IDs. Carry-in P&L belongs in equity but does not increase completed trade counts.

| Other ceiling | Any one condition suffices |
| --- | --- |
| A− | 30–99 trades or native F6 or paper F7 unverified |
| B+ | G below 150, missing DSR or PBO, no budget, unverified or failed enforcement, or maximum initial risk above 3% |
| B | Unfrozen design, uncovered training conditions, zero module reliability, PBO ≥ 50%, budget breach, risk above 5%, stress drawdown above 25%, current volatility outside the tested range or failed F2–F7 |
| C | Initial risk above 10%, stress drawdown above 40%, simulated ruin ≥ 5%, failed F1 or projected margin above equity |
| D | Initial risk above 20% or stress drawdown above 60% |

Missing F1–F5 evidence withholds the score. Unverified F6/F7 earn zero. Evidence confidence covers statistics (30), replays (10), execution (20), freeze (10), sample size (10) and validation (20). A documented failure counts as evidence. **Human review requires at least 850 points, final grade A− or higher, qualifying forward evidence, all applicable checks passed and no unresolved warning or ceiling.**

<a id="migration"></a>

## 7. Verify and migrate

Run both suites from the repository root. The [v4.2.0 acceptance record](docs/acceptance-v4.2.md) includes expected outputs and negative cases.

```powershell
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

1. Keep older reports with their original code. See [v4.1.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.1.0) and its [acceptance record](docs/acceptance-v4.1.md), [v4.0.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.0.0) and its [record](docs/acceptance-v4.md), or [v3.4.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v3.4.0) for the [historical examples](examples/README.md).
2. Recover the search history and raw prices. Register modules and windows, produce a fresh plan and rebuild both ledgers. A version string edit cannot supply missing evidence.
3. For batch comparisons pass self-contained JSON files together. A delta against the first file requires two scored results with the same version, denominator and `comparison_key`. The key includes the walk design and intraday mode. Keep different versions separate.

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
