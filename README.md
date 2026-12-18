# Trading Strategy Scorecard

English · [繁體中文](README.zh-TW.md)

**v2.0.0** evaluates backtests locally using Python 3.10+ and the standard library. Get a quality score, an evidence coverage score, a capped grade and an execution checklist. No brokerage connection or order submission.

## Quick start

```sh
git clone https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

The synthetic demo scores **60.4/100 (C)** with **75.3/100** evidence coverage and a failed delay check. Copy the [blank template](skill/templates/metrics-template.json) for your data. Leave unknown values null. See the [input contract, formulas and sources](skill/references/scorecard.md) and [skill instructions](skill/SKILL.md).

## Run a full review

```sh
python -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --json
python -X utf8 skill/scripts/scorecard.py baseline.json candidate.json
```

Use your confirmed audit fields, profile and validation type in settings.json. The example assumes a zero-return benchmark. Each optional CSV replaces its derived fields. Use a separate input for every strategy. Compare matching periods, capital and costs. For reproducible examples of all inputs see [tests](tests/test_scorecard.py).

| Input | Columns and units |
| --- | --- |
| Equity | date,equity • opening capital then consecutive daily marks |
| Trades | date,pnl,risk • net cash profit and initial cash risk, optional regime |
| Candidates | date plus one decimal daily return column per trial, including the target |
| Folds | train_end,start,end,is_cagr,oos_cagr • chronological windows, decimal annual returns |
| Stress | kind,variant,net,pf • parameter and cost reruns from your own engine |

The JSON report includes rolling 3/6/12/24-month results, concentration, three block lengths for bootstrap risk, DSR, four CSCV partitions for PBO, and WFE when the relevant inputs are available. Set a fixed maintenance amount with `--maintenance` if appropriate. Daily marks cannot establish intraday drawdown. Closed trades alone cannot reproduce new fills.

## Scoring and migration

| Quality layer | Points |
| --- | ---: |
| Profitability | 15 |
| Drawdown and losses | 25 |
| Risk-adjusted efficiency | 15 |
| Statistical quality | 15 |
| Robustness | 20 |
| Execution evidence | 10 |

Raw grades start at 93 (A+), 85 (A), 78 (B+), 70 (B), 62 (C+) and 55 (C). Lower totals receive D. Historical selection, missing evidence, high PBO or capital risk can cap the grade. Confidence measures coverage, including completed checks that failed. It is never a probability of profit. The weights are research defaults without cross-market calibration.

**Breaking changes from v1.6.** Rebuild inputs using the new template. Add profile and validation. Replace categorical Monte Carlo and sensitivity labels with numeric evidence. DSR requires a matching trial count and daily Sharpe array. Missing core risk metrics block scoring. JSON booleans and finite numbers are mandatory where specified. Probability fields use 0–1, percent fields use 0–100 units. Do not directly compare v1 and v2 totals. Exit codes are 0 for scored, 1 for incomplete or vetoed and 2 for invalid input.

## Install and test

Copy the entire `skill/` directory as `trading-strategy-scorecard/` in your agent's skills directory (project Codex uses `.agents/skills/`). Include [LICENSE](LICENSE) when redistributing. Repository adapters use [AGENTS.md](AGENTS.md).

Run `python -B -X utf8 -m unittest discover -s tests -v` from the repo root. Please report issues with synthetic inputs and the Python version. Never post account data. [MIT](LICENSE). For research only.
