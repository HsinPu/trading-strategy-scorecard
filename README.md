English | [繁體中文](README.zh-TW.md)

# Trading Strategy Scorecard

**A universal 0–100 evaluation rubric for trading strategies: 7 veto gates + a five-layer scoring system (v1.3).** Any strategy — trend-following, grid, arbitrage, AI, buy-and-hold — can be scored, ranked and graded on the same sheet. v1.2 scores numeric items continuously (piecewise-linear interpolation between anchor points, 1 decimal) and adds sub-grades (A+ … D); v1.3 adds the GIGO input-integrity gate (costs included, next-bar fills, look-ahead checked) and arithmetic consistency checks.

This repo doubles as a [Hermes Agent](https://github.com/NousResearch/hermes-agent) skill: `SKILL.md` lives at the root — clone it into your skills directory and it works.

## Repository layout

- `skill/` — the actual Hermes Agent skill (copy this folder to install)
  - `skill/SKILL.md` — skill entry point
  - `skill/references/scorecard.md` — full scoring rules, anchor tables, formulas and sources (Traditional Chinese)
  - `skill/scripts/scorecard.py` — JSON in → per-item scores (1-decimal), layer subtotals, total and grade out; includes the v1.3 GIGO input-integrity gate (stdlib Python, no dependencies)
  - `skill/templates/metrics-template.json` — blank input fields
  - `skill/templates/metrics-example.json` — worked example (60.4 pts, grade C)
- `README.md` — English README (this file)
- `README.zh-TW.md` — Traditional Chinese README
- `AGENTS.md` — instructions for AI agents working on this repo
- `CLAUDE.md` — Claude Code adapter (`@AGENTS.md` import)
- `GEMINI.md` — Gemini CLI adapter (`@./AGENTS.md` import)
- `.github/copilot-instructions.md` — GitHub Copilot adapter
- `.cursor/rules/scorecard.mdc` — Cursor rule
- `.aider.conf.yml` — Aider config (`read: AGENTS.md`)
- `examples/example-metrics.json` — sample input JSON
- `LICENSE` — MIT

## Scoring architecture (v1.2, 0–100)

| Layer | Max | Contents |
|---|---|---|
| A Profitability | 18 | Excess annualized return 9, Expectancy 5, Profit Factor 4 |
| B Risk control | 24 | MaxDD 9, drawdown duration 5, worst month 5, max losing streak 5 |
| C Risk-adjusted efficiency | 18 | Sharpe 7, Sortino 6, Calmar 5 |
| D Statistical quality | 20 | Trade count 5, Deflated Sharpe Ratio 5, SQN 4, outlier dependence 4, PBO 2 |
| E Robustness | 20 | Out-of-sample 5, Walk-Forward Efficiency 3, parameter sensitivity 4, cost stress 3, regimes 3, Monte Carlo 2 |

Numeric items are scored by linear interpolation between anchor points (clamped to 0 and the item's max, rounded to 1 decimal); categorical items use fixed levels. Full anchor tables → [`references/scorecard.md`](references/scorecard.md) (Chinese).

### Grades

| Total | Grade | Meaning |
|---|---|---|
| 93–100 | A+ | Live-tradeable with real money (small size to start) |
| 85–92.9 | A | Live-tradeable with real money (small size to start) |
| 78–84.9 | B+ | Live-tradeable; halve position size and watch |
| 70–77.9 | B | Live-tradeable; halve position size and watch |
| 62–69.9 | C+ | Paper trading only |
| 55–61.9 | C | Paper trading only |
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
python skill/scripts/scorecard.py skill/templates/metrics-example.json
```

Output:

```
Strategy: 4H breakout demo v1.3 (60.4 pts, grade C)
稽核: PASS（含成本、下一根成交、look-ahead 已檢查）
...
---
A layer: 9.5/18
B layer: 14.4/24
C layer: 9.9/18
D layer: 11.7/20
E layer: 14.9/20
Total: 60.4/100  Grade: C
```

### As a Hermes Agent skill

```bash
git clone https://github.com/HsinPu/trading-strategy-scorecard.git
cp -r trading-strategy-scorecard/skill ~/.hermes/skills/trading/trading-strategy-scorecard
```

Windows: copy the repo's `skill` folder to `%LOCALAPPDATA%\hermes\skills\trading\trading-strategy-scorecard`.

Then just say "use trading-strategy-scorecard to evaluate this backtest".

## For Codex (OpenAI Codex CLI)

- `AGENTS.md` at the repo root — the Codex CLI reads it automatically when working in this repo.
- One-liner example (run inside the repo):

```bash
codex exec "Follow AGENTS.md: run skill/scripts/scorecard.py on skill/templates/metrics-example.json and report the total score, grade and weakest item"
```

- Alternatively, copy `AGENTS.md` into your project or `~/.codex/AGENTS.md`, keeping the relative path `scripts/scorecard.py`.
- Hermes reads `SKILL.md`; Codex (and other agents) read `AGENTS.md`.

## For other AI agents

`AGENTS.md` is the single source of instructions; most current coding agents read it natively. For the rest, small adapter files are included:

| Agent | How it loads instructions | Included here |
|---|---|---|
| OpenAI Codex | `AGENTS.md` (native) | `AGENTS.md` |
| Claude Code | reads `AGENTS.md` only when no `CLAUDE.md` exists — the included `CLAUDE.md` imports it | `CLAUDE.md` (`@AGENTS.md`) |
| GitHub Copilot (coding agent / VS Code) | `AGENTS.md`; VS Code also loads `.github/copilot-instructions.md` (enable `chat.useAgentsMdFile` for AGENTS.md) | `.github/copilot-instructions.md` |
| Cursor | `AGENTS.md` + `.cursor/rules/*.mdc` | `.cursor/rules/scorecard.mdc` |
| Gemini CLI | `GEMINI.md` (or add `AGENTS.md` to `context.fileName` in settings) | `GEMINI.md` (`@./AGENTS.md`) |
| Windsurf | `AGENTS.md` (native) / `.windsurf/rules/*.md` | — |
| Cline / Roo Code | `AGENTS.md` (native) / `.clinerules/`, `.roo/rules/` | — |
| OpenCode | `AGENTS.md` (native) | — |
| Antigravity | `AGENTS.md` (native) | — |
| Aider | `--read AGENTS.md` | `.aider.conf.yml` (`read: AGENTS.md`) |

One-liners:

```bash
claude "Follow AGENTS.md: run skill/scripts/scorecard.py on skill/templates/metrics-example.json and report total, grade, weakest item"
gemini -p "Follow AGENTS.md: run skill/scripts/scorecard.py on skill/templates/metrics-example.json and report total, grade, weakest item"
aider --read AGENTS.md        # or rely on .aider.conf.yml
```

For Copilot, Cursor, Windsurf, Cline, OpenCode and Antigravity, just open the repo and ask: "Follow AGENTS.md and score skill/templates/metrics-example.json".

Popularity reference (Dec 2026): the Stack Overflow 2026 developer survey lists Claude Code (66%) and GitHub Copilot (59%) as the most-used AI coding agents, with Cursor, Codex CLI, Gemini CLI, Windsurf and Cline also widely used.

## Input fields

See `skill/templates/metrics-template.json`. Input-integrity (GIGO) fields: `costs_included` (must be true, else veto), `roundtrip_cost_pct` (round-trip cost %, informational), `fill_rule` (next_open / next_close; same_close = look-ahead veto), `lookahead_checked` (must be true), `params_frozen` (false = warning note). Key fields: `backtest_years` (backtest length in years; <1 = veto), `excess_return_pp` (excess annualized return, percentage points), `expectancy_r` (expectancy per trade, in R), `profit_factor`, `max_drawdown_pct`, `drawdown_duration_months`, `worst_month_pct`, `max_losing_streak`, `sharpe`, `sortino`, `calmar`, `trades`, `t_stat` (legacy; not scored since v1.1), `trials_k` (number of strategy variants tried — used for DSR), `dsr` (Deflated Sharpe Ratio, 0–1), `sqn` (System Quality Number), `pbo` (Probability of Backtest Overfitting, 0–1), `robust_without_top3` (yes / partial / no), `has_oos`, `walk_forward_positive_ratio` (0–1), `wfe` (Walk-Forward Efficiency, 0–1), `param_sensitivity` (low / medium / high — or a number: % performance change under a ±20% parameter shift), `cost_stress` (2x / 1.5x / none), `regimes` (all / some / none), `monte_carlo` (pass / weak / none), `rules_clear`, `known_bias`, plus informational `turnover_pm` and `capacity_usdt` (not scored).

## What changed in v1.5

- Repo restructured: the actual skill now lives in `skill/` (`SKILL.md`, `references/`, `scripts/`, `templates/`); the repo root keeps docs (`README*`, `AGENTS.md`, agent adapters), `examples/` and `LICENSE`.
- Install = copy the `skill/` folder to `~/.hermes/skills/trading/trading-strategy-scorecard`.
- Root-level commands in the docs now use `skill/...` paths.
- Scoring logic, weights and anchors unchanged.

## What changed in v1.4

- Added usage instructions for other common AI agents (Claude Code, GitHub Copilot, Cursor, Gemini CLI, Windsurf, Cline/Roo Code, OpenCode, Antigravity, Aider).
- Added tiny adapter files so they pick up `AGENTS.md` automatically: `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.cursor/rules/scorecard.mdc`, `.aider.conf.yml`.
- Scoring, weights, anchors and grades unchanged.

## What changed in v1.3

- New GIGO input-integrity gate: `costs_included`, `fill_rule` (must be next_open / next_close; same_close counts as look-ahead) and `lookahead_checked` — if missing or failed → veto, no score.
- New fields: `roundtrip_cost_pct` (informational) and `params_frozen` (false → warning note).
- New arithmetic consistency notes: `t_stat` vs |Sharpe|×√years, Sortino ≥ Sharpe, MaxDD ≥ |worst month|.
- Output prints an `稽核: PASS` (audit passed) line when the gate passes.
- Scores, weights and grades unchanged (example stays 60.4, grade C).

## What changed in v1.2

- Numeric items now use continuous piecewise-linear interpolation between anchor points (1-decimal scores) instead of integer bands.
- Sub-grades added: A+ / A / B+ / B / C+ / C / D (cutoffs 93 / 85 / 78 / 70 / 62 / 55).
- `param_sensitivity` now also accepts a number: % performance change under a ±20% parameter shift (0→4, 10→4, 30→2, 60→0).
- Anchors were calibrated to the midpoints of the v1.1 bands, so the same example now scores 60.4 (v1.1: 65). Do not compare scores across versions.
- Fields, veto gates and layer weights (18/24/18/20/20) unchanged.

## What changed in v1.1

- Weights rebalanced: A 20→18, B 25→24, C 20→18, D 15→20 (E unchanged at 20).
- D2: the t-statistic proxy was replaced by the **Deflated Sharpe Ratio** (DSR; requires `trials_k`).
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

Weights, anchor tables, score bands, veto gates and grade lines are original to this project (v1.2) and are not copied from any single source.

## Disclaimer

For education and research only. Not investment advice. Backtest performance does not guarantee future returns.

## License

MIT © 2026 HsinPu
