# Layer G · Risk limits and reverse stress testing

[繁體中文](resilience.md) · [Scoring contract](scorecard.md) · [Policy](../scripts/resilience.py) · [Blank settings](../templates/metrics-template.json) · [Blank scenario CSV](../templates/scenarios-template.csv)

## Purpose

A small historical loss can coexist with an unbounded initial risk rule. Review three pieces of evidence separately. Check the declared limit against the strategy logic, measure risk in the original ledger and run the frozen strategy on stressed inputs. A run with zero trades gives no evidence of resilience while exposed.

G contributes up to 15 of 100 points. Its weights, thresholds and caps are research defaults without external calibration across markets. The tool reads evidence locally. It cannot verify a declaration, monitor a live market or run an unknown trading engine.

## Reproducible workflow

Run these commands from `skill/`. The demo JSON embeds the same five synthetic scenarios as the example CSV. Never reuse demo values for a real review.

```sh
python -B -X utf8 scripts/scorecard.py templates/metrics-example.json
python -B -X utf8 scripts/scorecard.py templates/metrics-example.json --scenarios templates/scenarios-example.csv --json
```

1. Copy the blank metrics template outside the skill. Confirm the audit, fills, fees and validation window. Freeze the strategy, capital, risk budget, definition of insolvency, volatility measure, reference window and scenario grid before reviewing results. Record the engine version, input hashes and rerun assumptions.
2. Export daily equity and trades ordered by exit time. Use the original engine to recompute signals, orders, stops, fees, exposure, maintenance and equity under each stress. Keep the horizon and reporting currency fixed. Multiplying historical P&L cannot reproduce a different order path.
3. Supply all available CSVs in one CLI call. The zero benchmark below is illustrative. With a complete metrics file, scenarios can also be supplied independently. Leave unknowns null and omit untested runs. CSV scenarios replace the entire embedded list.

```sh
python -B -X utf8 scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --scenarios scenarios.csv --json
python -B -X utf8 scripts/scorecard.py settings.json --scenarios scenarios.csv
```

4. Review `diagnostics.unreconciled_pnl`, `diagnostics.risk_sources`, `metrics.risk_control`, the source ledger and the drawdown sampling convention. Use the same marking frequency for baseline and stress. Daily equity misses intraday excursions. Keep the full reconciled report because metrics alone omit reconciliation evidence.
5. Read `scores.G1` through `G5`, `caps`, `notes`, `summary.resilience` and `summary.live_decision`. The CLI never approves trading.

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
| scenarios | Array of engine observations with the eight fields below. Each (kind, multiple) pair must be unique. |

With trades and equity, the CLI replaces all four distribution fields. It keeps the declared budget, verification, current ratio and any scenario data. See `diagnostics.trades.risk_control` for actual losses above initial risk, worst realized loss as a percentage of capital and annual distributions. Annual results use the exit year, may be partial and show net after dropping the best one and three trades. The latter is null for fewer than four trades. This fixed-ledger diagnostic does not resimulate replacement fills or add points.

## Reruns and CSV

- **volatility** — scale price changes around a specified reference. Reconstruct coherent open, high, low and close prices with tick rounding. Preserve the defined gap convention and aggregate linked timeframes from the same data. Run 1.5x, 2x and 3x. Extend or refine the grid with any distinct finite multiplier above 1.
- **gap** — scale a documented opening or session discontinuity, preserve direction and rebuild subsequent prices, stops and executable fills. Include at least one run at 2x or above.
- **execution** — amplify a documented nonzero delay, slippage or liquidity shock on both sides. Keep unrelated fees unchanged. Include at least one run at 2x or above. If a baseline is zero, define a meaningful nonzero reference first.

Use one consistent definition per kind. Keep separate grids and reports for other paths. [Example CSV](../templates/scenarios-example.csv) uses UTF-8 with a unique header.

| Column | Definition |
| --- | --- |
| kind | volatility, gap or execution |
| multiple | Finite number above 1. Baseline drawdown comes from max_drawdown_pct at 1x. |
| drawdown_pct | Largest percentage decline from an equity peak to a later trough, nonnegative |
| drawdown_capital_pct | Scenario maximum cash drawdown as a percentage of opening capital. Legacy seven-column CSVs parse but lack G3 evidence. |
| net | Net cash P&L after costs |
| trades | Nonnegative integer count of completed trades |
| max_risk_pct | Maximum initial risk as a percentage of opening capital, positive when active |
| capital_shortfall | Observed funding shortfall, lowercase true or false in CSV and a boolean in JSON. Omit the run if unknown. |

