# 交易策略評分卡

**v3.2.0** · [English](README.md) | 繁體中文 · [版本紀錄](CHANGELOG.md) · [代理程式使用說明](skill/SKILL.md)

這套工具以 **Python 3.10 以上版本**及標準函式庫在本機評估回測。你可以輸入已確認的指標，也可以從回測引擎匯出原始資料。評分卡會計算 100 分制的策略品質分數、依風險限制評級，並列出缺少的證據與未通過的交易執行檢查。所有運算都在本機完成，工具不會下單。

**v3.2 的主要變更**　波動測試計分延伸到 **10 倍**，並分別檢查開倉前與持倉中的保證金需求。即使數字分數很高，極端風險仍可能把評級限制在 D。讀取總分時，請一起查看 `summary.quality_grade` 和 `summary.live_decision`。

## 1. 第一次執行

```sh
git clone --branch v3.2.0 --depth 1 https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

[合成範例](skill/templates/metrics-example.json)的策略品質為 **63.8/100，C+ 級**，驗證可信度 **76.0/100**，交易執行 **6/10**，通過 **4/7 項**，風險壓測 **13.8/15**。成交延遲檢查未通過，尚缺原生平台對帳及模擬交易證據，結論為 `not_ready`，目前不宜實盤。

### 同樣賺錢，哪些風險會扣分？

在倉庫根目錄執行下列指令。兩組範例在每個測點的費後淨利都為正。每份 CSV 都會完整取代範例內的情境清單。

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/volatility-stress.csv --json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/margin-stress.csv --json
```

| 合成資料 | F／10 | G／15 | 分數與評級 | 造成差異的條件 |
| --- | ---: | ---: | --- | --- |
| [標準範例](skill/templates/scenarios-example.csv) | 6 | 13.8 | 63.8/100 · C+ | 基準回撤已觸及 10% 和 20%，以 30% 為門檻的三關都通過。 |
| [2 倍時風險超標](examples/volatility-stress.csv) | 6 | 7.4 | 57.4/100 · C | 最大單筆初始風險達 2.1%，超過 2% 預算。本金回撤觸及 30%。 |
| [10 倍時保證金吃緊](examples/margin-stress.csv) | 4 | 13.8 | 61.8/100 · C | 開倉槓桿升至 22 倍。按範例假設的 5% 計算，原始保證金需求達權益的 110%。 |

第二組因超出預算，G1 少 4 分、G2 少 0.6 分，又因本金回撤觸及門檻，G3 少 1.8 分。第三組的保證金檢查讓 F1 少 2 分。三組提供的證據項目相同，可信度都維持 76.0/100，成交延遲檢查也都未通過。

## 2. 安裝技能或直接使用命令列

要交給代理程式使用，請把整個 [skill/](skill/) 目錄複製到代理程式的技能資料夾，命名為 `trading-strategy-scorecard`。專案內的 Codex 可用 `.agents/skills/trading-strategy-scorecard/`。保留授權檔和內部目錄結構。升級時整套替換，個人設定與報告另存於安裝目錄外。

也可以直接使用下載後的命令列程式。本頁指令以倉庫根目錄為起點。如果已進入 `skill/`，請移除路徑中的 `skill/` 前綴。預設輸出中文文字報告，加上 `--json` 可取得英文欄位名稱的結構化結果。無須 API 金鑰、券商帳號或第三方套件。

### 一份報告如何產生

| 元件 | 工作內容 |
| --- | --- |
| [技能指令](skill/SKILL.md)與[輸入範本](skill/templates/) | 收集已確認的假設、選擇輸入格式。倉庫內各代理程式的設定遵循 [AGENTS.md](AGENTS.md)。 |
| [scorecard.py](skill/scripts/scorecard.py) | 檢查輸入、整合各項資料、核對損益，輸出文字或 JSON。 |
| [analytics.py](skill/scripts/analytics.py) | 依權益、逐筆交易、候選日報酬、前推視窗及壓測結果計算指標。 |
| [model.py](skill/scripts/model.py) 與 [anchors.py](skill/scripts/anchors.py) | 套用否決條件與計分曲線，彙總各層得分、評級、可信度及實盤準備狀態。 |
| [resilience.py](skill/scripts/resilience.py) 與 [margin.py](skill/scripts/margin.py) | 檢查風險上限、回撤首次觸及倍數、波動測試範圍及資金能否支應部位。 |

完整公式見[評分規則](skill/references/scorecard.md)，行情與成交條件的重跑方法見[壓測手冊](skill/references/resilience.md)。訊號、委託、費用、追繳及替代成交都要由原回測引擎處理。

