[English](README.md) | 繁體中文

# Trading Strategy Scorecard

通用交易策略評比表：**7 條否決條款 + 五層 100 分制**，任何策略（趨勢、網格、套利、AI、存幣）都能用同一張表打分、排名、分級。

這個 repo 同時是一個 [Hermes Agent](https://github.com/NousResearch/hermes-agent) skill：`SKILL.md` 在根目錄，clone 進 skills 目錄即可用。

## 檔案結構

- `README.md` — 英文 README
- `README.zh-TW.md` — 繁體中文 README（本檔）
- `SKILL.md` — Hermes Agent skill 入口
- `AGENTS.md` — 給 Codex（OpenAI Codex CLI）與其他 agent 的使用說明
- `references/scorecard.md` — 完整評分規則、門檻、公式與來源（繁體中文）
- `scripts/scorecard.py` — 輸入 JSON → 輸出逐項分數、總分、等級（stdlib Python，無依賴）
- `templates/metrics-template.json` — 空白輸入欄位
- `templates/metrics-example.json` — 示範輸入（65 分 C 級）
- `examples/example-metrics.json` — 同示範檔
- `LICENSE` — MIT

## 評分架構（0–100）

| 層 | 滿分 | 內容 |
|---|---|---|
| A 獲利能力 | 20 | 超額年化報酬 10、Expectancy 5、Profit Factor 5 |
| B 風險控制 | 25 | MaxDD 10、回撤持續 5、最大單月虧損 5、最大連敗 5 |
| C 風險調整效率 | 20 | Sharpe 8、Sortino 6、Calmar 6 |
| D 統計品質 | 15 | 交易筆數 6、統計顯著性 5、極端交易依賴 4 |
| E 穩健性 | 20 | 樣本外 6、參數敏感 5、成本壓力 4、跨市況 3、Monte Carlo 2 |

每項的完整門檻級距見 [`references/scorecard.md`](references/scorecard.md)。

### 等級

| 總分 | 等級 | 意義 |
|---|---|---|
| 85–100 | A | 可上真錢（小倉起步） |
| 70–84 | B | 可上，倉位先砍半觀察 |
| 55–69 | C | 只准模擬盤 |
| <55 | D | 淘汰 |

### 否決條款（任一不過 → 不評分）

- Expectancy ≤ 0（含成本）
- Profit Factor < 1.1
- 交易樣本 < 30 筆（或回測 < 1 年）→ 退回補做
- 沒有樣本外 / walk-forward 驗證 → 退回補做
- MaxDD > 50%
- 規則說不清、反覆改參數
- 有未修正的偏誤（look-ahead / survivorship 等）

## 用法

```bash
python scripts/scorecard.py templates/metrics-example.json
```

輸出：

```
策略: 4H breakout demo (65 pts, grade C)
...
總分: 65/100  等級: C
```

### 當 Hermes Agent skill 用

```bash
git clone https://github.com/HsinPu/trading-strategy-scorecard.git ~/.hermes/skills/trading/trading-strategy-scorecard
```

Windows 對應路徑：`%LOCALAPPDATA%\hermes\skills\trading\trading-strategy-scorecard`

之後直接說「用 trading-strategy-scorecard 評這份回測」即可。

## 給 Codex（OpenAI Codex CLI）使用

- Repo 根目錄附 `AGENTS.md`——Codex CLI 進入此 repo 會自動讀取；直接叫它評分即可。
- 一行示範（在 repo 目錄執行）：

```bash
codex exec "照 AGENTS.md 的規則，用 scripts/scorecard.py 評分 templates/metrics-example.json，回報總分、等級、最弱項"
```

- 也可以把 `AGENTS.md` 的內容貼進你專案或 `~/.codex/AGENTS.md`，並保留 `scripts/scorecard.py` 的相對路徑。
- Hermes 用 `SKILL.md`；Codex（及其他 agent）用 `AGENTS.md`。

## 輸入欄位

見 `templates/metrics-template.json`。重點欄位：`excess_return_pp`（超額年化報酬，百分點）、`expectancy_r`（每筆期望值，R）、`profit_factor`、`max_drawdown_pct`、`drawdown_duration_months`、`worst_month_pct`、`max_losing_streak`、`sharpe`、`sortino`、`calmar`、`trades`、`t_stat`、`robust_without_top3`（yes / partial / no）、`has_oos`、`walk_forward_positive_ratio`（0–1）、`param_sensitivity`（low / medium / high）、`cost_stress`（2x / 1.5x / none）、`regimes`（all / some / none）、`monte_carlo`（pass / weak / none）、`rules_clear`、`known_bias`。

## 來源

指標定義與常見門檻取自公開來源：

- Stratifyre — [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/)
- CME Group — [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html)
- TraderEdge — [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy)
- BlockWest — [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained/)
- QuantPower — [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics)
- Wikipedia — [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio)
- ml4trading — [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/)
- Investopedia — [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp)

權重、分數級距、否決條款與等級線為本專案設計（v1.0），非單一來源照抄。

## 免責聲明

僅供教育與研究用途，不是投資建議。回測績效不代表未來收益。

## License

MIT © 2026 HsinPu
