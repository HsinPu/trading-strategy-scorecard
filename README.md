English | [繁體中文](README.zh-TW.md)

# Trading Strategy Scorecard

**A universal 0–100 evaluation rubric for trading strategies: 7 veto gates + a five-layer scoring system (v1.1).** Any strategy — trend-following, grid, arbitrage, AI, buy-and-hold — can be scored, ranked and graded on the same sheet.

This repo doubles as a [Hermes Agent](https://github.com/NousResearch/hermes-agent) skill: `SKILL.md` lives at the root — clone it into your skills directory and it works.

## Repository layout

- `README.md` — English README (this file)
- `README.zh-TW.md` — Traditional Chinese README
- `SKILL.md` — Hermes Agent skill entry point
- `AGENTS.md` — usage instructions for Codex (OpenAI Codex CLI) and other agents
- `references/scorecard.md` — full scoring rules, thresholds, formulas and sources (written in Traditional Chinese)
- `scripts/scorecard.py` — JSON in → per-item scores, layer subtotals, total and grade out (stdlib Python, no dependencies)
- `templates/metrics-template.json` — blank input fields
- `templates/metrics-example.json` — worked example (65 pts, grade C)
- `examples/example-metrics.json` — copy of the example
- `LICENSE` — MIT

## Scoring architecture (v1.1, 0–100)

| Layer | Max | Contents |
|---|---|---|
| A Profitability | 18 | Excess annualized return 9, Expectancy 5, Profit Factor 4 |
| B Risk control | 24 | MaxDD 9, drawdown duration 5, worst month 5, max losing streak 5 |
| C Risk-adjusted efficiency | 18 | Sharpe 7, Sortino 6, Calmar 5 |
| D Statistical quality | 20 | Trade count 5, Deflated Sharpe Ratio 5, SQN 4, outlier dependence 4, PBO 2 |
| E Robustness | 20 | Out-of-sample 5, Walk-Forward Efficiency 3, parameter sensitivity 4, cost stress 3, regimes 3, Monte Carlo 2 |

Full thresholds for every item → [`references/scorecard.md`](references/scorecard.md) (Chinese).

### Grades

| Total | Grade | Meaning |
|---|---|---|
| 85–100 | A | Live-tradeable with real money (small size to start) |
| 70–84 | B | Live-tradeable; halve position size and watch |
| 55–69 | C | Paper trading only |
| <55 | D | Reject |

### Veto gates (any trigger → not scored)

- Expectancy ≤ 0 (after costs)
- Profit Factor < 1.1
- Fewer than 30 trades (or backtest < 1 year) → send back for more data
- No out-of-sample / walk-forward validation → send back
- MaxDD > 50%
- Rules unclear, or parameters tweaked until the curve looked good
- Uncorrected bias (look-ahead / survivorship, etc.)

## Usage

```bash
python scripts/scorecard.py templates/metrics-example.json
```

Output:

```
Strategy: 4H breakout demo v1.1 (65 pts, grade C)
...
---
A layer: 11/18
B layer: 13/24
C layer: 12/18
D layer: 12/20
E layer: 17/20
Total: 65/100  Grade: C
```

### As a Hermes Agent skill

```bash
git clone https://github.com/HsinPu/trading-strategy-scorecard.git ~/.hermes/skills/trading/trading-strategy-scorecard
```

Windows path: `%LOCALAPPDATA%\hermes\skills\trading\trading-strategy-scorecard`

Then just say "use trading-strategy-scorecard to evaluate this backtest".

## For Codex (OpenAI Codex CLI)

- `AGENTS.md` at the repo root — the Codex CLI reads it automatically when working in this repo.
- One-liner example (run inside the repo):

```bash
codex exec "Follow AGENTS.md: run scripts/scorecard.py on templates/metrics-example.json and report the total score, grade and weakest item"
```

- Alternatively, copy `AGENTS.md` into your project or `~/.codex/AGENTS.md`, keeping the relative path `scripts/scorecard.py`.
- Hermes reads `SKILL.md`; Codex (and other agents) read `AGENTS.md`.

## Input fields

See `templates/metrics-template.json`. Key fields: `backtest_years` (backtest length in years; <1 = veto), `excess_return_pp` (excess annualized return, percentage points), `expectancy_r` (expectancy per trade, in R), `profit_factor`, `max_drawdown_pct`, `drawdown_duration_months`, `worst_month_pct`, `max_losing_streak`, `sharpe`, `sortino`, `calmar`, `trades`, `t_stat` (legacy; not scored in v1.1), `trials_k` (number of strategy variants tried — used for DSR), `dsr` (Deflated Sharpe Ratio, 0–1), `sqn` (System Quality Number), `pbo` (Probability of Backtest Overfitting, 0–1), `robust_without_top3` (yes / partial / no), `has_oos`, `walk_forward_positive_ratio` (0–1), `wfe` (Walk-Forward Efficiency, 0–1), `param_sensitivity` (low / medium / high), `cost_stress` (2x / 1.5x / none), `regimes` (all / some / none), `monte_carlo` (pass / weak / none), `rules_clear`, `known_bias`, plus informational `turnover_pm` and `capacity_usdt` (not scored).

## What changed in v1.1

- Weights rebalanced: A 20→18, B 25→24, C 20→18, D 15→20 (E unchanged at 20).
- D2: the t-statistic proxy was replaced by the **Deflated Sharpe Ratio** (DSR ≥ 0.95 earns 5 pts; requires `trials_k`).
- New scored items: **SQN** (4 pts), **PBO** (2 pts), **WFE** (3 pts).
- New fields: `backtest_years`, `trials_k`, `dsr`, `sqn`, `pbo`, `wfe`; informational `turnover_pm`, `capacity_usdt`.
- New veto gate: `backtest_years` < 1.
- `t_stat` kept for the record only, no longer scored.

## Sources

Metric definitions and common thresholds are taken from public sources:

- Stratifyre — [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/)
- CME Group — [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html)
- TraderEdge — [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy)
- TraderEdge — [What Is EdgeScore?](https://traderedge.app/blog/what-is-edgescore)
- StrategyQuant — [Ranking (Fitness)](https://strategyquant.com/doc-new/ranking/)
- QuantMonitor — [System Quality Number (SQN)](https://quantmonitor.net/system-quality-number-sqn/)
- Quant Memo — [Walk-Forward Efficiency Ratio](https://quantmemo.com/concepts/walk-forward-efficiency-ratio)
- Portfolio Lab — [Deflated Sharpe ratio](https://portfolio-lab.net/knowledge/deflated-sharpe-ratio)
- Bailey et al. — [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf)
- Harvey & Liu — [Evaluating Trading Strategies](https://www.stat.berkeley.edu/~aldous/157/Papers/harvey.pdf)
- BlockWest — [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained/)
- QuantPower — [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics)
- Wikipedia — [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio)
- ml4trading — [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/)
- Investopedia — [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp)

Weights, score bands, veto gates and grade lines are original to this project (v1.1) and are not copied from any single source.

## Disclaimer

For education and research only. Not investment advice. Backtest performance does not guarantee future returns.

## License

MIT © 2026 HsinPu
