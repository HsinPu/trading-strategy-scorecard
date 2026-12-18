# AGENTS.md — 給 AI agent 的使用說明（v1.4）

> 本檔是 repo 的單一指示來源。Claude Code 用 `CLAUDE.md`（`@AGENTS.md`）、Gemini CLI 用 `GEMINI.md`（`@./AGENTS.md`）、Copilot 用 `.github/copilot-instructions.md`、Cursor 用 `.cursor/rules/scorecard.mdc`、Aider 用 `.aider.conf.yml`，全部指向本檔。

這個 repo 是「通用交易策略評比表」：否決條款 + GIGO 誠實性檢查 + 五層 100 分制（A 獲利 18／B 風控 24／C 風險效率 18／D 統計品質 20／E 穩健性 20）。
v1.2 起為連續評分版（錨點線性內插、1 位小數、子等級 A+…D）；v1.3 加輸入誠實性檢查（GIGO gate）。
規則與錨點表在 `skill/references/scorecard.md`；計分器在 `skill/scripts/scorecard.py`（Python 3 stdlib，無依賴，唯一計分來源）。
SKILL.md 是給 Hermes Agent 的入口；Codex 以本檔為準。

## 典型任務

使用者給你一份回測結果（表格、文字、CSV 或截圖數字），要你評分或比較策略時：

0. **先問稽核欄位**（不能幫使用者假設 true）：回測有沒有含手續費＋滑價（`costs_included`、`roundtrip_cost_pct`）？成交是訊號收盤確認後下一根開盤（`fill_rule=next_open`）嗎？有沒有檢查過沒有偷看未來（`lookahead_checked`）？參數是否回測前就凍結（`params_frozen`）？
1. 把數據整理成 `skill/templates/metrics-template.json` 的欄位，存成新的 JSON 檔（例：`my-strategy.json`）。
2. 執行：`python skill/scripts/scorecard.py my-strategy.json`
3. 回報（必含）：
   - 總分 /100（1 位小數）與等級（A+ / A / B+ / B / C+ / C / D）
   - 各層小計（A/B/C/D/E）
   - 是否觸發否決條款（含 GIGO gate）；若否決 → 只列否決原因與要補的資料，不給分數
   - 最弱一層（最低分項目）
   - `註:` 一致性警訊（t_stat 不符、Sortino < Sharpe…）
   - 下一步建議（A+/A：可上真錢小倉起步；B+/B：倉位砍半觀察；C+/C：只准模擬盤；D：淘汰）
4. 多套策略比較 → 每套各跑一次，同權重、同成本假設下依總分排名。

## 硬規則

- 分數只認 `skill/scripts/scorecard.py`（v1.5）的輸出；不要心算、不要自行改錨點或門檻。
- 不要修改 `skill/references/scorecard.md` 的錨點或 `skill/scripts/scorecard.py` 的計分邏輯，除非使用者要出新版本（同步更新 SKILL.md 與 README 的版本）。
- 缺欄位時先問使用者，不要亂填、不要用預設值假裝有數據。
- 不要把 `costs_included` / `lookahead_checked` 自動填 true；使用者沒確認就先問。
- 不要承諾投資報酬；回覆結尾加一行「僅供研究，非投資建議」。
- 否決條款優先於分數：`has_oos=false` 是「未完成」不是低分。

## 欄位對照（輸入 JSON → 意思）

| 欄位 | 意思 |
|---|---|
| `backtest_years` | 回測年數（<1 → 否決） |
| `trials_k` | 試過的策略變體／參數組合數（算 DSR 用） |
| `costs_included` | 回測是否含手續費＋滑價（false → 否決） |
| `roundtrip_cost_pct` | 來回成本 %（資訊，例 0.2） |
| `fill_rule` | `next_open` / `next_close`；`same_close` → look-ahead 否決 |
| `lookahead_checked` | 是否已檢查偷看未來（false → 否決） |
| `params_frozen` | 參數是否回測前凍結（false → 註記） |
| `excess_return_pp` | 超額年化報酬（策略 CAGR − 基準 CAGR，百分點） |
| `expectancy_r` | 每筆期望值（R） |
| `profit_factor` | 總獲利 ÷ 總虧損 |
| `max_drawdown_pct` | 最大回撤 % |
| `drawdown_duration_months` | 最長回撤持續（月） |
| `worst_month_pct` | 最大單月虧損（負數，例 -7） |
| `max_losing_streak` | 最長連敗筆數 |
| `sharpe` / `sortino` / `calmar` | 風險調整指標 |
| `trades` | 交易筆數 |
| `t_stat` | v1.0 遺留欄位，不計分（僅記錄；會拿來做一致性檢查） |
| `dsr` | Deflated Sharpe Ratio（0–1） |
| `sqn` | System Quality Number |
| `pbo` | 回測過擬合機率（0–1） |
| `robust_without_top3` | 拿掉最賺 3 筆仍獲利：`yes` / `partial`（拿掉 1 筆仍正）/ `no` |
| `has_oos` | 有無樣本外或 walk-forward 驗證（true / false） |
| `walk_forward_positive_ratio` | 樣本外區段為正的比例（0–1） |
| `wfe` | Walk-Forward Efficiency = OOS 年化 ÷ IS 年化 |
| `param_sensitivity` | 標籤：`low` / `medium` / `high`；或數字：±20% 參數變動的績效變化 % |
| `cost_stress` | 成本壓力：`2x` / `1.5x` / `none` |
| `regimes` | 跨市況：`all` / `some` / `none` |
| `monte_carlo` | Monte Carlo：`pass` / `weak` / `none` |
| `rules_clear` | 規則清楚：true / false（false → 否決） |
| `known_bias` | 有未修正偏誤（look-ahead / survivorship）：true → 否決 |
| `turnover_pm` | 資訊欄：月均交易筆數（不計分） |
| `capacity_usdt` | 資訊欄：估計可承受資金（不計分） |

## 指令

```bash
python skill/scripts/scorecard.py skill/templates/metrics-example.json   # 示範：稽核 PASS、60.4/100 C 級
```

## 完成標準

- 回覆必含：總分、等級、否決狀態、最弱項
- 有否決 → 只列否決原因與要補的資料，不給分數