With zero trades, net, drawdown and maximum risk must be zero. Report a confirmed shortfall even if it prevented opening the position. A loss with zero drawdown is invalid.

## Stricter volatility tests in v3.1.0

G2 applies the existing 3% research ceiling to each core scenario independently. Use the lower declared budget if supplied. Equality passes. No budget still means missing evidence. Extra multiples generate warnings for breaches and appear in `volatility_over_limit`.

For G3, include opening capital C in the running equity high H. At each marked equity E, compute both (H−E)/H and (H−E)/C. Take their maxima independently and multiply by 100. They can peak on different dates. The second cannot be smaller. Recompute both when moving from daily to intraday marking. The CLI retains `first_hit_multiple` and adds `first_capital_hit_multiple`.

A threshold hit in either series or missing capital drawdown on an active observation through the checkpoint prevents that G3 point. Both series apply to the 25% and 40% volatility caps and the 30% warning. A decline equal to opening capital can occur while equity remains positive. The veto still requires an actual shortfall or a drawdown of at least 100% relative to the running high.

## How points are awarded

| Item | Points | Rule |
| --- | ---: | --- |
| G1 | 4 | Requires budget, baseline P95 and maximum, and no breach across baseline and scenarios. One each for a verified limit, P95 ≤2%, overall peak risk ≤3% and budget ≤3%. |
| G2 | 3 | One per core volatility run (1.5x, 2x, 3x) with positive net, at least 20% of baseline trades and peak initial risk within the lower of 3% and any declared budget. |
| G3 | 3 | One each for both drawdown measures strictly below 10% through 1.5x, 20% through 2x and 30% through 3x. Include baseline and all earlier active observations. All core runs through that point must exist and retain at least 20% of baseline trades. |
| G4 | 3 | 1.5 each for gap and execution. Each kind needs a run ≥2x and every run of that kind must have positive net, at least 20% of baseline trades and drawdown ≤25%. |
| G5 | 2 | Recent divided by early median risk. Award 2 at ≤1.5, 1 above 1.5 through 2 and 0 above 2 or if missing. |

Extra observations can reveal earlier breaches but add no bonus. F still requires independent execution evidence. The six non-scenario fields excluding current_multiple, three core multiples, gap ≥2x and execution ≥2x plus baseline and three core capital drawdowns supply fifteen coverage checks worth ten confidence points in total. Observed failures count toward coverage. A fully absent G contributes zero and caps the grade at B+.

## Limits and interpretation

| Outcome | Any trigger |
| --- | --- |
| B+ cap | Missing G evidence, absent or unverified limit, peak initial risk >3%, G below 12 or current volatility above the highest active volatility run (floor 1x) |
| B cap | Peak initial risk >5% or above budget, or volatility drawdown >25% at any tested multiple above 1 through 2 |
| C cap | Volatility drawdown >40% at any tested multiple above 1 through 2 |
| Veto | Any confirmed capital shortfall or high-water drawdown ≥100%. No score. Takes precedence over missing required data. |

Apply the strictest cap across all layers. Zero trades, fewer than 20% of baseline trades, nonpositive active net, volatility drawdown >30%, gap or execution drawdown >25% and drift >2 trigger warnings. G warnings, missing items or caps require revalidation. With no current reading, outside_range is null.

For an example with identical drawdown series, baseline drawdown is 8%. At 1.5x, 1.75x, 2x, 3x and 5x the drawdowns are 9%, 21%, 17%, 26% and 34%. The first observed 10% and 20% breaches both occur at 1.75x. The first 30% breach is at 5x. With sufficient activity, G3 scores 2/3. The recovery at 2x does not erase the earlier crossing.

`first_hit_multiple` uses observed points only. A 1 means the baseline already breached. A null means no crossing was seen among active observations. Check `active_multiples`, `inactive`, `low_participation` and `missing`. If the current multiple rises to 6x while active tests end at 5x, extend the grid with frozen rules. No interpolation or extrapolation establishes a safe range.

The shipped synthetic example has baseline drawdown of 22%, so 10% and 20% are reached at 1x. No active test reaches 30%. G scores 4 + 3 + 1 + 3 + 2 = 13. Keep old reports with their original version and rerun comparisons under one policy. v2 totals and confidence weights differ from v3.