## 3. 準備自己的回測資料

將[空白設定](skill/templates/metrics-template.json)複製為 `settings.json`。確認規則、成交時點、費稅、滑價和每次決策能取得的資料。在查看結果前固定評估期間、本金、模型、風險預算、權益取樣頻率及壓測方式。未知填 `null`，實測未通過填 `false`，有證據通過才填 `true`。

- **稽核**　逐項確認 `costs_included`、`lookahead_checked`、`has_oos`、`rules_clear`、`params_frozen` 和 `known_bias`。成交方式 `fill_rule` 可填 `next_open`、`next_bar_open`、`next_close` 或 `mixed_next_bar`。混合成交另填 `fill_details` 說明例外。
- **驗證方式**　歷史前推結果已用來選案，填 `historical`。保留至今、未參與選案的資料填 `untouched`。規則凍結後才新增的觀測填 `forward`。
- **單位**　百分比欄位的 2% 填 2，機率欄位的 2% 填 0.02。金額使用同一幣別。提供 DSR 時要附上試驗總數 `trials_k` 和同長度的 `trial_sharpes_daily`。即使不同試驗產生相同報酬，也要保留試驗紀錄。

### 檔案格式與操作指令

準備好檔案後執行第一條指令，範例採年化零報酬基準。第二條指令比較兩份指標檔。只有成功評分且 profile 相同的結果會列出相對第一份的分差。請自行確認期間、本金、成本與評分版本一致。

```sh
python -B -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --scenarios scenarios.csv --json
python -B -X utf8 skill/scripts/scorecard.py baseline.json candidate.json --json
```

| 檔案 | 欄位 | 用途 |
| --- | --- | --- |
| `equity.csv` | `date,equity` | 首列填開始前一天的本金，之後逐曆日填入大於零的含倉權益。 |
| `trades.csv` | `date,pnl,risk`，選填 `regime` | 按平倉順序填出場日期、費後損益金額、正的初始風險金額。 |
| `candidates.csv` | `date` 及每組試驗各一欄 | 每日報酬以小數填寫，與權益報酬日期對齊，包含目標策略及至少兩條相異路徑。 |
| `folds.csv` | `train_end,start,end,is_cagr,oos_cagr` | 訓練後才開始測試，測試窗彼此不重疊。樣本內外年化報酬以小數填寫。 |
| `stress.csv` | `kind,variant,net,pf` | 參數擾動與 `1.5x`、`2x` 成本重跑，提供費後淨利金額及獲利因子。 |
| `scenarios.csv` | [十欄範本](skill/templates/scenarios-template.csv) | 每組 `kind` 與 `multiple` 只能有一列原引擎重跑結果。 |

檔案使用 UTF-8，日期格式為 `YYYY-MM-DD`。CSV 計算值會取代 JSON 同名欄位。搭配 CSV 時一次只接受一份設定。只有 `--scenarios` 可在未提供 `--equity` 及 `--benchmark-pp` 時單獨使用。搭配逐筆交易時，`--maintenance` 可指定大於零且低於期初本金的固定金額，供重抽樣檢查。這項檢查和 F1 保證金壓測分開計算。

完整資料可計算滾動 3、6、12、24 個月績效、獲利集中度、折減夏普比率（DSR）、回測過度擬合機率（PBO）、前推效率（WFE），以及每組 1、5、10 筆交易的區塊重抽樣。預設為 `--runs 10000 --seed 161`。有權益和逐筆交易時，請查看 `diagnostics.unreconciled_pnl`。保存整份報告，單獨使用 `metrics` 無法帶回對帳證據。

## 4. 100 分如何計算

總分由七個構面各計一次。交易執行已計入 F，驗證可信度獨立列示。各數值指標依[計分曲線](skill/scripts/anchors.py)和下表權重換算。

| 構面 | 滿分 | 分項與配分，按程式計分順序排列 |
| --- | ---: | --- |
| A · 獲利能力 | 12 | 年化超額報酬 5、按初始風險換算的費後期望值 4、獲利因子 3 |
| B · 回撤與損失 | 20 | 最大回撤 8、最長未回高時間 4、最差月份 4、最大連虧筆數 4 |
| C · 風險調整後績效 | 10 | Sharpe 4、Sortino 3、Calmar 3 |
| D · 統計品質 | 13 | 交易筆數 2、DSR 3、SQN 2、移除前三大贏單 3、PBO 3 |
| E · 穩健性 | 20 | 正報酬前推視窗比例 4、WFE 3、參數擾動 4、成本 3、市況 3、重抽樣 3 |
| F · 交易執行 | 10 | 按策略類型檢查七項，依序為 2、2、2、1、1、1、1 分 |
| G · 資金風險與壓力測試 | 15 | 初始風險 4、波動適應 3、反向壓測 3、跳空與成交 3、風險漂移 2 |

