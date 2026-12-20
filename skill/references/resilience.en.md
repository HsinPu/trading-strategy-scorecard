# Layer G · Risk limits and reverse stress testing · v3.4.0

[繁體中文](resilience.md) · [Scoring contract](scorecard.md) · [Policy](../scripts/resilience.py) · [Blank settings](../templates/metrics-template.json) · [Blank scenario CSV](../templates/scenarios-template.csv)

## Purpose

A small historical loss can coexist with an unbounded initial risk rule. Review three pieces of evidence separately. Check the declared limit against the strategy logic, measure risk in the original ledger and run the frozen strategy on stressed inputs. A run with zero trades gives no evidence of resilience while exposed.

G contributes up to 15 of 100 points. Its weights, thresholds and caps are research defaults without external calibration across markets. The tool reads evidence locally. It cannot verify a declaration, monitor a live market or run an unknown trading engine.

## Reproducible workflow

Run these commands from `skill/`. The demo JSON embeds the same seven synthetic scenarios as the example CSV. Never reuse demo values for a real review.

```sh
python -B -X utf8 scripts/scorecard.py templates/metrics-example.json
python -B -X utf8 scripts/scorecard.py templates/metrics-example.json --scenarios templates/scenarios-example.csv --json
```

1. Copy the blank metrics template outside the skill. Confirm the audit, fills, fees and validation window. Freeze the strategy, capital, risk budget, definition of insolvency, volatility measure, reference window and scenario grid before reviewing results. Record the engine version, input hashes and rerun assumptions.
2. Export daily equity and trades ordered by exit time. Generate the adaptive schedule below. Use the original engine to recompute signals, orders, stops, fees, exposure, maintenance and equity under each stress. Keep the horizon and reporting currency fixed. Multiplying historical P&L cannot reproduce a different order path.
3. Supply all available CSVs in one CLI call. The zero benchmark below is illustrative. With a complete metrics file, scenarios can also be supplied independently. Leave unknowns null and omit untested runs. CSV scenarios replace the entire embedded list.

```sh
python -B -X utf8 scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --scenarios scenarios.csv --volatility-plan plan.json --json
python -B -X utf8 scripts/scorecard.py settings.json --scenarios scenarios.csv --volatility-plan plan.json
```

4. Review `diagnostics.unreconciled_pnl`, `diagnostics.risk_sources`, `metrics.risk_control`, the source ledger and the drawdown sampling convention. Use the same marking frequency for baseline and stress. Daily equity misses intraday excursions. Keep the full reconciled report because metrics alone omit reconciliation evidence.
5. Read `scores.G1` through `G5`, `caps`, `notes`, `summary.resilience` and `summary.live_decision`. The CLI never approves trading.

## Point targets in v3.4.0

Test whether the frozen strategy survives an upward or downward move of T points across any number of sessions. This is a conditional stress test. It supplies no probability or forecast date. Choose five increasing positive targets in the instrument's price units and an opening price before inspecting results. The numbers below illustrate a high index level. There is no universal ceiling on the target or the multiplier.

### Build the schedule and replay it

1. Export [completed session highs and lows](../templates/target-sessions.csv) from the original market. Use the same clock, sessions and missing-bar policy as the adaptive batch. When both plans are present the scorer compares timestamps, group names and ranges row by row.
2. Run the first command from the skill directory. Use the plan in the source engine. Run the second command after exporting the [target results](../templates/target-runs.csv). Add raw equity, trades, trials, walk-forward folds and parameter tests when available.

```sh
python -B -X utf8 scripts/target.py sessions.csv targets.json --anchor 500000 --targets 1000 2000 5000 10000 20000
python -B -X utf8 scripts/scorecard.py settings.json --scenarios scenarios.csv --volatility-plan plan.json --target-plan targets.json --target-runs target-runs.csv --json
```

3. Before each session, W is the highest high minus the lowest low over the previous five completed sessions in chronological order, including day, night and intervening gaps. This window differs from the separate 5/60 adaptive histories. Set `m = max(1, T / W)`. A 100-point range and a 20,000-point target give 200×. Preserve the original move if W exceeds T. Use 1× for the first five sessions and zero-range windows, flagged as `warmup` or `flat`. Exclude these from hit counts. Reject a history without a usable window.
4. Pair `targets[j]` and `sessions[i].factors[j]`. Set the first synthetic open to `anchor`. Add the scaled difference between each original OHLC price and the previous original close to the unrounded previous synthetic close, including opening gaps. Round to tick only for emitted prices. Stop on nonpositive prices or overflow. Report alternative anchors separately with their effect on notional exposure and trades.
5. Replay the entire strategy for each target. Start at the first eligible open. Compare each successive close with this pivot. At a displacement of at least T in either direction, increment `up_moves` or `down_moves` and reset the pivot to that close. Carry across session boundaries. Count a single gap once, regardless of overshoot. Reset after unusable ranges. Report maximum positive and negative displacement magnitudes as `max_up_points` and `max_down_points`. A high-low range alone cannot prove both directions.
6. Return one row per `target_points` with the target `plan_id`. Supply net profit, initial risk, both drawdowns, shortfall and both leverage fields under the usual scenario conventions. Zero-trade paths still report market moves. Omit untested rows. Alternatively embed `target_plan` and `target_runs` in `risk_control`. The scorer checks schedules and identifiers. Verify fills, equity and actual hit times in engine records.

