# Trading Strategy Scorecard

**v4.1.0** · English · [繁體中文](README.zh-TW.md) · [Skill](skill/SKILL.md) · [Changelog](CHANGELOG.md) · [Acceptance record](docs/acceptance-v4.1.md)

A Python command-line tool and agent skill for reviewing a trading strategy. Your backtester executes the strategy. The scorecard builds stress paths, reconciles trades and equity, and explains how 33 items add up to 1,000 points. You can inspect the evidence even when the tool withholds a total.

## Evaluation summary · synthetic example

| Strategy and period | Verdict | Official score /1,000 | Score /100 | Final grade | Human review |
| --- | --- | ---: | ---: | --- | --- |
| [Single asset](skill/templates/metrics-example.json) · 2020-01-01 to 2021-02-03 | **Passed** | **928.87** | **92.887** | A | Eligible |

The example clears 850 points and the A− minimum, passes the execution checks and has no remaining restrictions. All **19/19** required replays are present. Two of them earn zero for insufficient trades. The risk layer still earns **181.504113/200**.

The forward window and execution records are simulated. **Evidence confidence is 100/100** and measures coverage separately from performance. A pass permits human review only. No score authorizes trading.

[Quick start](#1-quick-start) · [Four changes](#2-four-changes-in-v410) · [Inputs](#3-build-an-evidence-bundle) · [Market replays](#4-build-and-check-the-stress-paths) · [Points](#5-how-the-1000-points-add-up) · [Decisions](#6-read-the-decision) · [Migration](#7-verify-and-migrate) · [Sources](#8-references-and-license)

## 1. Quick start

Use Python 3.10+ with the standard library. Run the commands from the repository root. For agent use, copy the contents of [skill/](skill) into a directory named `trading-strategy-scorecard` under your agent's skills folder. Keep `SKILL.md`, scripts, templates, references and tests together. Inside the installed directory, omit the `skill/` prefix.

Run the packaged example once as a report and once as machine-readable JSON.

```powershell
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --json
```

To inspect the inputs, have [demo.py](skill/scripts/demo.py) write a synthetic bundle into a **new** directory. The plan command prints the market paths and list of required runs. The last command scores the supplied results.

```powershell
python -B -X utf8 skill/scripts/demo.py sample
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --plan
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --json
```

For a real strategy, begin with [blank settings](skill/templates/metrics-template.json). Supply your own market data, run the plan in the originating engine and return the resulting ledgers. Never copy the example's audit answers, costs or simulated execution checks into an assessment.

## 2. Four changes in v4.1.0

The weights and grade thresholds are unchanged. The new checks ask how the strategy was chosen, what happens to nearby parameters in extreme markets, how losses compare with the plan, and how the account behaves when execution deteriorates at the same time as volatility rises.

| Check | Points available | What to inspect in the example | JSON field |
| --- | ---: | --- | --- |
| [D2 and D5](#d2-and-d5-reuse-of-evaluation-results) | 30 + 30 | One search batch, no reuse, 0 + 30 points | `baseline.selection_audit` |
| [E3](#e3-parameter-sensitivity-on-matched-prices) | 15 + 20 | Worst change of 4.3253% in both groups, 35 points | `baseline.sensitivity` |
| [G1](#g1-planned-risk-and-realized-losses) | 40 | Seven losses above plan in 26 trades reduce 40 to 38.653846 | `resilience.actual_risk` |
| [G4](#g4-execution-under-extreme-volatility) | 4 × 7.5 | Two thin compound runs reduce this item to 13.633267 | `resilience.g4_points` |

The following calculations use net profit after all trading costs. `clip(x)` clamps a value to the interval [0, 1]. Only the displayed numbers are rounded.

### D2 and D5. Reuse of evaluation results

In v4.0.0, D2 and D5 used the two statistical curves directly. In v4.1.0, the search log also affects the points. A strategy may be revised repeatedly after reviewing the same walk-forward period. A stress test can also become a selection criterion. Record these decisions even if several candidates produced identical returns.

Include this structure in the settings. The values below come from the example. `fitted` describes whether the strategy estimates a model and determines which E3 runs are necessary.

```json
{
  "fitted": false,
  "selection_audit": {
    "rounds": 1,
    "walk_reused": false,
    "stress_reused": false,
    "trials": 3,
    "source": "demo.py synthetic single batch"
  }
}
```

- `rounds` counts batches of decisions informed by the same historical evaluation period. Use 0 for no inspection, 1 for one fixed batch. An identical rerun for reconciliation adds no round. `walk_reused` and `stress_reused` record whether either result influenced selection or redesign.
- `trials` counts individual settings, including earlier trials and repeated return paths. Supply a traceable search log in `source`. With `candidates`, the trial count must match its return columns. Missing disclosure withholds the score. Contradictory counts are invalid input.
- D2 uses the Deflated Sharpe Ratio (DSR) across all trials. D5 estimates the probability of backtest overfitting (PBO) on distinct paths. The tool reports 8, 10, 12 and 14 blocks for combinatorially symmetric cross-validation and scores the 12-block result.

First score each statistic on its own curve. Multiply each result by the same factor, with `I` equal to 1 for a true condition and 0 otherwise.

`factor = 1 − 0.25 × I(rounds ≥ 2 OR walk_reused) − 0.25 × I(stress_reused)`

| Repeated history or walk-forward selection | Stress selection | Fraction of each curve score kept |
| --- | --- | ---: |
| No | No | 100% |
| Yes | No | 75% |
| No | Yes | 75% |
| Yes | Yes | 50% |

The first condition counts once even if both parts are true. With both discounts, a combined 60 becomes 30. **In the packaged example**, D2 starts at 0 and D5 at 30. Changing only the disclosure to two rounds and both flags to true reduces D5 to 15 and the total from 928.87 to **913.87**. DSR and PBO themselves stay fixed.

Inspect `before`, `deduction` and `points` under `baseline.selection_audit.D2` and `D5`. The adjustment cannot restore the independence of an inspected window or remove a `known_bias` veto. Check the search log against the disclosure.

### E3. Parameter sensitivity on matched prices

In v4.0.0, all 35 points depended on the largest change in the ordinary parameter summaries. A parameter can look stable in ordinary conditions and fail when market moves are amplified. E3 gives **15 points to original prices** and **20 to all extreme markets combined**. It isolates parameter changes by using the unchanged strategy on the same price path as the comparison.

1. Before reviewing outcomes, register every change in [perturbations](skill/templates/perturbations-template.csv) with a unique `variant`, its `scope` and a description in `change`. Include original and new values. Test nearby values on both sides where feasible. Every strategy needs at least one `deployment` change.
2. With `fitted: true`, include `training` changes as well. Refit only on the permitted original training data, record the window and method, then use that fitted model on each path. With `fitted: false`, omit training variants.
3. Run each variant with ordinary execution rules on the original market (`parent_id = baseline`), the highest adaptive level including any higher registered level, and every level-five target path. Include the joint and individual paths for a portfolio. Reconcile the original-market `stress` row with the corresponding replay, within `unit` for net profit, and check profit factor (PF) when defined.
4. For each pair compute `deviation_pct = 100 × abs(variant_net / unchanged_net − 1)`. A gain and a decline of the same size count equally. Use the largest deviation within each of the two groups. Interpolate linearly between the following values.

| Worst deviation | Fraction kept | Original prices /15 | Extreme prices /20 |
| --- | ---: | ---: | ---: |
| ≤ 10% | 100% | 15 | 20 |
| 30% | 50% | 7.5 | 10 |
| ≥ 60% | 0% | 0 | 0 |

**Worked example.** On original prices net profit falls from 100,000 to 70,000, a 30% change. On an extreme path the unchanged strategy earns 50,000. A variant earning 20,000 or 80,000 on that path has a 60% deviation. E3 earns **7.5 + 0 = 7.5/35**. The packaged example instead compares 1,106 with 1,156 on original prices and earns all 35 points across the two groups.

For `N` baseline closes, the unchanged parent and the regular variant each need `max(30, ceil(N/5))` closes. An extreme variant uses its own regular count in that formula. A thin pair or nonpositive net on either side zeros that **entire component**. Missing required evidence withholds the total. A verified nonpositive baseline or actual funding failure triggers a veto.

Inspect `baseline.sensitivity.regular` and `baseline.sensitivity.extreme` for `worst_pct`, `worst_run`, `parent_id`, `variant`, `zero_runs` and `points`. Look up each pair in `resilience.challenges`. A run that forces zero may differ from the largest measurable deviation.

### G1. Planned risk and realized losses

In v4.0.0, the planned risk checks in step 1 determined all 40 points. A stop that fits the budget at entry may fill at a worse price. Step 2 now checks how often losses exceeded the plan and the size of the largest loss relative to the budget.

**Step 1. Calculate planned points S.** Express risk as a percentage of opening capital. Under `risk_control`, set `budget_status` to `declared` and specify `budget_pct` in percentage points. A budget of 2 on 12,000 permits 240 per trade.

| Evidence | Points |
| --- | ---: |
| Verified enforcement, with `limit_verified = true` and a `limit_source` identifying the rule and boundary test | 15 |
| 95th percentile of initial risk on the original account ≤ 2% | 10 |
| Largest initial risk across all unchanged accounts ≤ 3% | 10 |
| Declared budget ≤ 3% | 5 |

An initial risk **above the declared budget** zeros all of G1, even on a profitable trade. With confirmed `budget_status = none`, G1 is zero and G2 uses 3%. An unknown budget blocks the total. An unverified limit alone loses the 15 enforcement points and caps the grade at B+.

**Step 2. Measure the losses.** Use the baseline, all primary runs and both kinds of compound run, including accounts with few trades. Parameter variants are evaluated separately under E3. Calculate the following for each traded account, then take the **maximum of each measure separately**. Different runs can supply the three maxima.

| Measure | Calculation within one account |
| --- | --- |
| P | Trades whose net loss exceeded their own initial `risk`, divided by all closed trades |
| B | Trades whose net loss exceeded the monetary budget, divided by all closed trades |
| M | Largest net loss divided by the monetary budget |

Equality is within the limit. Winning trades stay in the denominators. Empty accounts supply no rate. Use fractions for P and B. The severity term receives full credit through one budget and zero from two budgets onward.

`G1 = S × [0.5 + 0.125 × (1 − P) + 0.125 × (1 − B) + 0.25 × clip(2 − M)]`

**Worked example.** With S = 40, P = 20%, B = 10% and M = 2.4, G1 earns **28.5/40**. In the packaged example, the worst P is 7/26, B is zero and M is below 1. That yields `40 × (1 − 0.125 × 7/26) = 38.653846`. The thin run still matters for loss measurement.

Read `planned_points`, `factor` and `worst` in `resilience.actual_risk`. The keys `plan_rate`, `budget_rate` and `budget_multiple` identify the responsible run and value. Inspect `realized.worst_fill` in the corresponding replay for the trade ID, exit time, loss and original risk.

### G4. Execution under extreme volatility

In v4.0.0, gap and execution shocks were worth 15 points each. High volatility can coincide with slippage and slower fills. G4 now divides **30 points into four groups of 7.5**. Score every run, keep the **lowest score in each group**, then add the four minima.

| Group | Replays | Drawdown used for this item |
| --- | --- | --- |
| `gap` | 2× gap shock and registered gap extras | Peak-based |
| `execution` | 2× execution shock and registered execution extras | Peak-based |
| `compound_adaptive` | Highest adaptive market with both cost and delay shocks | Larger of peak and opening-capital drawdown |
| `compound_target` | Every top target market with both cost and delay shocks | Larger of peak and opening-capital drawdown |

For each extreme market, keep the frozen strategy and **double the total round-trip cost**, including slippage, fees and taxes. First delay entry and exit by one additional bar each. Repeat from the same market with two additional bars on each leg. Measure each delay from that leg's normally eligible fill. Recompute stops, positions, later orders, fees and marked equity in the source engine. Shifting completed trades in time cannot reproduce the changed account.

Return one `frictions` row per closed trade in [challenges](skill/templates/challenges-template.csv). For example, `["T7", 8, 16, 2, 2]` means trade T7 normally costs 8, now costs 16 and fills two bars later on each leg. Match `fills` IDs once each. Original cost must be positive, the doubled total must cover reported fees, and both delays must match the plan. Net P&L includes these costs. Deduct them only once. With no trades, return empty `fills` and `frictions` arrays. Keep the original timestamped order logs for verification.

Each run uses the **original unstressed baseline net** as the denominator. Enter drawdown in percentage points, so 10% is 10.

`7.5 × clip(run_net / baseline_net) × clip(1 − DD_pct / 25)`

**Worked example.** Retaining 80% of net with 10% drawdown earns `7.5 × 0.8 × 0.6 = 3.60`. At 25% drawdown the run earns zero. In the packaged example, both two-bar runs close only 26 trades against a minimum of 30. With full evidence they count as completed and score zero in their groups. G4 earns **7.033553245 + 6.599713416 + 0 + 0 ≈ 13.633267/30** using unrounded inputs.

Read `resilience.worst_g4` for the selected run IDs, `resilience.g4_points` for each minimum and `friction_summary` in `resilience.challenges` for checked counts, costs and lags. See [the four checks](skill/scripts/challenges.py) and [the scoring policy](skill/scripts/model.py) for the implementation.

## 3. Build an evidence bundle

Use `version = "4.1.0"`, `schema_version = 4` and `max_score = 1000`. The [field contract](skill/references/scorecard.md) lists the full input schema. The [English replay guide](skill/references/resilience.en.md) and [繁體中文重播手冊](skill/references/resilience.md) specify the run records.

| Evidence | What to supply |
| --- | --- |
| Study and audit | Freeze the strategy and parameter IDs, search scope, account, inclusive UTC dates, source time zone, capital, currency, smallest accounting unit, benchmark in annual percentage points, position sizing, costs, fill rules and exceptions. Confirm audit claims with the owner. Leave unknowns unset or null. |
| `assets` and `bars` | Supply market, tick size, point value, profile, trading traits, targets and original OHLC bars. Use ISO 8601 timestamps with offsets. Preserve the same session start across midnight. Include warmup history for every clock group. |
| `equity`, `trades` and optional `intraday` | Use daily equity starting one day before the study, net flows and open P&L. Give every closed trade a unique ID, signal, order, entry and exit times, net P&L, fees already paid, positive initial risk in money and a regime known at signal time. Intraday marks update drawdown, time underwater, Calmar and both drawdown denominators together. Keep the daily comparison. |
| `candidates`, `walk` and `stages` | Align decimal daily returns, including the assessed strategy. Keep training before each nonoverlapping test window and supply decimal CAGRs. Record the first use, freeze time and independence of each validation stage. |
| `stress`, `simulation` and `execution` | Rerun 1.5× and 2× costs and report the ordinary parameter results. Supply simulation count, seed and maintenance amount. Identify the source of every execution check, for each symbol and the shared account where applicable. |
| [Primary runs](skill/templates/scenarios-template.csv), [registered changes](skill/templates/perturbations-template.csv) and [additional runs](skill/templates/challenges-template.csv) | Preserve the original engine logs, the plan, market and run IDs, fills, marked equity path, change in open P&L, exposure and funding events. Each additional run references a `parent_id`. |

**Reconcile each account.** Closing equity minus opening equity minus net deposits must equal closed net profit plus the change in open P&L, within `unit`. Check the full period and validation windows separately. Replay paths exclude external flows. Keep both endpoint dates and every relevant equity extreme. Never infer a successful run from an identifier alone.

If you generated `sample` in section 1, this PowerShell command scores the same bundle from separate files. The backtick at the end of each continued line must be its last character.

```powershell
python -B -X utf8 skill/scripts/scorecard.py sample/settings.json `
  --assets sample/assets.csv --bars sample/bars.csv `
  --equity sample/equity.csv --trades sample/trades.csv `
  --execution sample/execution.csv --walk sample/walk.csv `
  --stress sample/stress.csv --candidates sample/candidates.csv `
  --stages sample/stages.csv --scenarios sample/scenarios.csv `
  --perturbations sample/perturbations.csv --challenges sample/challenges.csv --json
```

The CLI combines inline rows with repeatable CSV inputs. Use JSON literals inside CSV for arrays, objects, booleans and numbers. Leave unknown cells empty. Identical rows with the same key count once. Conflicting values, duplicate headers, nonfinite numbers and mismatched run identifiers are input errors.

## 4. Build and check the stress paths

Run `--plan` after registering the settings, original prices and parameter changes. Resolve any entries in `missing`. Use `tasks` for the primary prices and `challenges` for additional runs on those same prices. The scorer rebuilds the plan from the original data when checking `plan_id` and `market_id`. Recompute decisions, fills, exposure, costs and funding in the source engine for each run. Scaling a historical P&L series cannot reproduce this process.

### Adaptive volatility

For each symbol and session group, let `a` be the median high–low range of the last five **completed** sessions and `b` that of the preceding 60. For each level `k` in 1.5, 2, 3, 5 and 10, compute the multiplier before the next session.

`m = 1 + (k − 1) × min(2, max(0.25, b / a))`

At `a = 200`, `b = 100` and `k = 5`, the multiplier is 3. Warmup and zero-range windows use `k` and are flagged. Each group needs usable adaptive history. Today's range can only affect later sessions. Check the actual factors in `resilience.coverage`. A nominal level does not establish the tested range.

### Target moves in both directions

Set five positive, increasing targets per asset. Use fixed `points` or `percent` of `reference_price` known by `frozen_at`. Round to ticks, half up, and verify that the five values remain distinct and increasing. For example, 10% of 200,000 is 20,000 points.

1. Across clock groups, take the highest high minus the lowest low over the previous five completed sessions as `W`. Apply `max(1, target / W)` to price changes. An unavailable or flat window uses 1 and clears the move origin.
2. Both volatility methods chain each new OHLC price from the previous synthetic close using the scaled difference from the previous original close. Preserve gaps and align to the tick. The target path starts at the declared `anchor`, which affects notional exposure and margin.
3. Start measuring at the first valid synthetic open. Compare each **close** with that origin across sessions. Once a target is reached, reset the origin to that close. A move from 200,000 to 220,000 and back to 200,000 can establish both 20,000-point directions over several sessions. A high or low alone is insufficient.

Every stressed symbol must hit both directions. An unobserved direction leaves evidence incomplete. These paths describe a conditional stress test and give no forecast of timing or likelihood.

### How many runs are required?

The standard plan includes five adaptive levels, five target levels, one 2× gap shock and one 2× execution shock. Gap and execution use original prices, with the shock applied by the engine. Register extras in advance. With `M ≥ 2` assets, each target level needs one joint and M individual runs. Replay the whole shared account with all other prices unchanged in each individual run.

Let `P` count registered parameter changes and `H` count extreme parent markets. Additional runs total `P × (1 + H) + 2 × H`. These counts exclude the original account and separate E4 cost summaries.

| Example without extras | Primary | Extreme parents H | Parameter runs | Compound runs | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 asset, 1 change | 12 | 2 | 3 | 4 | **19** |
| 2 assets, 1 change | 22 | 4 | 5 | 8 | **35** |

Use `resilience.complete` and `required` for primary runs. Use **`total_complete / total_required`** for the full set. Pay attention to the difference between three outcomes.

| Observation | Consequence |
| --- | --- |
| Market coverage verified, complete account, too few trades or none | Count the replay as complete. Award zero to its affected component and retain observed losses and drawdowns. |
| Missing required evidence, market direction or account reconciliation | Report `incomplete` and name the missing evidence. |
| Actual funding failure on any required account, including a variant or unselected run | Report `veto` even if other evidence is missing. Keep the first event, equity, funding line and deficit when available. |

## 5. How the 1,000 points add up

| Layer | Maximum | Items and weights |
| --- | ---: | --- |
| A · Profitability | 120 | A1 annual excess return 50 · A2 net expectancy in risk units 40 · A3 profit factor 30 |
| B · Losses | 180 | B1 maximum drawdown 70 · B2 time underwater 40 · B3 worst month 35 · B4 losing streak 35 |
| C · Risk-adjusted return | 100 | C1 Sharpe 40 · C2 Sortino 30 · C3 Calmar 30 |
| D · Statistical evidence | 120 | D1 closed trades 15 · D2 DSR 30 · D3 system quality number 15 · D4 removing the three largest winners 30 · D5 PBO 30 |
| E · Robustness | 180 | E1 profitable walk-forward windows 40 · E2 walk-forward efficiency 25 · E3 sensitivity 35 · E4 costs 30 · E5 market regimes 25 · E6 Monte Carlo 25 |
| F · Execution | 100 | F1 capital 20 · F2 market risk 20 · F3 delays 20 · F4 exposure 10 · F5 data and outages 10 · F6 native platform 10 · F7 paper trading 10 |
| G · Risk control | 200 | G1 planned and realized risk 40 · G2 profit retention under volatility 50 · G3 drawdown tolerance 60 · G4 gap and execution stresses 30 · G5 risk drift 20 |

The [17 scoring curves](skill/scripts/anchors.py) contain 95 anchors. Interpolate between anchors and use the endpoints beyond them. Sum full-precision item scores, then divide by 10 for the percentage scale. Several items use direct calculations.

- **D4** awards `30 × clip(remaining_net / baseline_net / 0.8)` after removing up to three positive winners from the ledger.
- **E4** awards up to 10 for 1.5× costs and 20 for 2× costs. Each run needs PF ≥ 1.10 and earns its weight times clipped net retention. **E5** awards 25 times the fraction of declared regimes with at least 30 closes and positive net. Declare at least three regimes and keep empty ones in the denominator. **E6** scores the single-trade resampling and reports the 5- and 10-trade block checks alongside it.
- **F1–F7** award an item's full weight only when every applicable check passes. Combine [asset profiles and traits](skill/scripts/margin.py) such as `stocks` with `intraday`. Portfolios add `@account` checks. Supply opening and maintenance rates and leverage for margined instruments. Test pre-order and marked holding equity separately. Projected usage above 100% fails F1 and caps the grade at C. An actual shortfall vetoes the total.
- **G2 and G3** share two groups worth 55 each. Each level can earn `5 × clip(run_net / baseline_net)` for G2. Initial risk above the smaller of the budget and 3% zeros G2 for that level. For G3, use `D` as the larger of the two drawdown maxima and `H` as the worst drawdown from baseline through that level on the same path, including intermediate tests. For limits `L` of 10%, 15%, 20%, 25% and 30%, award `4 × clip(1 − D/L) + 2 × clip(1 − H/L)`. A run below the trade minimum earns zero for both local scores. Keep observed drawdown in H. For each target level take the lowest G2 + G3 **from the same run**, including joint and single-asset scopes.
- **G5** orders entries by time. Divide median initial risk in the last third by that in the first third, using `floor(N/3)` trades at each end. Award 20 through 1.5×, decline linearly to zero at 2× and retain zero thereafter.

**Two drawdown denominators.** For each mark, divide the fall from the running peak by that peak and separately by opening capital. Maximize each series independently. With equity `100 → 80 → 200 → 170`, peak-based drawdown reaches 20% at 80 and capital-based drawdown reaches 30% at 170. Keep the first threshold crossings as well as the maxima.

**Evidence confidence** has its own 100-point scale. Statistics contribute 30, replay coverage 10, execution evidence 20, frozen parameters 10, trade count 10 and validation stage 20. A documented failure is still evidence. Full coverage can coexist with a failed review.

## 6. Read the decision

Begin with one [summary row](skill/references/scorecard.md#評分總結) per strategy and period. Give the decisive reason, validation stage and confidence before reporting A–G and the individual deductions. Use the reconciled `summary` values for `overall_score`, `max_score`, `score_percent`, `raw_grade` and `quality_grade`.

| `status` | `summary.live_decision` | What to report | Scoring exit code |
| --- | --- | --- | ---: |
| `scored` | `manual_review` | Passed for human review. Show both scores and final grade. | 0 |
| `scored` | `not_ready` | Failed review. Keep both scores and grade and give the blocking check. | 0 |
| `scored` | `insufficient_evidence` | Failed review. Keep both scores and grade and explain the outstanding requirements. | 0 |
| `veto` | `not_ready` | Failed, score withheld. Give the veto and verified details. No grade. | 1 |
| `incomplete` | See `summary.review_reasons` | Pending evidence. List missing items. No total or grade. | 1 |
| `invalid` | No decision | Read stderr for input errors. `--json` requests a JSON error. | 2 |

A failed core audit, known bias, same-close fill, no validation, a history under one year (365.25 days), fewer than 30 closes, verified nonpositive baseline net, PF below 1.10, nonpositive expectancy, baseline peak drawdown above 50% or actual funding failure can veto the score. Never replace a withheld total with a subtotal, confidence or zero.

### Grade ceilings and the review gate

| A+ | A | A− | B+ | B | B− | C+ | C | D |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ≥950 | ≥900 | ≥850 | ≥800 | ≥750 | ≥700 | ≥650 | ≥600 | <600 |

First assign the raw grade from the unrounded total, then apply the most restrictive ceiling. The points stay unchanged. A historical result of 910 points has a raw A and a final grade no higher than B.

| Validation stage | Minimum evidence for this stage | Highest grade |
| --- | --- | --- |
| Historical | Includes inspected walk-forward windows | B |
| Untouched | Independent interval with 90 calendar days and 30 complete trades | A− |
| Forward | New post-freeze interval with 180 calendar days and 50 complete trades | A+ |

Independent intervals must match the frozen strategy and parameters, reconcile, be first inspected after freezing and remain unused for selection. Exclude trades that cross the boundary from the complete count and retain their marked P&L. A qualifying validation period with nonpositive net caps the grade at B. Positive net with PF below 1.10 caps it at B+.

| Other ceiling | Any of these conditions |
| --- | --- |
| A− | 30–99 closes or unverified F6 or F7 |
| B+ | G below 150, unavailable DSR or PBO, no risk budget, unverified or failed limit enforcement, or maximum initial risk above 3% |
| B | Unfrozen parameters, PBO ≥ 50%, initial risk above budget or 5%, stress drawdown above 25%, current volatility outside tested coverage, or a failed F2–F7 check |
| C | Maximum initial risk above 10%, stress drawdown above 40%, simulated ruin probability ≥ 5%, projected margin above equity, or F1 failure |
| D | Maximum initial risk above 20% or stress drawdown above 60% |

Missing F1–F5 evidence blocks a score. Unverified F6 or F7 alone earns zero for that item and leaves a score available. Inspect `summary.caps` and `summary.review_reasons`. **Human review requires at least 850 unrounded points, final A− or higher, qualifying forward validation, all applicable checks passed and no remaining caps or unresolved warnings.**

## 7. Verify and migrate

Run both suites from the repository root. They cover the CLI, package, replay checks and synthetic fixtures. See the [v4.1.0 acceptance record](docs/acceptance-v4.1.md) for expected scores, negative cases and evidence fingerprints.

```powershell
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

- Reproduce prior assessments with their original code. Use [v4.0.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.0.0) with its [acceptance record](docs/acceptance-v4.md) and [v3.4.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v3.4.0) for the [historical examples](examples/README.md).
- To migrate, preserve the old report, recover the original search log and prices, declare `fitted`, register the parameter changes and rebuild the manifest. Rerun all required accounts, including the compound cases. Merely changing a version string leaves the new evidence missing.
- To compare strategies, provide multiple self-contained JSON files in one scoring call. The CLI compares each with the first only when both are scored and their version, denominator and `comparison_key` match. The key covers account, period, prices, costs, rules, parameters under test and selection scope. A scoring policy change alone can change the score of an unchanged strategy.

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
