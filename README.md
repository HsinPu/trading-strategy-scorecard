# Trading Strategy Scorecard

**v3.4.0** · English · [繁體中文](README.zh-TW.md) · [Changelog](CHANGELOG.md) · [Skill instructions](skill/SKILL.md)

If prices rose 20,000 points and then fell 20,000, would the strategy still trade? Could the account fund its positions? **Point-target stress in v3.4.0** lets you choose the size of a move, verify both directions at bar closes and inspect trades, drawdowns and funding. A move can span several sessions or days. These scenarios give no forecast of timing, direction or probability.

The scorecard combines performance, risk, statistical quality, robustness and execution evidence into **100 points**. It reports grade ceilings, evidence coverage and missing checks separately. The local tools prepare schedules, validate inputs and calculate scores. Your backtester reconstructs prices, fills orders and marks equity.

| Question | Method | Report field |
| --- | --- | --- |
| How much extra stress should a quiet or volatile market receive? | Compare the last 5 sessions with the previous 60 in each group | `volatility_schedule` |
| Could the strategy withstand a move of a given size? | Use a five-session span across groups, replay five targets and verify rises and falls | `target_stress` |
| Can I reproduce an older result? | Keep the original version, costs and fixed-multiplier runs as a separate control | `mode=fixed` |

## 1. Run the synthetic examples

Use Python 3.10+ with the standard library. Run these commands from the repository root. Text reports use Traditional Chinese by default. Add `--json` for English field names. The tools have no broker connection and place no orders.

```sh
git clone --branch v3.4.0 --depth 1 https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

The [sample settings](skill/templates/metrics-example.json) include fixed-multiplier results. Look for **63.8/100, C+, evidence coverage 76.0/100**. The `delay` check failed and `native` and `paper` are missing, so `live_decision` is `not_ready`.

### Rebuild both schedules

Create an adaptive plan from the [synthetic session ranges](examples/adaptive-ranges.csv) and score the [adaptive scenarios](examples/adaptive-scenarios.csv). The example includes `--extra 4`. Omitting that level changes the plan identifier.

```sh
python -B -X utf8 skill/scripts/adaptive.py examples/adaptive-ranges.csv demo-plan.json --extra 4
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/adaptive-scenarios.csv --volatility-plan demo-plan.json
```

| What to check | Expected result |
| --- | --- |
| 66 day and 66 night sessions | Each group has 65 warmups and one adaptive session |
| Last session in each group at level 3 | Day 2×, night 5× |
| Level 10 minimum / median / maximum | 5.5× / 10× / 19× |
| First cash drawdown of 30% of starting capital | Extra level 4. The crossing stands even though levels 5 and 10 recover below 30% |
| Layer G and total | 12.6/15 and **62.6/100, C+**. The decision remains `not_ready` |

Next, use [highs and lows for the same sessions](examples/target-sessions.csv) to build the point-target plan. Add the [target results](examples/target-runs.csv) to the review. Keep the `demo-plan.json` from the previous step.

```sh
python -B -X utf8 skill/scripts/target.py examples/target-sessions.csv demo-target-plan.json --anchor 500000 --targets 1000 2000 5000 10000 20000
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/adaptive-scenarios.csv --volatility-plan demo-plan.json --target-plan demo-target-plan.json --target-runs examples/target-runs.csv --json
```

Expect **63.2/100, C+, layer G 13.2/15**. Of 132 sessions, 5 are warmups and 127 have usable spans. All five targets pass G2. The 5,000, 10,000 and 20,000 point targets pass G3. The decision remains `not_ready`. The financial fields, leverage and trade counts in these examples are hand-written test inputs. You can reproduce the directional counts below. The score difference reflects changes in evidence and weighting and says nothing about an improvement in the strategy.

### Check the funding veto

The [veto example](examples/target-veto.csv) changes only `capital_shortfall` to `true` at 20,000 points. Reuse both plans.

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/adaptive-scenarios.csv --volatility-plan demo-plan.json --target-plan demo-target-plan.json --target-runs examples/target-veto.csv --json
```

