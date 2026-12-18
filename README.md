# Trading Strategy Scorecard

English · [繁體中文](README.zh-TW.md)

**v2.1.0** evaluates backtests locally with Python 3.10+ and the standard library. It reports strategy quality, evidence coverage, grade limits and execution readiness. No API key, broker connection or order submission.

## Quick start

```sh
git clone https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

The synthetic example scores **60.4/100 (C)** for quality and **75.3/100** for evidence coverage. The delay check failed. Coverage includes completed checks even when they fail. It does not estimate the probability of profit.

Copy the [blank template](skill/templates/metrics-template.json) to `settings.json`. Confirm fees and slippage, fill rules, parameter freezing, look-ahead checks and out-of-sample evidence. Leave unknowns as `null`. See the [rules, formulas and sources](skill/references/scorecard.md) and [skill instructions](skill/SKILL.md).

## Final assessment

Each scored strategy ends with its **overall score out of 100**, strategy quality grade (final and raw), evidence coverage out of 100, execution points out of 10, checks passed out of seven, blockers and a live trading assessment. The overall score sums layers A–F. Execution already counts in F. Coverage stays separate. v2.1.0 keeps the v2.0 weights and grade limits.

| `summary.live_decision` | When it applies | Next step |
| --- | --- | --- |
| `not_ready` | Audit veto or any failed execution check, even with a high score | Resolve the failures and retest before considering live use |
| `insufficient_evidence` | Invalid or incomplete input, or a scored run with missing evidence, warnings, a grade cap or no forward validation | Defer live use and address the outstanding issues |
| `manual_review` | Forward validation with all checks complete and no unresolved issues | Review quality, risk and operating constraints manually. The tool never authorizes trading |

For the example above, the final assessment is **60.4/100 · C · coverage 75.3/100 · execution 6/10 (4/7 passed) · not ready**. The delay check failed. Native platform reconciliation and paper trading evidence are missing.

Text reports close with this assessment for each strategy. JSON adds `summary` and retains the original fields. Check `failed`, `missing`, `caps` and `notes` for details. Invalid, incomplete and vetoed inputs receive no numeric score. Exit code 0 only means scoring succeeded.

## Run a full review and compare versions

```sh
python -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --json
python -X utf8 skill/scripts/scorecard.py baseline.json candidate.json
```

The first command uses a zero-return benchmark. CSV mode requires `--equity` and `--benchmark-pp`. Other CSVs are optional. Calculated values replace their matching JSON fields. Dates use `YYYY-MM-DD`. The [tests](tests/test_scorecard.py) generate examples of all five inputs.

| File | Required columns | Units and order |
| --- | --- | --- |
| `equity.csv` | `date,equity` | Opening capital on the preceding day, then daily equity for every calendar day |
| `trades.csv` | `date,pnl,risk` | Exit date, net cash P&L and initial cash risk. Optional market label `regime` |
| `candidates.csv` | `date` + one column per trial | Decimal daily returns including the target, aligned with equity returns |
| `folds.csv` | `train_end,start,end,is_cagr,oos_cagr` | Chronological non-overlapping test windows and decimal annualized returns |
| `stress.csv` | `kind,variant,net,pf` | Parameter and cost reruns from the original engine, net cash P&L and profit factor |

With the relevant inputs, JSON output includes rolling 3/6/12/24-month results, profit concentration, bootstrap results for 1/5/10-trade blocks, DSR, PBO across four CSCV partitions and WFE. With `--trades`, use `--maintenance` for a fixed maintenance amount above zero and below opening capital. Daily marks miss intraday drawdowns. Closed trades alone cannot reproduce new fills.

The second command compares one metrics JSON per strategy. Match the period, capital, costs and profile. For a saved JSON report, extract the `metrics` object first.

## Scoring and grade limits

Choose a `profile` for the execution checklist. Options are general (`generic`), stocks (`stocks`), Taiwan index futures (`txf`), spot crypto (`crypto_spot`), perpetual contracts (`crypto_perp`), intraday (`intraday`) and portfolio (`portfolio`).

| Quality layer | Points |
| --- | ---: |
| A · Profitability | 15 |
| B · Drawdown and losses | 25 |
| C · Risk-adjusted efficiency | 15 |
| D · Statistical quality | 15 |
| E · Robustness | 20 |
| F · Execution evidence | 10 |

| Raw grade | A+ | A | B+ | B | C+ | C | D |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Minimum score | 93 | 85 | 78 | 70 | 62 | 55 | 0 |

The strictest applicable cap limits the final grade without changing the score. Weights and caps are research defaults without cross-market calibration.

| Maximum grade | Any one condition triggers the cap |
| --- | --- |
| B+ | Historical validation only, missing DSR or missing PBO |
| B | Parameters not frozen, fewer than 100 trades or PBO ≥ 50% |
| C | Failed capital check or simulated ruin rate ≥ 5% |

## Migrating from v1.6

- Rebuild inputs with the new template. Set `profile`, `validation` and the applicable `execution` checks. Replace Monte Carlo and parameter sensitivity labels with numeric evidence. A supplied DSR requires `trials_k` and a matching `trial_sharpes_daily` array.
- Use JSON booleans and finite numbers. For 18%, enter `0.18` in probability fields and `18` in percentage fields. Missing core risk inputs prevent scoring. Do not compare v1 and v2 totals directly.
- Exit codes are `0` for scored, `1` for incomplete or vetoed, and `2` for invalid input.

## Install and test

Copy the entire [skill directory](skill) as `trading-strategy-scorecard/` in your agent’s skills directory. For project-local Codex use `.agents/skills/`. Repository adapters follow [AGENTS.md](AGENTS.md). Include the [MIT license](LICENSE) when redistributing.

Run the tests from the repository root.

```sh
python -B -X utf8 -m unittest discover -s tests -v
```

Report issues with synthetic inputs and the Python version. Never post account data. For research only.
