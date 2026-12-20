# Replay protocol and risk scoring v4.0.0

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

## Risk points

Use opening capital for all trade risk percentages. Supply risk_control with budget_status (declared or none), budget_pct if declared, limit_verified, limit_source and current_multiple. Verification needs a rule and evidence of a boundary test. Clip each ratio to [0,1].

| Item | Maximum | Calculation |
| --- | ---: | --- |
| G1 | 40 | 15 for enforcing the limit, 10 for baseline P95 ≤ 2%, 10 for all-run maximum ≤ 3%, 5 for declared budget ≤ 3%. No budget or any breach zeros G1. |
| G2 | 50 | 5 per level times clipped net retention against the positive baseline. A risk above the lower of budget and 3% zeros this component. Use 3% without a budget. |
| G3 | 60 | D is the larger of peak and opening-capital drawdown percentages. H is the maximum D from baseline through this level on the same path including intermediate tests. L is 10%, 15%, 20%, 25%, 30% respectively. Award 4 × clip(1−D/L) + 2 × clip(1−H/L). |
| G4 | 30 | Each run earns 15 × clipped net retention × clip(1−peak drawdown in percent/25). Sum the minimum in each category. |
| G5 | 20 | R is the last-third median risk divided by the first-third median, ordered by entry and using floor(N/3) observations each. Score 20 up to 1.5, zero from 2, and 40 × (2−R) between. |

Each volatility group is worth 55. Require max(30, ceil(N/5)) trades per replay against N baseline closes. After verifying market coverage, a thin or empty run zeros its own G2 and G3 or G4 only. Carry measured drawdown forward. At each target level take the lowest combined G2 plus G3 from a single run, keeping both components together. Record ties and select in run_id order. Check funding and risk even on unselected runs.

With 151 trades the minimum is 31. For D=H=10% and L=15%, G3 earns 2. At 80% net retention within the risk limit, G2 earns 4. A reduction to 30 trades loses these 6 points while later levels remain independently eligible.