Expect exit code `1`, `status=veto` and `capital shortfall: target@20000pt`. This review has no numeric score. Retain the time of the first funding failure, open positions and marked equity from the engine. A score from a smaller test range cannot stand in for this result.

## 2. Replay a 20,000-point rise and fall across sessions

### Choose targets, a starting price and capital

Before looking at results, fix the instrument, point value, tick size, time zone, session boundaries, missing-bar policy, costs, capital, risk budget and strategy version. Specify **five positive, strictly increasing point targets**. The example uses 1,000, 2,000, 5,000, 10,000 and 20,000 points. Choose values suited to the instrument. The largest may exceed 20,000. Start each replay from the original price history.

`--anchor 500000` sets the first synthetic opening price. Set starting capital separately. Changing the price affects notional exposure and can affect percentage signals, fills and margin requirements. To explore different price levels, generate a separate plan, replay and report for each anchor. Keep capital fixed even if a replay runs out of funds.

### Build a plan from the original market

Export one row per completed session using the [session template](skill/templates/target-sessions.csv). Use strictly increasing local ISO timestamps without offsets in one time zone. Keep a night session together across midnight. Prices must satisfy `0 < low ≤ high`. When both schedules are supplied, the start time, session group and `high − low` must agree row by row.

```csv
start,session,high,low
2024-01-01T09:00,day,10050,9950
2024-01-01T18:00,night,10050,9950
2024-01-02T09:00,day,10050,9950
```

Use [target.py](skill/scripts/target.py) to write `targets.json`. The file contains the full history, but each factor uses only sessions completed before the current open. The current high and low enter the history after that factor is fixed.

```sh
python -B -X utf8 skill/scripts/target.py sessions.csv targets.json --anchor 500000 --targets 1000 2000 5000 10000 20000
```

```text
W = max(high[i-5:i]) - min(low[i-5:i])
m = max(1, T / W)    # W > 0
```

`W` is the **highest high minus the lowest low** across the previous five consecutive sessions. This includes day and night sessions and the gaps between them. `T` is the target for one replay. The first five sessions have status `warmup`. A full window with `W=0` has status `flat`. Both use 1× and contribute no crossings. The tool rejects a plan with no `ready` sessions.

| Previous span W | Target T | Factor m | Interpretation |
| ---: | ---: | ---: | --- |
| 100 | 20,000 | 200× | Quiet conditions can generate very large factors |
| 2,500 | 20,000 | 8× | Scale in proportion to the recent span |
| 25,000 | 20,000 | 1× | Preserve moves already large enough |

There is no fixed upper bound on the multiplier. Scaling price changes cannot guarantee a crossing. As the trailing span changes, the factor can change at the next open.

### Transform prices and rerun the strategy

1. Match `targets[j]` with `sessions[i].factors[j]` and hold that factor constant for the session. Translate the original first open to `anchor`. For later sessions, use the previous session's close in each price series.
2. Apply the formula below to every open, high, low and close. `P` is an original price, `C` an original close and `S` a synthetic price. The new session's factor applies to the opening gap too. Carry the unrounded synthetic close internally and round only emitted prices to the tick.
3. Stop and record the scenario if a price becomes nonpositive or overflows. Do not clip prices, silently change factors or choose a convenient anchor from a future low.
4. Rerun indicators, orders, fills, slippage, costs, stops, position risk and marked equity with the frozen strategy. Keep the bar and trade logs. Multiplying the original profit by a factor would miss changes in fills, stops and time out of the market.

```text
S(first) = anchor + (P - original_first_open)
S(i) = S_close(i-1) + (P - C(i-1)) * m(i)
```

### Verify each direction at bar closes