### 選擇 F 層的策略類型

設定 `profile` 後，在 `execution` 內使用對應欄位。所有類型最後兩項都相同，F6 `native` 為原生平台對帳，F7 `paper` 為模擬交易。前三項各 2 分。任一執行項目未通過，實盤判斷就會列為目前不宜實盤。

| 類型 | F1 | F2 | F3 | F4 | F5 |
| --- | --- | --- | --- | --- | --- |
| `generic` | `capital` | `gap` | `delay` | `liquidity` | `data_gap` |
| `stocks` | `cash_limit` | `corporate_actions` | `delay` | `liquidity` | `survivorship` |
| `txf` | `margin` | `overnight_gap` | `delay` | `rollover` | `data_gap` |
| `crypto_spot` | `cash_limit` | `flash_crash` | `delay` | `liquidity` | `exchange_outage` |
| `crypto_perp` | `liquidation` | `funding` | `delay` | `liquidity` | `exchange_outage` |
| `intraday` | `margin` | `session_close` | `delay` | `liquidity` | `data_gap` |
| `portfolio` | `shared_capital` | `joint_drawdown` | `delay` | `correlation` | `data_gap` |

### 保證金要用當時的權益來檢查

`txf`、`intraday` 和 `crypto_perp` 必須做保證金壓測。其他類型只要在 `risk_control.margin_stress` 提供非空值也會啟用。以下物件放在 `risk_control` 內。費率與槓桿都是示範值，正式評估時請記錄假設依據並填入實測數據。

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

1. 每次開倉以名目金額絕對值除以開倉前權益，持倉期間則以當下名目部位總額除以同一時點的含倉權益。同時持有多筆時要合計曝險。每個時點先相除，再分別取兩個序列的最大值，基準與各壓測情境都各算一次。
2. `entry_leverage` 乘 `initial_rate_pct`，`holding_leverage` 乘 `maintenance_rate_pct`，分別得到原始、維持保證金需求占權益的百分比。費率要符合 0 < 維持費率 ≤ 原始費率 ≤ 100。
3. 基準或任一波動情境中，任一需求超過權益 100%，F1 就會未通過，評級最高 C，實盤判斷為 `not_ready`。剛好 100% 可通過這道門檻。缺證時不能取得 F1 分數。即使壓測通過，也要有原本執行檢查的證據。可比較 `summary.resilience.margin_stress` 內的 `declared_capital_check` 和 `effective_capital_check`。

保證金試算檢查假設費率下的資金能否支應原成交路徑。若原引擎已確認資金不足，必須填 `capital_shortfall=true`，直接否決評分。拒單、強平與後續替代成交需在回測引擎另行模擬。

## 5. 建立五個波動測點

使用[情境範本](skill/templates/scenarios-template.csv)。下方取自標準範例的 10 倍情境。

```csv
kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage
volatility,10,28,900,35,2,false,29,12,13.2
```

先記錄放大價格變動的方法，按最小跳動單位取整，核對開高低收合理後重建相關週期。所有價格加上固定點數會保留點差，但改變名目曝險。所有價格乘十則連點差都會放大。兩種實驗應分開報告。每個測點都要用凍結的策略重跑，直接把歷史獲利乘上倍數無法重現新的成交。

| 波動倍數 | 1.5 倍 | 2 倍 | 3 倍 | 5 倍 | 10 倍 |
| --- | ---: | ---: | ---: | ---: | ---: |
| G2 該測點配分 | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 |
| G3 到此倍數為止，兩種回撤都須低於 | 10% | 20% | 30% | 30% | 30% |
| G3 該關配分 | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 |

- **G1**　須有事前預算、基準初始風險第 95 百分位數（P95）與最大值。超出預算時歸零。其餘依上限已驗證、P95 ≤2%、全體最大初始風險 ≤3%、預算 ≤3% 各給 1 分。
- **G2**　各測點費後淨利須為正，交易筆數至少有基準的 20%。最大單筆初始風險不得超過期初本金 3% 與已申報預算的較低者。沒填預算時先按 3% 檢查，仍列預算缺證。
- **G3**　從基準 1 倍往上檢查，沿途有交易的測點都要納入，包含額外加測的 4 倍。任一回撤等於門檻就算觸及，該關失分。到該關為止的必測點都須至少有基準 20% 的交易筆數。基準或途中有交易的測點缺少本金回撤，也會使受影響的關卡失分。
- **G4**　`gap` 跳空及 `execution` 成交衝擊分開重跑，各自至少測到 2 倍。該類全部觀測的費後淨利為正、交易數至少達基準 20% 且高點回撤 ≤25%，才取得該類的 1.5 分。
- **G5**　比較後三分之一與前三分之一交易的初始風險中位數。比值 ≤1.5 得 2 分，超過 1.5 到 2 得 1 分，超過 2 或缺資料得 0 分。

