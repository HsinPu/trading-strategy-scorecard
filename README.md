English | [繁體中文](README.zh-TW.md)

# Trading Strategy Scorecard

**A universal 0–100 evaluation rubric for trading strategies: 7 veto gates + a five-layer scoring system.** Any strategy — trend-following, grid, arbitrage, AI, buy-and-hold — can be scored, ranked and graded on the same sheet.

This repo doubles as a [Hermes Agent](https://github.com/NousResearch/hermes-agent) skill: `SKILL.md` lives at the root — clone it into your skills directory and it works.

## Repository layout

- `README.md` — English README (this file)
- `README.zh-TW.md` — Traditional Chinese README
- `SKILL.md` — Hermes Agent skill entry point
- `AGENTS.md` — usage instructions for Codex (OpenAI Codex CLI) and other agents
- `references/scorecard.md` — full scoring rules, thresholds, formulas and sources (written in Traditional Chinese)
- `scripts/scorecard.py` — JSON in → per-item scores, total and grade out (stdlib Python, no dependencies)
- `templates/metrics-template.json` — blank input fields
- `templates/metrics-example.json` — worked example (65 pts, grade C)
- `examples/example-metrics.json` — copy of the example
- `LICENSE` — MIT

## Scoring architecture (0–100)

| Layer | Max | Contents |
|---|---|---|
| A Profitability | 20 | Excess annualized return 10, Expectancy 5, Profit Factor 5 |
| B Risk control | 25 | MaxDD 10, drawdown duration 5, worst month 5, max losing streak 5 |
| C Risk-adjusted efficiency | 20 | Sharpe 8, Sortino 6, Calmar 6 |
| D Statistical quality | 15 | Trade count 6, statistical significance 5, outlier dependence 4 |
| E Robustness | 20 | Out-of-sample 6, parameter sensitivity 5, cost stress 4, regimes 3, Monte Carlo 2 |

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
Strategy: 4H breakout demo (65 pts, grade C)
...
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

See `templates/metrics-template.json`. Key fields: `excess_return_pp` (excess annualized return, percentage points), `expectancy_r` (expectancy per trade, in R), `profit_factor`, `max_drawdown_pct`, `drawdown_duration_months`, `worst_month_pct`, `max_losing_streak`, `sharpe`, `sortino`, `calmar`, `trades`, `t_stat`, `robust_without_top3` (yes / partial / no), `has_oos`, `walk_forward_positive_ratio` (0–1), `param_sensitivity` (low / medium / high), `cost_stress` (2x / 1.5x / none), `regimes` (all / some / none), `monte_carlo` (pass / weak / none), `rules_clear`, `known_bias`.

## Sources

Metric definitions and common thresholds are taken from public sources:

- Stratifyre — [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/)
- CME Group — [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html)
- TraderEdge — [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy)
- BlockWest — [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained/)
- QuantPower — [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics)
- Wikipedia — [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio)
- ml4trading — [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/)
- Investopedia — [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp)

Weights, score bands, veto gates and grade lines are original to this project (v1.0) and are not copied from any single source.

## Disclaimer

For education and research only. Not investment advice. Backtest performance does not guarantee future returns.

## License

MIT © 2026 HsinPu