Set the pivot at the first `ready` synthetic open. Compare each synthetic bar close with the pivot. At `+T` or higher count one rise. At `−T` or lower count one fall. In either case, reset the pivot to that close. A gap spanning two targets still counts once. Otherwise carry the pivot across sessions and midnight. Clear it when the window becomes unusable and restart at the next usable open.

The worked example uses one bar per session and a one-point tick. Each open equals the previous close. The first five original closes are 10,000 and the initial synthetic price is 500,000. Set the pivot at the open of session 6.

| Session | Original close | W | m | Synthetic close | Change from pivot | Count and next pivot |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 10,050 | 100 | 200 | 510,000 | +10,000 | Keep 500,000 |
| 7 | 10,100 | 100 | 200 | 520,000 | +20,000 | One rise, reset to 520,000 |
| 8 | 10,000 | 150 | 133⅓ | 506,667 | −13,333 | Keep 520,000 |
| 9 | 9,950 | 150 | 133⅓ | 500,000 | −20,000 | One fall, reset to 500,000 |

All later original closes are 10,000. The complete path has `up_moves=1` and `down_moves=1`. Record the largest displacement in each direction from the pivot then in force as nonnegative `max_up_points` and `max_down_points`. A gap can take these beyond the target. A high-low span alone supplies no crossing evidence. An upward crossing alone leaves the downward test unverified.

### Return results and check identifiers

Use the [target results template](skill/templates/target-runs.csv) with one row per tested target. Choose `target_points` from the plan and use that target plan's `plan_id`. The remaining financial fields cover two drawdowns, net profit after costs, closed trades, maximum initial trade risk, observed funding failure and both leverage measures.

```csv
target_points,up_moves,down_moves,max_up_points,max_down_points,drawdown_pct,drawdown_capital_pct,net,trades,max_risk_pct,capital_shortfall,entry_leverage,holding_leverage,plan_id
```

For a completed run with no trades, zero the trading values and keep the observed market moves. Omit untested rows. Each submitted CSV row needs all fields. Supply `--target-plan` with `--target-runs` or embed `target_plan` and `target_runs` in `risk_control`. The scorer rebuilds the plan and checks identifiers and directional consistency. Verify the actual sequence of prices and fills in the engine logs.

## 3. Adaptive multipliers on the same market history

To test different volatility environments, feed [adaptive.py](skill/scripts/adaptive.py) the unmodified high-low range of each session. Sort by time and build a separate history per group. Keep strategy P&L, synthetic prices and full-sample percentiles out of calibration. When testing truncated histories, compare the overlapping sessions and factors. Truncation changes the full `plan_id`.

```csv
start,session,range_points
2024-01-01T09:00,day,100
2024-01-01T18:00,night,100
2024-01-02T09:00,day,100
```

### Two non-overlapping windows

`R` is the median range of the last 5 completed sessions in the same group. `B` is the median of the 60 immediately before those 5. Freeze the factor before adding the current session's range. For stress level `k`, scale only the increment above 1×.

```text
s = min(2, max(0.25, B / R))
m(t, k) = 1 + (k - 1) * s
```

With `B=100` points, level 3 produces 5× when `R=50` and 2× when `R=200`. A sudden shock after a quiet period may still receive a large multiplier.

| R in points | B/R | s | m at level 3 | m at level 10 |
| ---: | ---: | ---: | ---: | ---: |
| 25 | 4 | 2 | 5 | 19 |
| 50 | 2 | 2 | 5 | 19 |
| 100 | 1 | 1 | 3 | 10 |
| 200 | 0.5 | 0.5 | 2 | 5.5 |
| 500 | 0.2 | 0.25 | 1.5 | 3.25 |

| `status` | When it applies | Result |
| --- | --- | --- |
| `warmup` | Fewer than 65 earlier sessions in that group | s is 1, so m equals k. Adaptation can begin on session 66 |
| `zero_range` | Enough history, but R or B is zero | s is 1. The report counts these separately |
| `adaptive` | Both medians are positive | Apply the formula. If R equals B, m still equals k |

### From a stress level to fills