### Scoring point targets

G2 and G3 each allocate 1.5 points to the original grid and 1.5 to the target grid. Five checkpoints per grid earn 0.3 each. For G2 require both directions, positive net, at least 20% of baseline trades and peak initial risk within 3% and any lower budget. G3 checks the two grids separately against strict limits of 10%, 20%, 30%, 30%, 30% for both drawdown series, starting at baseline. A missing earlier target, inadequate trade count or a missing direction blocks subsequent target G3 credit. G3 does not require positive profit or G2 credit.

Include target evidence in G1, grade limits, F1 and funding vetoes. An observed funding failure or peak drawdown reaching 100% vetoes scoring. Projected margin above equity fails F1 separately. Without either target input, legacy weights apply for historical comparisons. Coverage in G increases from 19 to 24 items when targets are enabled. Observed failures count as evidence.

Inspect `summary.resilience.target_stress` for factors, hit counts, issues and credit. In `first_hit_points` and `first_capital_hit_points`, zero means a baseline crossing and `null` means none observed. Target points cannot extend `volatility_schedule.range_limit`. For vetoes inspect `veto` and the original funding event, fills and marked equity.

## Adaptive volatility

Use unmodified market data for new studies. Freeze session groups, the clock, missing-data treatment and the data split before running the study. Keep day and night histories separate. One overnight session counts once. The range is the session high minus its low in points. Keep the original observations. Exclude strategy results and full-period statistics from the multiplier calculation.

1. Write a UTF-8 `ranges.csv` with header `start,session,range_points`. An example record is `2019-05-20T08:46,day,80`. Use strictly increasing local ISO timestamps without an offset, stable group names and nonnegative ranges. The source engine checks session completeness.
2. Run `python -B -X utf8 scripts/adaptive.py ranges.csv plan.json` from the skill folder. Add `--extra 4 8` for intermediate levels. Within each group, R is the median of the last five completed ranges and B is the median of the 60 immediately preceding those five. Set `s = min(2, max(0.25, B/R))`. Level k applies `1 + (k−1) × s`. Fewer than 65 observations or a zero median gives `s = 1` with status `warmup` or `zero_range`. Each observed range enters history only after its own factors are frozen. Windows and clamps are research defaults.
3. At level 3, a recent range twice the reference gives 2x. Half the reference gives 5x. This increases the additional shock in quiet periods and reduces it in elevated volatility. A sudden spike may still face a large multiplier. These factors do not forecast volatility.
4. Pair `levels` with `sessions[].factors` by index. Match time, group and original range to the engine. Restart from the original data at each level. Document the starting synthetic price. Add each original price change from the previous original session close, multiplied by the current factor, to the previous unrounded synthetic close. Include the opening gap. Round emitted OHLC to tick size. Multiplying absolute prices by a changing factor creates artificial gaps. Rerun frozen signals, fills, risk and equity. Run gap and execution tests separately.
5. Export the [adaptive CSV](../templates/scenarios-adaptive.csv). Set `multiple` to the level on volatility rows and copy the same `plan_id` to every row including gap and execution. Run `python -B -X utf8 scripts/scorecard.py settings.json --scenarios scenarios.csv --volatility-plan plan.json --json`. The CLI recomputes the schedule from supplied ranges and checks the identifiers. Verify actual execution separately against engine logs and market data.
6. Inspect `summary.resilience.volatility_schedule` for group counts and actual minima, medians and maxima. Drawdown crossings use level labels. The conservative `range_limit` is the minimum factor across sessions at the highest traded level, or 1 without trades. Provide `current_multiple` separately on a comparable basis. Extend the grid when above the bound. A missing ratio stays unknown. Historical batches do not monitor live markets.

In adaptive mode, all volatility multiples and x labels below denote levels. Untagged historical reruns use `mode=fixed`. Flag missing adaptive evidence when market data is unavailable. Never relabel fixed outcomes as adaptive. Keep a separate fixed control to measure persistent amplification during elevated volatility.

