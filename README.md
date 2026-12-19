# Trading Strategy Scorecard

**v3.3.0** · English · [繁體中文](README.zh-TW.md) · [Changelog](CHANGELOG.md) · [Agent instructions](skill/SKILL.md)

How much capital would a strategy need if volatility surged after a quiet market? This tool combines backtest performance, execution checks and capital stress into a **100-point score**. The report also shows grade limits, evidence coverage and checks that still need attention.

**Version 3.3.0 adjusts the volatility multiplier before each session.** At stress level 3, a recent range twice its reference produces a 2× multiplier. Half the reference produces 5×. Strategy parameters and scoring weights stay fixed while the replayed prices change. You can still run a fixed-multiplier control.

## 1. Read your first two reports

Use Python 3.10+ with the standard library. Run the commands below from the repository root. The tools run locally without a brokerage connection or order placement. The default text report is in Traditional Chinese. Add `--json` for structured output with English keys.

```sh
git clone --branch v3.3.0 --depth 1 https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

The [standard synthetic example](skill/templates/metrics-example.json) uses fixed multipliers. Expect **63.8/100, C+**, evidence coverage of **76.0/100**, execution of 6/10 with 4/7 checks passed, and stress resilience of 13.8/15. The delay check fails. Native reconciliation and paper trading remain unverified. The resulting `summary.live_decision` is `not_ready`.

### Run the adaptive example

The first command builds `demo-plan.json` from [synthetic session ranges](examples/adaptive-ranges.csv). The second reads the plan and a [matching synthetic result set](examples/adaptive-scenarios.csv). These two CSVs exercise the workflow without any real strategy or account data.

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

The two examples have different scenario outcomes. Their score difference illustrates the rules. To measure the effect of changing the stress method on a strategy, rerun that strategy under both methods.

## 2. How the multiplier adapts to the market

### Align session groups and timestamps

Export a UTF-8 `ranges.csv` from the **original, unstressed market**. Use one record per session. The `range_points` column holds the session high minus the session low in points, a finite nonnegative value. The example begins with these records.

```csv
start,session,range_points
2024-01-01T09:00,day,100
2024-01-01T18:00,night,100
2024-01-02T09:00,day,100
```

- Use local ISO timestamps without offsets for `start`, all on the same market clock. Sort the entire file in strictly increasing order. Give each `session` group a consistent name. Keep a night session together across midnight.
- A day session uses earlier day sessions. A night session uses earlier night sessions. This keeps differences in session length from driving the comparison. Define boundaries and how to handle missing bars in advance. Check completeness in the source engine.
- Freeze each factor before adding that session's range to history. The current high and low, trade outcomes, future data and transformed prices do not enter the current factor.

### Use two disjoint windows

Let t denote the next session within a group and k the requested stress level. Take two medians from the previous **65 completed sessions**. R is the median range of the most recent five, t−5 through t−1. B is the median range of the preceding 60, t−65 through t−6.

```text
s = min(2, max(0.25, B / R))
m(t, k) = 1 + (k - 1) * s
```

Only the additional shock scales with the ratio. A quiet market gets a larger addition. An already volatile market gets a smaller one. **The bounds 0.25 and 2 constrain s**. The actual multiplier m can exceed 2. Here B stays at 100 points.

| R in points | B/R | s | m at level 3 | m at level 10 |
| ---: | ---: | ---: | ---: | ---: |
| 25 | 4 | 2 | 5 | 19 |
| 50 | 2 | 2 | 5 | 19 |
| 100 | 1 | 1 | 3 | 10 |
| 200 | 0.5 | 0.5 | 2 | 5.5 |
| 500 | 0.2 | 0.25 | 1.5 | 3.25 |

**On the last day of the example**, both groups have 60 earlier ranges of 100 points. The latest five are 200 for day and 50 for night. That gives 2× and 5× at level 3. The final observed ranges of 25 and 400 can affect only later sessions in their respective groups.

| `status` | When it applies | Result |
| --- | --- | --- |
| `warmup` | Fewer than 65 earlier sessions in that group | s is 1, so m equals k. Adaptation can begin on session 66 |
| `zero_range` | Enough history, but R or B is zero | s is 1. The report counts these separately |
| `adaptive` | Both medians are positive | Apply the formula. If R equals B, m still equals k |

The windows and clamps are project research choices. A sudden spike can still coincide with a large multiplier. In a prolonged high-volatility regime, both medians may converge. Keep a fixed control to examine persistent amplification. The index level alone cannot determine the trading range or whether capital covers margin.

## 3. Replay the schedule in your own backtester

### Generate the plan

Freeze the strategy, costs, period, starting capital, risk budget and equity sampling frequency. Run [adaptive.py](skill/scripts/adaptive.py) with a separate output file. The core levels are 1.5, 2, 3, 5 and 10. This command adds level 4 to locate an earlier drawdown crossing.

```sh
python -B -X utf8 skill/scripts/adaptive.py ranges.csv plan.json --extra 4
```

The plan sorts `levels` in ascending order. Pair each `sessions[i].factors[j]` with `levels[j]`. Match every session timestamp, group and original range to the engine. Use `recent`, `reference`, `scale` and `status` to trace the calculation. Regenerate the plan after changing the history or levels.

### Check a price across a session boundary

Start each level from the original market. Document the first synthetic price and the gap convention. From the second session onward, apply the same session multiplier to each open, high, low and close.

```text
synthetic_price = previous_synthetic_close + (original_price - previous_original_close) * m(t, k)
```

Suppose the previous original close was 100, the synthetic close was 150 and the new session opens at 103 with a 2× multiplier. The synthetic open should be **156**. The original 3-point gap becomes 6 points. Multiplying 103 directly by 2 produces 206 and introduces a fictitious jump.

1. Carry the unrounded synthetic close. Round emitted OHLC prices to the instrument's tick size. Check price validity and OHLC ordering. Rebuild linked timeframes from the same underlying bars.
2. Recompute signals, pending orders, fills, costs, positions, stops, funding constraints and marked equity with the frozen strategy. A change in prices can eliminate a trade or create another one. Multiplying historical P&L cannot capture these changes.
3. Run gap and execution shocks separately, each at 2× or higher. The adaptive factors apply only to volatility runs. If you also shift the starting price level, report the change in notional exposure.
4. Truncate the original history at several dates. Regenerate and compare the earlier session records and factors. Compare prefixes because the whole-plan identifier changes with file length. Check a constant schedule against the previous engine using identical initial prices, rounding and fill rules.

### Return the scenario rows and plan identifier

The [adaptive template](skill/templates/scenarios-adaptive.csv) adds one column to the fixed format. Each `kind,multiple` pair must be unique.

```csv
kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage,plan_id
```

- For `volatility`, `multiple` is the requested level k. For `gap` and `execution`, use the actual shock multiplier for that test. Copy the same `plan_id` to **every** row of the batch, including gap and execution.
- `--scenarios` replaces the entire JSON scenario list. Supply all observed results together. Omit untested scenarios. Retain zero-trade runs with zero net, drawdown, initial risk and any supplied leverage values.
- The command below assumes `settings.json` contains complete baseline metrics. You can also embed the plan and tagged rows in `risk_control.volatility_plan` and `risk_control.scenarios`.

```sh
python -B -X utf8 skill/scripts/scorecard.py settings.json --scenarios scenarios.csv --volatility-plan plan.json --json
```

The scorer rebuilds the plan from its supplied ranges. It rejects changed factors, mismatched identifiers and volatility levels absent from the plan. Matching identifiers establish consistency between files. Retain market data, engine versions, fills and equity histories for independent verification of the reruns.

### Interpret the tested range

Read `mode`, `groups`, `levels` and `range_limit` under `summary.resilience.volatility_schedule`. The minimum, median and maximum factors at each level cover all planned sessions, including warmups and sessions without positions. `active_multiples` lists levels with trades.

In adaptive mode the common upper bound is the **minimum actual factor across all sessions** at the highest level with trades. The example reaches 19× in one session but has a common bound of 5.5×. Fixed mode uses the highest traded multiplier. The fallback is 1 when no volatility run has trades. A comparable `risk_control.current_multiple` of 6 exceeds the example's bound, so `outside_range` and `revalidation_required` become true. Extend the levels and rerun. Without a current reading, `outside_range` stays `null`. The CLI does not monitor live markets, and the bound gives no guarantee of future safety.

## 4. Install the skill and prepare a real review

For Codex, copy the whole [skill/](skill/) directory to `.agents/skills/trading-strategy-scorecard/` in your project. For other agents, use their skill directory and keep the license and subdirectories intact. Repository adapters follow [AGENTS.md](AGENTS.md). The CLI works directly from a checkout. From inside `skill/`, drop the `skill/` prefix from commands and use `../examples/` for root examples.

The [scoring contract](skill/references/scorecard.md) defines fields and scoring curves. The [layer G guide](skill/references/resilience.en.md) covers reruns and capital constraints. Create `settings.json` from the [blank template](skill/templates/metrics-template.json). Enter `null` for unknowns, `false` for failed checks and `true` only for verified passes.

- Confirm `costs_included`, `lookahead_checked`, `has_oos`, `rules_clear`, `params_frozen` and `known_bias`. For `fill_rule` choose `next_open`, `next_bar_open`, `next_close` or `mixed_next_bar`. Document mixed fills in `fill_details`.
- Use `historical` for walk-forward results used in selection, `untouched` for a reserved sample excluded from selection and `forward` for new data after freezing the strategy. Use one currency throughout. Enter 2% as 2 in percentage fields and 0.02 in probability fields.
- For manually supplied DSR, provide the trial count `trials_k` and a matching `trial_sharpes_daily` array. Repeated trials still count toward the search. The PBO calculation removes duplicate return paths separately.

### Raw inputs and reconciliation

| File | UTF-8 columns | What to check |
| --- | --- | --- |
| `equity.csv` | `date,equity` | Initial capital on the preceding day, followed by positive marked equity for each calendar day |
| `trades.csv` | `date,pnl,risk` with optional `regime` | Exit order, net cash P&L and positive initial cash risk |
| `candidates.csv` | `date` plus one column per trial | Decimal daily returns aligned with equity returns, including the target and at least two distinct paths |
| `folds.csv` | `train_end,start,end,is_cagr,oos_cagr` | Training precedes testing, test windows do not overlap, annualized returns are decimals |
| `stress.csv` | `kind,variant,net,pf` | Parameter perturbations and 1.5× and 2× cost reruns with net cash profit and profit factor |
| `scenarios.csv` | Eleven adaptive columns or the [fixed template](skill/templates/scenarios-template.csv) | One row per rerun. Supply `plan.json` for an adaptive batch |

Use `YYYY-MM-DD` dates. The first command illustrates a full review with an assumed zero annual benchmark. Calculated CSV values replace corresponding settings. The second compares two metrics files. Only scored cases with matching profiles receive a difference from the first. Match periods, capital, costs, scoring version and stress method.

```sh
python -B -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --scenarios scenarios.csv --volatility-plan plan.json --json
python -B -X utf8 skill/scripts/scorecard.py baseline.json candidate.json --json
```

[analytics.py](skill/scripts/analytics.py) computes rolling 3, 6, 12 and 24 month returns, profit concentration, Deflated Sharpe Ratio (DSR), probability of backtest overfitting (PBO), walk-forward efficiency (WFE) and resampling with blocks of 1, 5 and 10 trades. Defaults are `--runs 10000 --seed 161`. With trade data, `--maintenance` accepts a positive cash amount below starting capital as a fixed resampling threshold.

[scorecard.py](skill/scripts/scorecard.py) combines the evidence. Read `diagnostics.unreconciled_pnl` before `summary`. Keep the entire report because `metrics` alone omits reconciliation evidence. For intraday marking, use the same frequency across the baseline and scenarios. Recalculate maximum drawdown, underwater duration, Calmar and cash drawdown relative to starting capital together.

## 5. Seven scoring layers and capital constraints

The [scoring model](skill/scripts/model.py) combines layers A through G using the [scoring curves](skill/scripts/anchors.py). Execution is already included in the total. Coverage is reported separately.

| Layer | Max | Components in scoring order |
| --- | ---: | --- |
| A · Profitability | 12 | Annual excess return 5, net expectancy in risk units 4, profit factor 3 |
| B · Drawdown and losses | 20 | Maximum drawdown 8, underwater duration 4, worst month 4, longest losing streak 4 |
| C · Risk-adjusted returns | 10 | Sharpe 4, Sortino 3, Calmar 3 |
| D · Statistical quality | 13 | Trade count 2, DSR 3, SQN 2, removal of the three largest winners 3, PBO 3 |
| E · Robustness | 20 | Positive walk-forward windows 4, WFE 3, parameters 4, costs 3, regimes 3, resampling 3 |
| F · Execution | 10 | Seven profile-specific checks weighted 2, 2, 2, 1, 1, 1, 1 |
| G · Capital risk and stress | 15 | Initial risk 4, volatility 3, reverse stress 3, gaps and execution 3, risk drift 2 |

### How layer F tests execution

Choose a `profile` and supply its keys in `execution`. The table shows the first five checks. All profiles end with F6 `native` for platform reconciliation and F7 `paper` for paper trading.

| Profile | F1 | F2 | F3 | F4 | F5 |
| --- | --- | --- | --- | --- | --- |
| `generic` | `capital` | `gap` | `delay` | `liquidity` | `data_gap` |
| `stocks` | `cash_limit` | `corporate_actions` | `delay` | `liquidity` | `survivorship` |
| `txf` | `margin` | `overnight_gap` | `delay` | `rollover` | `data_gap` |
| `crypto_spot` | `cash_limit` | `flash_crash` | `delay` | `liquidity` | `exchange_outage` |
| `crypto_perp` | `liquidation` | `funding` | `delay` | `liquidity` | `exchange_outage` |
| `intraday` | `margin` | `session_close` | `delay` | `liquidity` | `data_gap` |
| `portfolio` | `shared_capital` | `joint_drawdown` | `delay` | `correlation` | `data_gap` |

The [margin screen](skill/scripts/margin.py) is required for `txf`, `intraday` and `crypto_perp`. This fragment of `risk_control` comes from the synthetic example. Rates are illustrative. Supply paired `entry_leverage` and `holding_leverage` for every volatility scenario as well.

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

Multiply the peak pre-entry ratio of notional exposure to equity by the initial rate. Use peak marked leverage while holding for the maintenance rate. Either projected requirement above 100% of equity zeros F1 and caps the grade at C. Compare `declared_capital_check` with `effective_capital_check` in `summary.resilience.margin_stress`. Passing the screen still requires underlying F1 evidence. An engine-confirmed shortfall calls for `capital_shortfall=true` and vetoes scoring. Simulate rejected orders, margin calls, liquidations and replacement fills in the engine separately.

### How layer G awards points

[Capital risk and reverse stress](skill/scripts/resilience.py) use **stress levels** for checkpoints and report actual factors separately. The rules below apply to both adaptive and fixed runs.

| Level | 1.5 | 2 | 3 | 5 | 10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| G2 points at this level | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 |
| G3 both drawdowns must remain below this threshold through the level | 10% | 20% | 30% | 30% | 30% |
| G3 points at this level | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 |

- **G1 initial risk** requires a predeclared budget, baseline P95 and maximum initial risk. A budget breach zeros G1. Award one point each for a verified limit, P95 ≤2%, overall maximum initial risk ≤3% and budget ≤3%.
- **G2 volatility** checks each core run for positive net, at least 20% of baseline trades and maximum initial risk within the smaller of 3% of starting capital and the declared budget. Without a budget, the 3% check still runs and the missing declaration stays visible.
- **G3 reverse stress** starts at baseline. Every active volatility observation through the checkpoint must remain below its threshold. Equality counts as a hit, including at extra levels. Missing cash drawdown or fewer than 20% of baseline trades at a required level blocks the affected credit.
- **G4 gaps and execution** awards 1.5 points per category. Each needs at least one test at 2× or above. All runs in that category need positive net, at least 20% of baseline trades and peak drawdown ≤25%.
- **G5 risk drift** compares median initial risk in the last third of trades with the first third. A ratio ≤1.5 earns 2 points, above 1.5 through 2 earns 1, and above 2 or unknown earns zero.

### Read the first crossings

Let C be opening capital, E current equity and H the running equity high starting at C. For 100 → 80 → 200 → 170, `max(100 × (H−E)/H)` reaches 20% on the first decline. The value of `max(100 × (H−E)/C)` reaches 30% on the second. Compute these maxima independently.

`summary.resilience.first_hit_multiple` records crossings relative to peak equity. `first_capital_hit_multiple` records crossings relative to opening capital. A value of 1 means the baseline already reached the threshold. A `null` means no crossing was observed at the tested points. Check `missing`, `inactive`, `low_participation` and `missing_capital_multiples` alongside it.

## 6. Interpret the score, grade and readiness decision

| Raw grade | A+ | A | B+ | B | C+ | C | D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Minimum score | 93 | 85 | 78 | 70 | 62 | 55 | 0 |

The numeric total determines `raw_grade`. The strictest applicable ceiling determines `quality_grade` without changing the total. Peak initial risk spans baseline and all scenarios. Each volatility observation uses the larger of its two drawdown measures.

| Ceiling | Conditions that can trigger it |
| --- | --- |
| B+ | Historical validation only, missing DSR or PBO, incomplete stress or margin evidence, unverified risk limit, G below 12/15 or peak initial risk >3% |
| B | Unfrozen parameters, fewer than 100 trades, PBO ≥50%, initial risk over budget or >5%, volatility drawdown >25% or a current ratio above `range_limit` |
| C | Failed capital check, projected margin above equity, simulated ruin rate ≥5%, initial risk >10% or volatility drawdown >40% |
| D | Initial risk >20% or volatility drawdown >60% |

**Confidence measures coverage.** Statistics and robustness contribute 30 points, 19 items in G contribute 10, execution contributes 20, freezing parameters contributes 10, sample size contributes 10 and validation type contributes up to 20. Observed failures also count as evidence. Coverage cannot predict the probability of future profits.

A confirmed funding shortfall or a scenario peak drawdown of 100% triggers an immediate **scoring veto**. Other vetoes include omitted costs, a failed look-ahead check, no out-of-sample validation, unclear rules, known bias, same-close fills, `validation=none`, less than one year, fewer than 30 trades, nonpositive net expectancy, profit factor below 1.1 or baseline drawdown above 50%.

| Exit | Status | Meaning |
| --- | --- | --- |
| 0 | `scored` | Read the numeric result and decision. Success only confirms the calculation. |
| 1 | `incomplete` or `veto` | No numeric result. Inspect `missing` or `veto`. |
| 2 | `invalid` | Correct types, duplicate keys, units or contradictory evidence. JSON errors go to stderr. |

- `not_ready` indicates a veto or a failed execution check. Address the failure before retesting.
- `insufficient_evidence` calls for more evidence, resolution of warnings or grade limits, or forward validation.
- `manual_review` requires forward evidence, complete execution checks and no unresolved issues. It allows human review. The tool never approves live trading.

## 7. Migrate fixed results and verify your installation

When original market data is unavailable, retain fixed evidence and mark adaptive reruns as unverified. **Never attach an identifier to old results to represent a new replay.** Fixed imports omit `plan_id` and `--volatility-plan` and report `mode=fixed`. Here is the fixed 10× record from the standard example.

```csv
kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage
volatility,10,28,900,35,2,false,29,12,13.2
```

Coming from 3.1 or earlier, add levels 5 and 10, then supply the required leverage, margin and drawdown fields for baseline and each volatility scenario. Seven- and eight-column CSVs still load, with missing evidence affecting credit. Keep the original version for historical reproduction. Use the following controls to check fixed imports.

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/volatility-stress.csv --json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/margin-stress.csv --json
```