The five required levels are 1.5, 2, 3, 5 and 10. This example adds an intermediate level of 4. Map `levels[j]` to each session's `factors[j]`. Replay each level independently using the previous-close formula in section 2. Run gap shocks and execution tests such as delay or slippage separately.

```sh
python -B -X utf8 skill/scripts/adaptive.py ranges.csv plan.json --extra 4
```

Return the [adaptive scenario template](skill/templates/scenarios-adaptive.csv) with a unique row for each `kind,multiple` pair. For `volatility`, put the level `k` in `multiple`. All rows, including `gap` and `execution`, share the **adaptive plan's** `plan_id`. The point-target batch has its own identifier.

```csv
kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage,plan_id
```

```sh
python -B -X utf8 skill/scripts/scorecard.py settings.json --scenarios scenarios.csv --volatility-plan plan.json --json
```

Inspect `summary.resilience.volatility_schedule` for warmups by group and the minimum, median and maximum realized factors at each level. At the highest level with trades, `range_limit` is the **minimum factor over all sessions**, including warmups and sessions without positions. Fixed mode uses the highest multiplier with trades. The fallback is 1 if no volatility run traded. The example reaches 19× in one session and covers 5.5× across all sessions. Point targets never extend this bound.

With a comparable `risk_control.current_multiple` of 6, the example flags `outside_range` and `revalidation_required`. Extend the levels and replay. An unknown current reading leaves `outside_range=null`. The scorer does not monitor live prices and the tested range cannot guarantee future safety.

## 4. Import your own evidence

### Installation and audit

For Codex, copy the entire [skill/](skill/) directory to `.agents/skills/trading-strategy-scorecard/` in your project. For other agents use their skill directory, retain subdirectories and the license, and follow [AGENTS.md](AGENTS.md). From inside `skill/`, drop the `skill/` prefix and use `../examples/` for repository examples.

Read the [scoring contract](skill/references/scorecard.md) and [layer G guide](skill/references/resilience.en.md). Copy the [blank template](skill/templates/metrics-template.json) to `settings.json`. Use `null` for unknowns, `false` for verified failures and `true` for verified passes. Keep synthetic audit values out of real studies.

- Confirm `costs_included`, `lookahead_checked`, `has_oos`, `rules_clear`, `params_frozen` and `known_bias`. Choose `next_open`, `next_bar_open`, `next_close` or `mixed_next_bar` for `fill_rule`. Document mixed fills in `fill_details`.
- Use `historical` for walk-forward results used in selection, `untouched` for a reserved sample excluded from selection and `forward` for new data after freezing. Use one currency. Write 2% as 2 in percentage fields and 0.02 in probability fields.
- For manual DSR, supply the trial count `trials_k` and an equally long `trial_sharpes_daily` array. Repeated trials count toward the search. PBO removes duplicate return paths separately.

### Files and reconciliation

Use `YYYY-MM-DD` dates. Supply files as available. Calculated values replace matching settings. For a point-target review, also supply the files from section 2.

| File | UTF-8 columns | What to check |
| --- | --- | --- |
| `equity.csv` | `date,equity` | Initial capital on the preceding day, followed by positive marked equity for each calendar day |
| `trades.csv` | `date,pnl,risk` with optional `regime` | Exit order, net cash P&L and positive initial cash risk |
| `candidates.csv` | `date` plus one column per trial | Decimal daily returns aligned with equity returns, including the target and at least two distinct paths |
| `folds.csv` | `train_end,start,end,is_cagr,oos_cagr` | Training precedes testing, test windows do not overlap, annualized returns are decimals |
| `stress.csv` | `kind,variant,net,pf` | Parameter perturbations and 1.5× and 2× cost reruns with net cash profit and profit factor |
| `scenarios.csv` | Eleven adaptive columns or the [fixed template](skill/templates/scenarios-template.csv) | One row per rerun. Supply `plan.json` for an adaptive batch |