### 為什麼要看兩種回撤？

以 `C` 表示期初本金、`E` 表示當時的權益、`H` 表示截至當下的權益最高值，最高值從期初本金起算。每個時點都計算兩種回撤，再各自取最大值。日終資料可能漏掉盤中下跌，所有情境應採相同取樣頻率。

| 權益路徑 100 → 80 → 200 → 170 | 公式 | 最大值 |
| --- | --- | --- |
| 相對權益高點回撤 | `max(100 × (H − E) / H)` | 第一次下跌時達 20% |
| 回撤金額占期初本金 | `max(100 × (H − E) / C)` | 第二次下跌時達 30% |

在 `summary.resilience` 比較 `first_hit_multiple` 與 `first_capital_hit_multiple`。數字 1 表示基準已觸及，`null` 表示尚未觀測到觸及。請一併檢查 `missing`、`inactive`、`low_participation` 和 `missing_capital_multiples`。後續回撤縮小，仍保留較早的觸及紀錄。

`risk_control.current_multiple` 要用同一參考基準量測。若目前波動高於有交易的最高測點，`outside_range` 與 `revalidation_required` 會變為 true，必要時應加測超過 10 倍的情境。程式不連線監控即時行情，沒提供目前波動時，`outside_range` 為未知。

## 6. 解讀評分結果

| 原始等級 | A+ | A | B+ | B | C+ | C | D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 最低分數 | 93 | 85 | 78 | 70 | 62 | 55 | 0 |

`quality_grade` 取原始等級與所有適用上限中最低的一級，保留數字總分及 `raw_grade`。最大初始風險涵蓋基準和全部情境。下表的波動回撤限制適用於所有大於 1 倍的波動測點，兩種回撤取較大者。

| 評級上限 | 符合任一條件即適用 |
| --- | --- |
| B+ | 僅歷史驗證、缺 DSR 或 PBO、缺 G 層或保證金必要證據、風險上限未驗證、G 低於 12/15，或最大初始風險 >3% |
| B | 參數未凍結、交易少於 100 筆、PBO ≥50%、最大初始風險超過預算或 >5%、波動回撤 >25%，或目前波動高於有交易的最高測點 |
| C | 資金檢查失敗、假設保證金需求超過權益、模擬破產率 ≥5%、最大初始風險 >10%，或波動回撤 >40% |
| D | 最大初始風險 >20%，或波動回撤 >60% |

**驗證可信度**衡量證據覆蓋程度。統計與穩健性占 30 分，G 層 19 項證據合計 10 分，交易執行 20 分，參數凍結 10 分，樣本筆數 10 分，驗證方式最高 20 分。實測失敗也有證據，可信度 76 分不能解讀為有 76% 的獲利機率。

### 什麼時候不給分？

任一情境確認資金不足，或相對高點回撤達 100%，即使還有其他必填欄位缺漏也會先否決評分。若權益曾累積獲利，回撤金額等於期初本金時仍可能有正權益。

其他否決條件包括未計成本、前視檢查為假、缺乏樣本外驗證、規則不清、已知偏誤、同棒收盤成交、`validation=none`、資料不足一年、少於 30 筆交易、費後期望值不為正、獲利因子低於 1.1，或基準回撤超過 50%。未知欄位請保留 null，讓程式列出缺少的必填資料。

| 退出碼 | 狀態 | 如何處理 |
| --- | --- | --- |
| 0 | `scored` | 已完成計分，仍需閱讀最終評級與實盤判斷。 |
| 1 | `incomplete` 或 `veto` | 沒有數字分數，查看 `missing` 或 `veto`。 |
| 2 | `invalid` | 修正型別、重複欄位、單位或矛盾資料。JSON 錯誤輸出至 stderr。 |

**實盤判斷**　`not_ready` 代表已被否決或執行檢查有失敗項目。`insufficient_evidence` 代表還須補證、處理評級上限或警訊，或補做前瞻驗證。`manual_review` 須有前瞻驗證、檢查完整且沒有未解問題，代表可以交由人工審查。工具不會授權交易。

