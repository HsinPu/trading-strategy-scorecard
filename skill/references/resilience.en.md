# Replay protocol and risk scoring v4.3.0

Follow the [two-account contract](walkforward.md) first. Apply each rule below per account. Keep the price path and market ID identical. For the walk account, use walk_plan_id in every returned plan_id. Restart its target counter at the first eligible open on or after deployment. Warm-up observations never satisfy walk_directions. Return neither directions field. Combine E3 by component, G1 by minimum, G2/G3 as a pair per level and G4 per bucket. Multiply the smaller G5 by the weakest stop-scale factor. Check dual.total_complete against dual.total_required.

Also apply [path and coverage rules](review.en.md). Replay path-inverse and path-rotation on both accounts. For a single asset the core plan now has 14 tasks. Histories with nonpositive quotes do not earn credit for the affected stress. A target path with unusable prices cannot establish two-sided coverage. Preserve first invalid times and raw minima, and distinguish price caps from observed order rejections.

## Build the manifest

Run `python -B -X utf8 scripts/scorecard.py templates/metrics-example.json --plan` from the skill directory for a synthetic manifest. Substitute your own account settings, assets and original bars for research. Each task supplies a run_id, kind, level, symbols, plan_id, market_id and prices by symbol as [time, open, high, low, close]. Keep the per-symbol schedule identifiers, input data and engine logs. An identifier binds data to a plan. Evidence of actual execution must come from the originating engine.

- Each assets row defines symbol, market, timezone, profile, traits, tick, point_value, anchor, mode and targets. The anchor is the first synthetic opening price on the target path. Capital is a separate monetary input.
- Each bars row supplies symbol, start (session start), session (clock group), at (bar time), open, high, low and close. Include UTC offsets and retain the session start through midnight. Supply the original market for the evaluation period and enough earlier history. Build session ranges from original bars only.
- Use the original engine for signals, fills, fees, risk and marked equity on each path. Keep account, strategy and costs fixed except for the factor being tested. Never multiply realized profits to simulate a run.
- Run all five adaptive levels, five target levels and at least one 2× gap and one 2× execution replay. The latter use the original bars and apply the shock inside the engine. Register additional full-account adaptive levels or gap and execution runs of at least 2× in extra using run_id, kind, level and symbols. Different runs at the same execution multiplier count separately.

## Adaptive group

For each symbol and clock group, take median high minus low ranges over the last five completed sessions (a) and the preceding 60 (b). At each level k in 1.5, 2, 3, 5, 10 use

```text
scale = min(2, max(0.25, b / a))
m = 1 + (k - 1) * scale
```

Use k during warmup and zero-range windows. Require adaptive observations in each group. For a=200, b=100 and k=5 the factor is 3. Compare prefix factors when truncating the data. A different length changes the whole plan ID. For each symbol, take the highest minimum actual factor among traded levels, then the lowest such bound across symbols. Compare current_multiple to this range.

## Target group

Use five positive increasing targets per asset. For mode points supply point values. For percent, multiply each percentage by reference_price and divide by 100. The reference_at timestamp must be no later than frozen_at. Round to the nearest tick, half up, and recheck positivity and strict order. At 200,000 a 10% target is 20,000 points.

Let W equal the highest high less the lowest low across the last five completed sessions across clock groups. Use max(1, target/W). Use 1 on unavailable or flat windows and clear the displacement origin. Both groups chain each price as previous synthetic close plus m times the original change from the previous original close. Align to the tick. Start from the original opening price for the first price difference. Preserve gaps.

Set the origin to the first valid synthetic open. Count an up or down move at a close that reaches the signed target from the origin, then reset to that close. Keep the origin across days and sessions. Each stressed symbol must reach both directions in any order. Intrabar extremes alone cannot establish a hit. This is a conditional replay without a forecast date or probability.

With M ≥ 2 assets, each level requires one joint and M single-asset runs. Leave unstressed markets unchanged and replay the shared account in time order. A two-asset portfolio needs 15 target runs in addition to the adaptive, gap and execution groups.

## Return evidence

Follow [the CSV header](../templates/scenarios-template.csv) or use inline JSON. Return task identifiers and source, the engine evidence reference. Use shock for a positive effective gap or execution change. Provide fills as [trade ID, exit timestamp, net P&L, initial risk amount, fees already charged] per close. An empty list means verified no trades. Omit the field for missing evidence.

Supply a chronological path of [timestamp, marked equity excluding external flows] including the first and last evaluation dates and all relevant extrema. Final equity less opening capital must match closed net plus open_change within unit. Report shortfall and first_shortfall_at. An optional funding_line triggers below the assumed line. Nonpositive equity also vetoes the account. Review the first hit, value and deficit. Do not substitute a narrower run.

For each margined asset, set rates with initial_rate_pct and maintenance_rate_pct. Supply maximum entry_leverage against pre-order equity and holding_leverage against contemporaneous marked equity in base_exposures and each active run's exposures. The higher product of leverage and rate over 100% fails F1 and caps quality at C. Keep the impact of the synthetic price anchor, shared capital tests and actual funding failure separate.

## Regular, extreme and compound runs