The first command shows a full review with a zero annual benchmark. Substitute your confirmed benchmark. The second compares metrics files and reports differences from the first only for scored cases with matching profiles. Match versions, periods, capital, costs, scenario coverage and targets when comparing results.

```sh
python -B -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --scenarios scenarios.csv --volatility-plan plan.json --target-plan targets.json --target-runs target-runs.csv --json
python -B -X utf8 skill/scripts/scorecard.py baseline.json candidate.json --json
```

[analytics.py](skill/scripts/analytics.py) calculates rolling 3, 6, 12 and 24 month returns, profit concentration, Deflated Sharpe Ratio (DSR), probability of backtest overfitting (PBO), walk-forward efficiency (WFE) and resampling in blocks of 1, 5 and 10 trades. Defaults are `--runs 10000 --seed 161`. With trade data, `--maintenance` accepts a positive cash amount below starting capital as a fixed resampling threshold.

[scorecard.py](skill/scripts/scorecard.py) combines the inputs. Check `diagnostics.unreconciled_pnl` and `diagnostics.risk_sources` before reading `summary`. Retain the entire report because `metrics` alone loses reconciliation evidence. For intraday marked equity, use matching frequencies across baseline and scenarios. Recalculate maximum drawdown, underwater duration, Calmar and opening-capital drawdown together.

## 5. How scoring works

The [model](skill/scripts/model.py) sums seven layers using the [scoring curves](skill/scripts/anchors.py). The total includes F. Evidence coverage is separate.

| Layer | Max | Components in scoring order |
| --- | ---: | --- |
| A · Profitability | 12 | Annual excess return 5, net expectancy in risk units 4, profit factor 3 |
| B · Drawdown and losses | 20 | Maximum drawdown 8, underwater duration 4, worst month 4, longest losing streak 4 |
| C · Risk-adjusted returns | 10 | Sharpe 4, Sortino 3, Calmar 3 |
| D · Statistical quality | 13 | Trade count 2, DSR 3, SQN 2, removal of the three largest winners 3, PBO 3 |
| E · Robustness | 20 | Positive walk-forward windows 4, WFE 3, parameters 4, costs 3, regimes 3, resampling 3 |
| F · Execution | 10 | Seven profile-specific checks weighted 2, 2, 2, 1, 1, 1, 1 |
| G · Capital risk and stress | 15 | Initial risk 4, volatility 3, reverse stress 3, gaps and execution 3, risk drift 2 |

### Two sets of tests in layer G

The [risk calculation](skill/scripts/resilience.py) keeps a maximum of 15 points. Without target evidence, `target_stress=null`. G2 and G3 each award 0.6 per checkpoint over five levels. With targets, each component allocates 1.5 points to the original levels and 1.5 to point targets, worth 0.3 per checkpoint. Evaluate the two sequences independently.

| Checkpoint | 1 | 2 | 3 | 4 | 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original volatility level | 1.5 | 2 | 3 | 5 | 10 |
| Example target in points | 1,000 | 2,000 | 5,000 | 10,000 | 20,000 |
| G3 requires both drawdowns strictly below | 10% | 20% | 30% | 30% | 30% |

- **G1 initial risk, 4 points.** Supply a predeclared budget, baseline P95 and maximum initial risk. Award one point each for a verified limit, P95 ≤2%, maximum across baseline and all runs ≤3%, and budget ≤3%. A budget breach zeros G1. Include round-trip costs in initial risk and divide by starting capital.
- **G2 volatility adaptation, 3 points.** Each run needs positive net profit, at least 20% of baseline trades and maximum initial trade risk within the lower of 3% and the declared budget. A missing budget leaves the 3% check active and the declaration unverified. Target runs also require a crossing in each direction.
- **G3 reverse stress, 3 points.** Check both drawdowns from the baseline through each checkpoint. Equality counts as a hit, including at extra levels. Missing required runs, insufficient trades or a missing direction in a target run block that checkpoint and later ones. G3 is independent of G2. A 22% drawdown blocks the 10% and 20% checks while leaving later 30% checks possible.
- **G4 gaps and execution, 3 points.** Each category earns 1.5. Each needs at least one test at 2× or above. Every run in the category must stay profitable after costs, retain at least 20% of baseline trades and have peak drawdown ≤25%.
- **G5 risk drift, 2 points.** Divide median initial risk in the last third of trades by the median in the first third. A ratio ≤1.5 earns 2 points, above 1.5 through 2 earns 1, and above 2 or unknown earns zero.