## 7. 升級與驗證

從 3.1 升級時，請補跑 5 倍及 10 倍，填入兩個槓桿欄位。適用時也要補上基準保證金設定。舊七欄與八欄檔案仍能讀取，缺少必要觀測值時，受影響項目無法得分。零成交情境的淨利、回撤、風險及已提供的兩項槓桿均須為零。未測情境請省略。重現舊報告要使用原版本，跨策略比較則用同一套規則重算。

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

兩組測試都從倉庫根目錄執行。[倉庫測試](tests/)檢查命令列、文件及範例，[技能內附測試](skill/tests/)檢查門檻邊界、舊版輸入及保證金判定。回報問題時，請在 [Issues](https://github.com/HsinPu/trading-strategy-scorecard/issues) 提供 Python 版本、操作指令和能重現問題的最小合成資料。請勿上傳帳戶資訊。

## 8. 參考來源與授權

以下 16 筆來源用於理解績效指標、統計方法和回測結果。[來源存檔索引](docs/README.md)保留原始出處。**各項配分、評級上限、波動測點、範例保證金費率和實盤判定規則均由本專案設定**，尚未經跨市場校準。

| 出處 | 參考主題 | 本機存檔 |
| --- | --- | --- |
| Bailey, Borwein, López de Prado & Zhu · [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) | 過度擬合機率與 CSCV | [存檔](docs/references/bailey-backtest-overfitting.pdf) |
| Bailey & López de Prado · [The Deflated Sharpe Ratio](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf) | 多重試驗與非常態報酬 | [存檔](docs/references/bailey-deflated-sharpe.pdf) |
| Harvey & Liu · [Evaluating Trading Strategies](https://www.stat.berkeley.edu/~aldous/157/Papers/harvey.pdf) | 證據與統計顯著性 | [存檔](docs/references/harvey-liu-evaluating-trading-strategies.pdf) |
| CME Group · [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html) | 選案偏誤與回測限制 | [存檔](docs/references/cme-moving-beyond-backtests.md) |
| Portfolio Lab · [Deflated Sharpe ratio](https://portfolio-lab.net/knowledge/deflated-sharpe-ratio) | DSR 解讀 | [存檔](docs/references/portfoliolab-deflated-sharpe.md) |
| ml4trading · [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/) | DSR 實作說明 | [存檔](docs/references/ml4trading-deflated-sharpe.md) |
| Quant Memo · [Walk-Forward Efficiency Ratio](https://quantmemo.com/concepts/walk-forward-efficiency-ratio) | 前推效率 | [存檔](docs/references/quantmemo-walk-forward-efficiency.md) |
| QuantMonitor · [System Quality Number (SQN)](https://quantmonitor.net/system-quality-number-sqn/) | 系統品質指標 | [存檔](docs/references/quantmonitor-sqn.md) |
| Wikipedia · [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio) | 夏普比率定義 | [存檔](docs/references/wikipedia-sharpe-ratio.md) |
| Investopedia · [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp) | 夏普比率解讀 | [存檔](docs/references/investopedia-good-sharpe.md) |
| TraderEdge · [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy) | 淨期望值與獲利因子 | [存檔](docs/references/traderedge-profit-factor.md) |
| BlockWest · [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained) | 風險與報酬衡量 | [存檔](docs/references/blockwest-performance-metrics.md) |
| Stratifyre · [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/) | 回測指標定義 | [存檔](docs/references/stratifyre-performance-metrics.md) |
| QuantPower · [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics) | 回測報告解讀 | [存檔](docs/references/quantpower-backtest-report.md) |
| StrategyQuant · [Ranking (Fitness)](https://strategyquant.com/doc-new/ranking/) | 排名與最佳化準則 | [存檔](docs/references/strategyquant-ranking.md) |
| TraderEdge · [What Is EdgeScore?](https://traderedge.app/blog/what-is-edgescore) | 綜合評分的設計案例 | [存檔](docs/references/traderedge-edgescore.md) |

台指期每點價值可查臺灣期貨交易所的[臺股期貨契約規格](https://www.taifex.com.tw/cht/2/tX)，名目部位與保證金的關係可查[保證金訂定方式](https://www.taifex.com.tw/cht/5/margingReqIndexFut?menuid1=12)。範例中的 5% 和 4% 僅供示範，正式研究須核對適用期間的費率及規則。

程式與技能依 [MIT 授權](LICENSE)發布。來源存檔的著作權歸原作者所有。本工具僅供研究。
