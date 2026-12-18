[English](README.md) | 繁體中文

# Trading Strategy Scorecard

通用交易策略評比表：**否決條款 + GIGO 誠實性檢查 + 五層 100 分制（v1.3）**，任何策略（趨勢、網格、套利、AI、存幣）都能用同一張表打分、排名、分級。v1.2 起為連續評分版（錨點線性內插、1 位小數、子等級 A+ 到 D）；v1.3 加入 GIGO 輸入誠實性檢查與算術一致性檢查。

這個 repo 同時是一個 [Hermes Agent](https://github.com/NousResearch/hermes-agent) skill：`SKILL.md` 在根目錄，clone 進 skills 目錄即可用。

## 檔案結構

- `skill/` — 真正的 Hermes Agent skill（安裝時複製這個資料夾）
  - `skill/SKILL.md` — skill 入口
  - `skill/references/scorecard.md` — 完整評分規則、錨點表、公式與來源（繁體中文）
  - `skill/scripts/scorecard.py` — 輸入 JSON → 輸出逐項分數（1 位小數）、各層小計、總分、等級；含 v1.3 GIGO 輸入稽核（stdlib Python，無依賴）
  - `skill/templates/metrics-template.json` — 空白輸入欄位
  - `skill/templates/metrics-example.json` — 示範輸入（60.4 分 C 級）
- `README.md` — 英文 README
- `README.zh-TW.md` — 繁體中文 README（本檔）
- `AGENTS.md` — 給 AI agent 的 repo 指示
- `CLAUDE.md` — Claude Code adapter（`@AGENTS.md` import）
- `GEMINI.md` — Gemini CLI adapter（`@./AGENTS.md` import）
- `.github/copilot-instructions.md` — GitHub Copilot adapter
- `.cursor/rules/scorecard.mdc` — Cursor rule
- `.aider.conf.yml` — Aider 設定（`read: AGENTS.md`）
- `examples/example-metrics.json` — 範例輸入 JSON
- `LICENSE` — MIT

## 評分架構（v1.2，0–100）

| 層 | 滿分 | 內容 |
|---|---|---|
| A 獲利能力 | 18 | 超額年化報酬 9、Expectancy 5、Profit Factor 4 |
| B 風險控制 | 24 | MaxDD 9、回撤持續 5、最大單月虧損 5、最大連敗 5 |
| C 風險調整效率 | 18 | Sharpe 7、Sortino 6、Calmar 5 |
| D 統計品質 | 20 | 交易筆數 5、Deflated Sharpe Ratio 5、SQN 4、極端交易依賴 4、PBO 2 |
| E 穩健性 | 20 | 樣本外 5、Walk-Forward Efficiency 3、參數敏感 4、成本壓力 3、跨市況 3、Monte Carlo 2 |

數值型指標以錨點之間線性內插（夾在 0 與該項滿分、四捨五入 1 位小數）；類別型欄位維持等級制。完整錨點表見 [`references/scorecard.md`](references/scorecard.md)。

### 等級

| 總分 | 等級 | 意義 |
|---|---|---|
| 93–100 | A+ | 可上真錢（小倉起步） |
| 85–92.9 | A | 可上真錢（小倉起步） |
| 78–84.9 | B+ | 可上，倉位先砍半觀察 |
| 70–77.9 | B | 可上，倉位先砍半觀察 |
| 62–69.9 | C+ | 只准模擬盤 |
| 55–61.9 | C | 只准模擬盤 |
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
python skill/scripts/scorecard.py skill/templates/metrics-example.json
```

輸出：

```
策略: 4H breakout demo v1.3 (60.4 pts, grade C)
稽核: PASS（含成本、下一根成交、look-ahead 已檢查）
...
---
A 層: 9.5/18
B 層: 14.4/24
C 層: 9.9/18
D 層: 11.7/20
E 層: 14.9/20
總分: 60.4/100  等級: C
```

### 當 Hermes Agent skill 用

```bash
git clone https://github.com/HsinPu/trading-strategy-scorecard.git
cp -r trading-strategy-scorecard/skill ~/.hermes/skills/trading/trading-strategy-scorecard
```

Windows：把 repo 的 `skill` 資料夾複製到 `%LOCALAPPDATA%\hermes\skills\trading\trading-strategy-scorecard`。

之後直接說「用 trading-strategy-scorecard 評這份回測」即可。

## 給 Codex（OpenAI Codex CLI）使用

- Repo 根目錄附 `AGENTS.md`——Codex CLI 進入此 repo 會自動讀取；直接叫它評分即可。
- 一行示範（在 repo 目錄執行）：

```bash
codex exec "照 AGENTS.md 的規則，用 skill/scripts/scorecard.py 評分 skill/templates/metrics-example.json，回報總分、等級、最弱項"
```

- 也可以把 `AGENTS.md` 的內容貼進你專案或 `~/.codex/AGENTS.md`，並保留 `scripts/scorecard.py` 的相對路徑。
- Hermes 用 `SKILL.md`；Codex（及其他 agent）用 `AGENTS.md`。

## 其他 AI agent 使用

`AGENTS.md` 是所有 agent 的單一指示來源；現在常見的 coding agent 大多原生就會讀它，其餘的附了小型 adapter 檔：

| Agent | 怎麼載入指示 | 本 repo 附的檔案 |
|---|---|---|
| OpenAI Codex | `AGENTS.md`（原生） | `AGENTS.md` |
| Claude Code | 只有專案沒有 `CLAUDE.md` 時才讀 `AGENTS.md`；附的 `CLAUDE.md` 直接 import 它 | `CLAUDE.md`（`@AGENTS.md`） |
| GitHub Copilot（coding agent／VS Code） | `AGENTS.md`；VS Code 也會讀 `.github/copilot-instructions.md`（`chat.useAgentsMdFile` 要開） | `.github/copilot-instructions.md` |
| Cursor | `AGENTS.md` + `.cursor/rules/*.mdc` | `.cursor/rules/scorecard.mdc` |
| Gemini CLI | `GEMINI.md`（或在 settings 的 `context.fileName` 加入 `AGENTS.md`） | `GEMINI.md`（`@./AGENTS.md`） |
| Windsurf | `AGENTS.md`（原生）／`.windsurf/rules/*.md` | — |
| Cline／Roo Code | `AGENTS.md`（原生）／`.clinerules/`、`.roo/rules/` | — |
| OpenCode | `AGENTS.md`（原生） | — |
| Antigravity | `AGENTS.md`（原生） | — |
| Aider | `--read AGENTS.md` | `.aider.conf.yml`（`read: AGENTS.md`） |

一行示範：

```bash
claude "照 AGENTS.md：用 skill/scripts/scorecard.py 評 skill/templates/metrics-example.json，回報總分、等級、最弱項"
gemini -p "照 AGENTS.md：用 skill/scripts/scorecard.py 評 skill/templates/metrics-example.json，回報總分、等級、最弱項"
aider --read AGENTS.md        # 或直接吃 .aider.conf.yml
```

Copilot、Cursor、Windsurf、Cline、OpenCode、Antigravity：打開 repo 後直接說「照 AGENTS.md 幫我評 skill/templates/metrics-example.json」即可。

熱門度參考（2026-12）：Stack Overflow 2026 開發者調查顯示 Claude Code（66%）與 GitHub Copilot（59%）是最多人在用的 AI coding agent，Cursor、Codex CLI、Gemini CLI、Windsurf、Cline 也常見。

## 輸入欄位

見 `skill/templates/metrics-template.json`。GIGO 稽核欄位：`costs_included`（必須 true，否則否決）、`roundtrip_cost_pct`（來回成本 %，資訊）、`fill_rule`（next_open / next_close；same_close＝look-ahead 否決）、`lookahead_checked`（必須 true）、`params_frozen`（false＝註記）。重點欄位：`backtest_years`（回測年數，<1 否決）、`excess_return_pp`（超額年化報酬，百分點）、`expectancy_r`（每筆期望值，R）、`profit_factor`、`max_drawdown_pct`、`drawdown_duration_months`、`worst_month_pct`、`max_losing_streak`、`sharpe`、`sortino`、`calmar`、`trades`、`t_stat`（v1.0 遺留，v1.1 起不計分）、`trials_k`（試過的策略變體數，算 DSR 用）、`dsr`（Deflated Sharpe Ratio，0–1）、`sqn`（System Quality Number）、`pbo`（回測過擬合機率，0–1）、`robust_without_top3`（yes / partial / no）、`has_oos`、`walk_forward_positive_ratio`（0–1）、`wfe`（Walk-Forward Efficiency，0–1）、`param_sensitivity`（low / medium / high，或填數字：±20% 參數變動的績效變化 %）、`cost_stress`（2x / 1.5x / none）、`regimes`（all / some / none）、`monte_carlo`（pass / weak / none）、`rules_clear`、`known_bias`，另有資訊欄 `turnover_pm`、`capacity_usdt`（不計分）。

## v1.5 變更

- repo 重構：真正的 skill 移入 `skill/` 資料夾（`SKILL.md`、`references/`、`scripts/`、`templates/`）；repo 根目錄只留說明（`README*`、`AGENTS.md`、agent adapters）、`examples/`、`LICENSE`
- 安裝方式改為把 `skill/` 資料夾複製到 `~/.hermes/skills/trading/trading-strategy-scorecard`
- 文件裡在 repo 根目錄執行的指令改走 `skill/...` 路徑
- 評分邏輯、權重、錨點不變

## v1.4 變更

- 使用說明加入其他常見 AI agent：Claude Code、GitHub Copilot、Cursor、Gemini CLI、Windsurf、Cline／Roo Code、OpenCode、Antigravity、Aider
- 新增小型 adapter 檔讓它們自動讀到 `AGENTS.md`：`CLAUDE.md`、`GEMINI.md`、`.github/copilot-instructions.md`、`.cursor/rules/scorecard.mdc`、`.aider.conf.yml`
- 評分、權重、錨點、等級不變

## v1.3 變更

- 新增 GIGO 輸入誠實性檢查：`costs_included`、`fill_rule`（next_open / next_close；same_close 算 look-ahead）、`lookahead_checked`——缺或未過 → 否決、不給分
- 新增欄位：`roundtrip_cost_pct`（資訊）、`params_frozen`（false → 註記）
- 新增算術一致性註記：`t_stat` vs |Sharpe|×√年數、Sortino ≥ Sharpe、MaxDD ≥ |最大單月虧損|
- 稽核通過時輸出多一行「稽核: PASS（含成本、下一根成交、look-ahead 已檢查）」
- 分數、權重、等級不變（示範仍 60.4、C 級）

## v1.2 變更

- 數值型指標改為錨點分段線性內插（1 位小數），取代整數級距
- 新增子等級：A+／A／B+／B／C+／C／D（門檻 93／85／78／70／62／55）
- `param_sensitivity` 可填數字：±20% 參數變動的績效變化 %（0→4、10→4、30→2、60→0）
- 錨點以 v1.1 級距中點校正 → 同一示範 v1.1 65 分 → v1.2 60.4 分（跨版本不可直接比分數）
- 欄位、否決條款、五層權重（18/24/18/20/20）不變

## v1.1 變更

- 權重調整：A 20→18、B 25→24、C 20→18、D 15→20（E 維持 20）
- D2 統計顯著性：t-stat 代理 → **Deflated Sharpe Ratio**（需 `trials_k`）
- 新增計分項：**SQN**（4 分）、**PBO**（2 分）、**WFE**（3 分）
- 新增欄位：`backtest_years`、`trials_k`、`dsr`、`sqn`、`pbo`、`wfe`；資訊欄 `turnover_pm`、`capacity_usdt`
- 新增否決門檻：`backtest_years` < 1
- `t_stat` 保留記錄、不再計分

## 來源

指標定義與常見門檻取自公開來源：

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

權重、錨點、分數級距、否決條款與等級線為本專案設計（v1.2），非單一來源照抄。

## 免責聲明

僅供教育與研究用途，不是投資建議。回測績效不代表未來收益。

## License

MIT © 2026 HsinPu