In the synthetic batch both sets pass all five G2 checks for 3 points. The original set hits 30% of opening capital at extra level 4, so only level 3 passes G3. The target set passes the final three checkpoints. Together these contribute `(1 + 3) × 0.3 = 1.2` points. G1, G4 and G5 supply another 9, bringing G to 13.2/15.

### Locate the first drawdown crossings

Let C be starting capital, E marked equity and H its running high starting at C. For 100 → 80 → 200 → 170, `max(100 × (H−E)/H)` reaches 20% on the first fall. The maximum of `100 × (H−E)/C` reaches 30% on the second. Calculate the two maxima independently.

| Location under `summary.resilience` | Peak drawdown | Opening-capital drawdown | Already hit at baseline |
| --- | --- | --- | --- |
| Original levels | `first_hit_multiple` | `first_capital_hit_multiple` | 1 |
| `target_stress` | `first_hit_points` | `first_capital_hit_points` | 0 |

Inspect 10%, 20% and 30% separately. A `null` means no hit was observed in the tested range. Check `missing`, `inactive`, `low_participation`, `missing_capital_multiples` and target `observations[].issues` alongside it. For both target measures the demo reaches 10% and 20% at baseline and has no observed 30% crossing.

### Execution and margin in layer F

Use the first five keys for your `profile` under `execution`. Every profile ends with F6 `native` for platform reconciliation and F7 `paper` for paper trading.

| Profile | F1 | F2 | F3 | F4 | F5 |
| --- | --- | --- | --- | --- | --- |
| `generic` | `capital` | `gap` | `delay` | `liquidity` | `data_gap` |
| `stocks` | `cash_limit` | `corporate_actions` | `delay` | `liquidity` | `survivorship` |
| `txf` | `margin` | `overnight_gap` | `delay` | `rollover` | `data_gap` |
| `crypto_spot` | `cash_limit` | `flash_crash` | `delay` | `liquidity` | `exchange_outage` |
| `crypto_perp` | `liquidation` | `funding` | `delay` | `liquidity` | `exchange_outage` |
| `intraday` | `margin` | `session_close` | `delay` | `liquidity` | `data_gap` |
| `portfolio` | `shared_capital` | `joint_drawdown` | `delay` | `correlation` | `data_gap` |

The [margin screen](skill/scripts/margin.py) is required for `txf`, `intraday` and `crypto_perp`. The rates in this synthetic `risk_control` fragment are illustrative. Record entry and holding leverage for the baseline, volatility runs and point targets.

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

Multiply peak notional exposure relative to pre-entry equity by the initial margin rate. Multiply peak marked leverage while holding by the maintenance rate. Either projection above 100% of equity zeros F1 and caps the grade at C. Compare `declared_capital_check` and `effective_capital_check` in `margin_stress`. Passing the screen still requires underlying evidence. Simulate rejected orders, calls, liquidation and replacement fills in the engine. A confirmed shortfall requires `capital_shortfall=true` and vetoes scoring.

## 6. Interpret the grade and execution decision

The total determines `raw_grade`. The strictest ceiling sets `quality_grade` without changing the numeric total. Use the larger of peak and opening-capital drawdowns for scenario ceilings, including point targets.

| Raw grade | A+ | A | B+ | B | C+ | C | D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Minimum score | 93 | 85 | 78 | 70 | 62 | 55 | 0 |