## Inputs

The optional `risk_control` object uses percentage points of **opening capital**. Enter 2 for 2%. Include estimated round-trip costs in initial cash risk. For shared accounts also check simultaneous exposures and portfolio drawdown in F.

| Key | Contract |
| --- | --- |
| budget_pct | Positive predeclared per-trade risk budget. Do not infer it from historical maxima. |
| limit_verified | True only after checking the rule and boundary reruns. False for a known absent or ineffective limit. Null if unknown. |
| p95_pct, max_pct | Sort the N initial risks, take rank ceil(0.95N) and the maximum, then divide each by opening capital and multiply by 100. |
| early_median_pct, recent_median_pct | Median risk percentages in the first and last floor(N/3) trades respectively. Require at least ten trades per window. |
| current_multiple | Optional positive ratio of current volatility to the predeclared baseline using the same measure and session. Only the upper edge is checked. |
| drawdown_capital_pct | Maximum cash drawdown as a percentage of opening capital. Equity CSV replaces this with the daily value. |
| volatility_plan | Full schedule for tagged reruns, also accepted via --volatility-plan. |
| scenarios | Array of engine observations using the fields below. Each (kind, multiple) pair must be unique. |

With trades and equity, the CLI replaces all four distribution fields. It keeps the declared budget, verification, current ratio and any scenario data. See `diagnostics.trades.risk_control` for actual losses above initial risk, worst realized loss as a percentage of capital and annual distributions. Annual results use the exit year, may be partial and show net after dropping the best one and three trades. The latter is null for fewer than four trades. This fixed-ledger diagnostic does not resimulate replacement fills or add points.

## Reruns and CSV

- **volatility** — scale price changes around a specified reference. Reconstruct coherent open, high, low and close prices with tick rounding. Preserve the defined gap convention and aggregate linked timeframes from the same data. Run 1.5x, 2x, 3x, 5x and 10x. Extend or refine the grid with any distinct finite multiplier above 1.
- **gap** — scale a documented opening or session discontinuity, preserve direction and rebuild subsequent prices, stops and executable fills. Include at least one run at 2x or above.
- **execution** — amplify a documented nonzero delay, slippage or liquidity shock on both sides. Keep unrelated fees unchanged. Include at least one run at 2x or above. If a baseline is zero, define a meaningful nonzero reference first.

Use one consistent definition per kind. Keep separate grids and reports for other paths. [Example CSV](../templates/scenarios-example.csv) uses UTF-8 with a unique header.

| Column | Definition |
| --- | --- |
| plan_id | Required on every adaptive batch row. Omit this column for fixed controls. |
| kind | volatility, gap or execution |
| multiple | Finite number above 1. Baseline drawdown comes from max_drawdown_pct at 1x. |
| drawdown_pct | Largest percentage decline from an equity peak to a later trough, nonnegative |
| drawdown_capital_pct | Scenario maximum cash drawdown as a percentage of opening capital. Legacy seven-column CSVs parse but lack G3 evidence. |
| net | Net cash P&L after costs |
| trades | Nonnegative integer count of completed trades |
| max_risk_pct | Maximum initial risk as a percentage of opening capital, positive when active |
| entry_leverage, holding_leverage | Paired ratios. Positive when active and both zero without trades. |
| capital_shortfall | Observed funding shortfall, lowercase true or false in CSV and a boolean in JSON. Omit the run if unknown. |

With zero trades, net, drawdown and maximum risk must be zero. Report a confirmed shortfall even if it prevented opening the position. A loss with zero drawdown is invalid.

## Stress levels and margin

Rerun the frozen strategy at 1.5x, 2x, 3x, 5x and 10x. Seven- and eight-column files still load. Missing required evidence blocks the affected credit. Compare `required_multiples`, `g2_pass` and `g3_pass`. Keep distinct paths in separate reports. A parallel price shift preserves point differences but changes exposure. Multiplying all prices preserves percentage changes before rounding and scales point differences. Verify positive prices, valid OHLC and consistent marking.

The F1 margin screen applies to `txf`, `intraday` and `crypto_perp`. For other profiles it activates when `risk_control.margin_stress` contains a non-null value. Example under `risk_control` with synthetic rates only:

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