Declare `fitted` and freeze a [perturbation table](../templates/perturbations-template.csv) before scoring. Each row has a unique variant, scope (deployment or training) and a description of the change. Register individual changes on both sides where feasible, with original and new values, training method and coverage. Every strategy supplies deployment probes. A fitted model also supplies retraining probes. Audit the search log for undisclosed settings.

1. The exported manifest retains the primary price paths in `tasks` and registers additional runs in `challenges`. Extreme parents include the highest adaptive level including extras and every level-five target scope, joint and individual. P perturbations and H extreme markets require `P × (1 + H) + 2 × H` additional runs. One asset and one deployment change yield 12 plus 7 runs.
2. Resolve each `parent_id` against the primary tasks. Baseline uses original bars. Keep the entire account active. Copy run_id, plan_id, market_id, kind, symbols, level, parent_id, variant when present, cost_multiple and delay_bars to the [challenge table](../templates/challenges-template.csv). Omit prices, directions and walk_directions. Supply the same account paths, funding, fill, exposure and source fields as the primary replays. Review actual orders separately from identifier and arithmetic checks.
3. For `parameter`, use ordinary costs and fill rules. Replay every change in the regular and extreme markets. Fit training variants on the permitted original data, then apply the same models to each path. Match the regular stress summary to the replay within one monetary unit and reconcile PF when defined. Keep all results.
4. For `compound`, use the frozen strategy. Double all round-trip costs and add one bar on both entry and exit in each extreme market. Repeat with two bars on both legs. Measure each delay from its own normally eligible fill. Recompute stops, positions, subsequent orders and equity after delayed fills. Report `frictions` as [trade ID, regular all-in cost for this fill, stressed all-in cost, extra entry bars, extra exit bars]. Example `["T7", 8, 16, 2, 2]`. Include slippage and paid fees in cost, already reflected in net. Match every fill once. Base cost must be positive. The doubled amount must cover fees. Return an empty array for no fills. Retain timestamped order and decision logs.
5. Missing required evidence withholds the total. Actual shortfalls veto it even on unselected variants. All accounts enter margin checks and stress drawdown limits. Read `required` and `complete` for primary replays and `total_required` and `total_complete` for combined coverage.

## E3 sensitivity

Allocate 15 points to regular data and 20 to all extreme data combined. For each group take the largest `100 × |variant net / unchanged net on the same market − 1|` in either direction. Interpolate separately from full credit through 10% to half at 30% and zero from 60%. A nonpositive parent or variant, or a thin pair, zeros that component. Require max(30, ceil(N/5)) closes on unchanged accounts and regular variants. For extreme variants, replace N with the matched variant’s regular count. Regular and extreme deviations of 30% and 60% earn 7.5 points in total.

## Risk points

Use opening capital for all trade risk percentages. Supply risk_control with budget_status (declared or none), budget_pct if declared, limit_verified, limit_source and current_multiple. Verification needs a rule and evidence of a boundary test. Clip each ratio to [0,1].

| Item | Maximum | Calculation |
| --- | ---: | --- |
| G1 | 40 | 15 for enforcing the limit, 10 for baseline P95 ≤ 2%, 10 for maximum initial risk ≤ 3%, 5 for budget ≤ 3%. Apply the realized-loss factor. No budget or any planned breach zeros G1. |
| G2 | 50 | 5 per level times clipped net retention against the positive baseline. A risk above the lower of budget and 3% zeros this component. Use 3% without a budget. |
| G3 | 60 | D is the larger of peak and opening-capital drawdown percentages. H is the maximum D from baseline through this level on the same path including intermediate tests. L is 10%, 15%, 20%, 25%, 30% respectively. Award 4 × clip(1−D/L) + 2 × clip(1−H/L). |
| G4 | 30 | Sum the minima of gap, execution, adaptive compound and target compound. Each run earns 7.5 × clipped net retention versus the original account × clip(1−drawdown in percent/25). Use peak DD for the first two and D for compounds. |
| G5 | 20 | R is the last-third median risk divided by the first-third median, ordered by entry and using floor(N/3) observations each. Score 20 up to 1.5, zero from 2, and 40 × (2−R) between. |

Each volatility group is worth 55. Require max(30, ceil(N/5)) trades per replay against N baseline closes. After verifying market coverage, a thin or empty run zeros its own G2 and G3 or G4 only. Carry measured drawdown forward. At each target level take the lowest combined G2 plus G3 from a single run, keeping both components together. Record ties and select in run_id order. Check funding and risk even on unselected runs.

With 151 trades the minimum is 31. For D=H=10% and L=15%, G3 earns 2. At 80% net retention within the risk limit, G2 earns 4. A reduction to 30 trades loses these 6 points while later levels remain independently eligible.

### G1 realized losses

For each unchanged account (baseline, primary and compound) divide the number of net losses strictly above their own planned risk by all closes for P. Use losses strictly above the money budget for B. M is the largest net loss divided by the budget. The budget always uses opening capital. Take each maximum separately across traded accounts. Report variant losses separately with E3 stability.

`earned = planned points × [0.5 + 0.125 × (1−P) + 0.125 × (1−B) + 0.25 × clip(2−M)]`

With 40 initial points, P=20%, B=10% and M=2.4, the result is 28.5 points. Equality is within the limit. Empty accounts contribute no rate. An initial risk above the declared limit still zeros G1.