| Ceiling | Conditions that can trigger it |
| --- | --- |
| B+ | Historical validation only, missing DSR or PBO, incomplete stress or margin evidence, unverified risk limit, G below 12/15 or peak initial risk >3% |
| B | Unfrozen parameters, fewer than 100 trades, PBO ≥50%, initial risk over budget or >5%, volatility drawdown >25% or a current ratio above `range_limit` |
| C | Failed capital check, projected margin above equity, simulated ruin rate ≥5%, initial risk >10% or volatility drawdown >40% |
| D | Initial risk >20% or volatility drawdown >60% |

**Evidence coverage** appears separately as `confidence`. Statistics and robustness contribute 30 points, G contributes 10 (19 items, or 24 with targets), execution 20, frozen parameters 10, sample size 10 and validation type up to 20. Observed failures count as evidence. Coverage cannot predict the probability of profit.

**Vetoes** include any confirmed funding shortfall, scenario peak drawdown reaching 100%, omitted costs, a failed look-ahead check, no out-of-sample validation, unclear rules, known bias, same-close fills, `validation=none`, less than a year, fewer than 30 trades, nonpositive net expectancy, profit factor below 1.1 or baseline maximum drawdown above 50%.

| Exit | Status | Meaning |
| --- | --- | --- |
| 0 | `scored` | Read the numeric result and decision. Success only confirms the calculation. |
| 1 | `incomplete` or `veto` | No numeric result. Inspect `missing` or `veto`. |
| 2 | `invalid` | Correct types, duplicate keys, units or contradictory evidence. JSON errors go to stderr. |

Report the score and maximum, raw and capped grades, coverage, G, and passed, failed and missing execution checks from `summary`. Explain `live_decision` using `caps`, `weakest` and `notes`.

- `not_ready` indicates a veto or failed execution check.
- `insufficient_evidence` calls for more evidence, resolution of warnings or grade limits, or forward validation.
- `manual_review` requires forward evidence, complete execution checks and no unresolved issues. It allows human review. The tool never approves live trading.

## 7. Reproduce fixed runs and test your installation

Fixed inputs omit `plan_id` and `--volatility-plan`. Here is the original 10× example row. If the original history is unavailable, retain the older report and mark adaptive and target stress as unverified. Never attach a new identifier to an old result to represent a replay.

```csv
kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage
volatility,10,28,900,35,2,false,29,12,13.2
```

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/volatility-stress.csv --json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/margin-stress.csv --json
```

| Synthetic input | F / 10 | G / 15 | Score and grade | What changed |
| --- | ---: | ---: | --- | --- |
| [Standard](skill/templates/scenarios-example.csv) | 6 | 13.8 | 63.8/100 · C+ | Baseline drawdowns already exceed 10% and 20%. The three 30% checks pass. |
| [Risk breach at 2×](examples/volatility-stress.csv) | 6 | 7.4 | 57.4/100 · C | Initial risk reaches 2.1% against a 2% budget. Capital drawdown reaches 30%. |
| [Margin pressure at 10×](examples/margin-stress.csv) | 4 | 13.8 | 61.8/100 · C | Entry leverage reaches 22×. At the illustrative 5% rate, initial margin consumes 110% of equity. |

Run the [repository tests](tests/) and [skill tests](skill/tests/) below. To [report an issue](https://github.com/HsinPu/trading-strategy-scorecard/issues), include the Python version, command and minimal synthetic inputs. Remove account information.

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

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

For Taiwan index futures, see the Taiwan Futures Exchange’s [contract specification](https://www.taifex.com.tw/cht/2/tX) for point value and [margin methodology](https://www.taifex.com.tw/cht/5/margingReqIndexFut?menuid1=12) for the link between contract exposure and margin. The demo’s 5% and 4% are illustrative. Verify the rates and rules applicable to your own period.

The code and skill are distributed under the [MIT license](LICENSE). Archived sources belong to their respective owners. This tool supports research only.