- Document sources or assumptions. Rates in percentage points must satisfy 0 < maintenance ≤ initial ≤ 100. For baseline and each scenario, compute maximum gross entry notional divided by contemporaneous pre-entry equity, and maximum gross marked exposure divided by simultaneous marked equity. Take maxima after division. Aggregate concurrent positions.
- Multiply each peak ratio by its matching rate. Above 100% on either measure in the baseline or any volatility run fails the capital check, zeros F1, caps the grade at C and marks the run not ready. Equality passes this boundary. See `summary.resilience.margin_stress`. Missing required observations withhold F1. Observed failures take priority. The screen cannot supply missing execution evidence.
- This is a funding sensitivity check on simulated fills. Use the engine to model refused orders, margin calls, liquidation and subsequent trades. Report actual shortfalls with `capital_shortfall=true`. Those still veto scoring.

## Volatility tests in v3.4.0

G2 applies the existing 3% research ceiling to each core scenario independently. Use the lower declared budget if supplied. Equality passes. No budget still means missing evidence. Extra multiples generate warnings for breaches and appear in `volatility_over_limit`.

For G3, include opening capital C in the running equity high H. At each marked equity E, compute both (H−E)/H and (H−E)/C. Take their maxima independently and multiply by 100. They can peak on different dates. The second cannot be smaller. Recompute both when moving from daily to intraday marking. The CLI retains `first_hit_multiple` and adds `first_capital_hit_multiple`.

A threshold hit in either series or missing capital drawdown on an active observation through the checkpoint prevents that G3 point. Both series apply to the 25%, 40% and 60% volatility caps and the 30% warning. A decline equal to opening capital can occur while equity remains positive. The veto still requires an actual shortfall or a drawdown of at least 100% relative to the running high.

## How points are awarded

| Item | Points | Rule |
| --- | ---: | --- |
| G1 | 4 | Requires budget, baseline P95 and maximum, and no breach across baseline and scenarios. One each for a verified limit, P95 ≤2%, overall peak risk ≤3% and budget ≤3%. |
| G2 | 3 | 0.6 per core volatility run (0.3 with a target grid) (1.5x, 2x, 3x, 5x, 10x) with positive net, at least 20% of baseline trades and peak initial risk within the lower of 3% and any declared budget. |
| G3 | 3 | 0.6 each (0.3 with a target grid) for both drawdown measures strictly below 10% through 1.5x, 20% through 2x and 30% through each of 3x, 5x and 10x. Include baseline and all earlier active observations. All core runs through that point must exist and retain at least 20% of baseline trades. |
| G4 | 3 | 1.5 each for gap and execution. Each kind needs a run ≥2x and every run of that kind must have positive net, at least 20% of baseline trades and drawdown ≤25%. |
| G5 | 2 | Recent divided by early median risk. Award 2 at ≤1.5, 1 above 1.5 through 2 and 0 above 2 or if missing. |

Extra observations can expose earlier breaches. Without point targets, the six risk fields, five core multiples, gap and execution at ≥2x and six capital drawdowns including baseline give 19 coverage checks worth ten points. Completed failures count. Margin evidence belongs to F1.

## Limits and interpretation

| Outcome | Any trigger |
| --- | --- |
| B+ cap | Missing G or required margin evidence, unverified limit, peak risk >3% or G below 12 |
| B cap | Peak risk >5% or over budget, either drawdown >25% at any volatility run, or current volatility above `range_limit` (floor 1x) |
| C cap | Peak risk >10%, either volatility drawdown >40% or projected margin above equity |
| D cap | Peak risk >20% or either volatility drawdown >60% |
| Veto | Any confirmed capital shortfall or high-water drawdown ≥100%. No score. Takes precedence over missing required data. |

Apply the strictest cap across all layers. Zero trades, fewer than 20% of baseline trades, nonpositive active net, volatility drawdown >30%, gap or execution drawdown >25% and drift >2 trigger warnings. G warnings, missing items or caps require revalidation. With no current reading, outside_range is null.

Without point targets and with baseline drawdown 7%, consider 8%, 15%, 25%, 31%, 27%, 28% at 1.5x, 2x, 3x, 4x, 5x and 10x for both series. The 4x crossing blocks the last two G3 credits despite the recovery. With sufficient trading G3 earns 1.8/3.

`first_hit_multiple` uses observed points only. A 1 means the baseline already breached. A null means no crossing was seen among active observations. Check `active_multiples`, `inactive`, `low_participation` and `missing`. If the current multiple rises to 6x while `range_limit` is 5x, extend the grid with frozen rules. No interpolation or extrapolation establishes a safe range.

The shipped synthetic example has baseline drawdown of 22%, so 10% and 20% are reached at 1x. No active test reaches 30%. G scores 4 + 3 + 1.8 + 3 + 2 = 13.8. Keep old reports with their original version and rerun comparisons under one policy. v2 totals and confidence weights differ from v3.