| Synthetic input | F / 10 | G / 15 | Score and grade | What changed |
| --- | ---: | ---: | --- | --- |
| [Standard](skill/templates/scenarios-example.csv) | 6 | 13.8 | 63.8/100 · C+ | Baseline drawdowns already exceed 10% and 20%. The three 30% checks pass. |
| [Risk breach at 2×](examples/volatility-stress.csv) | 6 | 7.4 | 57.4/100 · C | Initial risk reaches 2.1% against a 2% budget. Capital drawdown reaches 30%. |
| [Margin pressure at 10×](examples/margin-stress.csv) | 4 | 13.8 | 61.8/100 · C | Entry leverage reaches 22×. At the illustrative 5% rate, initial margin consumes 110% of equity. |

Both controls have positive net returns. In the second row a budget breach costs 4 points in G1 and 0.6 in G2. The cash drawdown threshold costs another 1.8 in G3. The third row loses 2 in F1. All three retain 76.0/100 coverage.

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

The [repository tests](tests/) check bilingual commands, examples, scoring tables and references. The [skill tests](skill/tests/) cover isolated histories, factor bounds, identifiers, compatibility and margin boundaries. To [report an issue](https://github.com/HsinPu/trading-strategy-scorecard/issues), include the Python version, command and minimal synthetic inputs. Keep account data private.

## 8. References and licensing

The 16 publications below and the [source index](docs/README.md) provide background on performance measures, statistical methods and backtest interpretation. The session formula, 5/60 windows, clamps, scoring weights, grade limits and example rates are project choices without cross-market calibration.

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
