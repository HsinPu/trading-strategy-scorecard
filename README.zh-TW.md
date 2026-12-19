# 交易策略評分卡

**v3.3.0** · [English](README.md) · 繁體中文 · [版本紀錄](CHANGELOG.md) · [技能指令](skill/SKILL.md)

一個在平靜行情中表現穩定的策略，遇到突然放大的波動，單筆風險和資金需求會變成多少？這套工具把回測績效、交易執行與資金壓力合併為 **100 分**，並另列評級上限、證據覆蓋率及尚未通過的檢查。

**v3.3.0 讓每場的波動壓測倍數跟著近期行情調整。** 同樣選等級 3，近期波幅若是常態的兩倍，這場用 2 倍。若只有常態的一半，則用 5 倍。策略參數與計分權重維持固定，變動的是拿來重播的行情。舊版固定倍數仍可作為對照。

## 1. 用兩組範例看懂輸出

只需 Python 3.10 以上和標準函式庫。以下指令從倉庫根目錄執行。計算在本機完成，不連接券商、不下單。預設輸出中文，加 `--json` 可讀取結構化結果。

```sh
git clone --branch v3.3.0 --depth 1 https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

[標準合成範例](skill/templates/metrics-example.json)使用固定倍數，應得到 **63.8/100，C+**。證據覆蓋率為 **76.0/100**，執行 6/10、通過 4/7，壓測 13.8/15。成交延遲未通過，原生平台與模擬交易尚未驗證，所以 `summary.live_decision` 為 `not_ready`。

### 跑一次自動調整

第一行用[合成波幅](examples/adaptive-ranges.csv)建立 `demo-plan.json`。第二行讀入這份計畫以及[配對的合成結果](examples/adaptive-scenarios.csv)。兩份 CSV 用來驗證程式流程，沒有使用真實策略或帳戶資料。

```sh
python -B -X utf8 skill/scripts/adaptive.py examples/adaptive-ranges.csv demo-plan.json --extra 4
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/adaptive-scenarios.csv --volatility-plan demo-plan.json
```

| 可以核對的結果 | 預期值 |
| --- | --- |
| 日盤、夜盤各 66 場 | 各 65 場暖身，最後一場各自調整 |
| 等級 3 最後一場 | 日盤 2 倍，夜盤 5 倍 |
| 等級 10 最小／中位／最大 | 5.5／10／19 倍 |
| 本金回撤首次達 30% | 加測的等級 4。即使等級 5、10 低於 30%，仍保留首次觸及紀錄 |
| G 層與總分 | 12.6/15、**62.6/100，C+**，執行判斷仍為 `not_ready` |

這兩組範例的情境結果不同。分差示範如何計分，無法用來估計某個策略換用新版後會增加或減少幾分。

## 2. 自動調整波動壓測的計算方式

### 先把盤別與時間對齊

從**未加壓的原始行情**輸出 UTF-8 的 `ranges.csv`。每場一列，`range_points` 是場內最高價減最低價，單位為點，必須是有限的非負數。下方為檔案開頭。

```csv
start,session,range_points
2024-01-01T09:00,day,100
2024-01-01T18:00,night,100
2024-01-02T09:00,day,100
```

- `start` 使用同一市場時區、本地 ISO 時間，不附時區偏移量。全檔按時間嚴格遞增。`session` 為固定的盤別名稱。夜盤跨午夜時仍算一場。
- 日盤只看過去日盤，夜盤只看過去夜盤。這能避免時段長度差異影響比較。交易時段與缺棒如何處理，請在重播前訂好，並由原引擎確認資料完整性。
- 每場先算倍數，收場後才把這一場的波幅加進歷史。當場最高價、最低價、交易損益、未來行情及加壓後價格均不參與當場倍數的計算。

### 兩個互不重疊的歷史窗

把同一盤別即將開始的場次記作 t，壓力等級記作 k。程式從前 **65 個已結束場次**取兩個中位數。R 是最近 5 場（t−5 到 t−1）的波幅中位數，B 是再前 60 場（t−65 到 t−6）的波幅中位數。

```text
s = min(2, max(0.25, B / R))
m(t, k) = 1 + (k - 1) * s
```

只調整超過原波動的部分。近期波幅低，額外衝擊就大。近期波幅高，額外衝擊就小。上下限 **0.25 和 2 約束的是 s**，實際倍數 m 可以高於 2。以下固定 B 為 100 點。

| R（點） | B/R | s | 等級 3 的 m | 等級 10 的 m |
| ---: | ---: | ---: | ---: | ---: |
| 25 | 4 | 2 | 5 | 19 |
| 50 | 2 | 2 | 5 | 19 |
| 100 | 1 | 1 | 3 | 10 |
| 200 | 0.5 | 0.5 | 2 | 5.5 |
| 500 | 0.2 | 0.25 | 1.5 | 3.25 |

**合成資料最後一天**，前 60 個日盤和夜盤的波幅都為 100 點，近 5 場分別為 200 與 50 點。因此等級 3 用 2 倍與 5 倍。當天實際出現的 25 與 400 點只能影響以後的同盤別場次。

| `status` | 何時出現 | 實際處理 |
| --- | --- | --- |
| `warmup` | 該盤別歷史不足 65 場 | s 取 1，沿用 k。第 66 場起才可能調整 |
| `zero_range` | 歷史已足，但 R 或 B 為零 | s 取 1，另列次數 |
| `adaptive` | 兩個中位數均為正 | 套用公式。R 等於 B 時，m 仍等於 k |

5、60 和調整上下限均屬本專案的研究設定。突然跳升的第一場可能仍套用高倍數。高波動持續一段時間後，兩窗中位數會逐漸接近。固定倍數重播能補充觀察持續高壓的情況。單看指數點位無法得知波幅或保證金是否足夠。

## 3. 讓原回測引擎照計畫重播

### 產生逐場倍數表

先凍結策略、成本、期間、初始本金、風險預算及權益取樣方式。用 [adaptive.py](skill/scripts/adaptive.py) 建立獨立輸出檔，預設等級為 1.5、2、3、5、10。以下另測 4，用來定位回撤在哪一關開始超標。

```sh
python -B -X utf8 skill/scripts/adaptive.py ranges.csv plan.json --extra 4
```

`levels` 依大小排序。每一列 `sessions[i].factors[j]` 對應同一位置的 `levels[j]`。請按場次、盤別、原始波幅逐一核對。`recent`、`reference`、`scale` 和 `status` 可用來還原每次計算。改動歷史或等級後要重建整份計畫。

### 用一個價格例子核對換場

為每個等級從原始行情重新開始。記錄第一筆合成價格及跳空設定。從第二場起，對每根棒的開、高、低、收各套用同一場倍數。

```text
synthetic_price = previous_synthetic_close + (original_price - previous_original_close) * m(t, k)
```

假設上一場原收盤為 100，合成收盤為 150，本場開盤為 103，倍數為 2。新合成開盤應為 **156**，因為原始跳空 3 點被放大成 6 點。若直接把 103 乘以 2，會得到 206，造成額外的假跳空。

1. 延續未取整的合成收盤，輸出四價才按商品最小跳動取整。檢查有效價格與四價順序，使用同一底層資料重建各時間週期。
2. 以凍結的策略重新計算訊號、待單、成交、交易成本、部位、停損、資金限制與含倉權益。價格改變可能使原交易消失或產生新交易，不能直接把原損益乘上倍數。
3. 另做跳空與成交衝擊測試，各至少 2 倍。逐場倍數只套用於波動情境。若同時改變初始價格水準，請另列名目曝險變化。
4. 驗證時把原行情截到不同日期，重建並比較截點以前的場次和倍數。整份文件的識別碼會隨長度改變，請比較前段內容。另用常數倍數與舊引擎對照，固定起始價格、取整和成交規則。

### 交回情境表與識別碼

[自適應範本](skill/templates/scenarios-adaptive.csv)比固定版多一欄。每組 `kind,multiple` 只填一次。

```csv
kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage,plan_id
```

- `volatility` 的 `multiple` 填壓力等級 k。`gap`、`execution` 填各自實測的衝擊倍數。整批每一列都要附同一份計畫的 `plan_id`，包含跳空與成交列。
- `--scenarios` 會替換 JSON 的完整情境清單。請一次提供全部實測列。未測就省略，零交易要保留，淨利、回撤、初始風險和已提供的槓桿值均填零。
- 下方命令適用於已有完整基準指標的 `settings.json`。也可將完整計畫與情境放進 `risk_control.volatility_plan` 和 `risk_control.scenarios`。

```sh
python -B -X utf8 skill/scripts/scorecard.py settings.json --scenarios scenarios.csv --volatility-plan plan.json --json
```

評分器會從所附波幅重算計畫，拒收倍數遭改動、識別碼不符或波動等級未列入計畫的資料。識別碼只能核對資料是否配對。原引擎仍須保存行情、程式版本、成交與權益紀錄，供獨立確認是否真的重播。

### 讀懂測試範圍

在 `summary.resilience.volatility_schedule` 查看 `mode`、`groups`、`levels` 與 `range_limit`。等級的最小／中位／最大倍數涵蓋計畫內所有場次，含暖身及沒有持倉的場次。`active_multiples` 列出有交易的等級。

自適應模式取最高有交易等級在所有場次的**最小實際倍數**作為共同上界。合成範例雖曾放大到 19 倍，共同上界只有 5.5 倍。固定模式取最高有交易倍數。沒有有效成交時上界為 1。若 `risk_control.current_multiple` 按相同基準測得 6，便超出範例上界，`outside_range` 和 `revalidation_required` 會變為真。這時要加測更高等級並重播。未提供目前比率時 `outside_range` 保留 `null`。程式沒有即時行情監控，上界也無法保證未來安全。

## 4. 安裝技能與準備正式資料

若使用 Codex，可把完整的 [skill/](skill/) 安裝到專案的 `.agents/skills/trading-strategy-scorecard/`。其他代理程式請使用各自的技能目錄，保留授權檔與所有子目錄。倉庫內的設定遵循 [AGENTS.md](AGENTS.md)。命令列可直接執行。在 `skill/` 內操作時去掉指令中的 `skill/` 前綴，根目錄範例改用 `../examples/`。

[評分契約](skill/references/scorecard.md)定義欄位與計分曲線，[G 層手冊](skill/references/resilience.md)說明情境重播和資金限制。用[空白設定](skill/templates/metrics-template.json)建立 `settings.json`，依據已確認的紀錄填寫。未知填 `null`，檢查失敗填 `false`，有證據通過才填 `true`。

- 逐項確認 `costs_included`、`lookahead_checked`、`has_oos`、`rules_clear`、`params_frozen` 與 `known_bias`。`fill_rule` 可用 `next_open`、`next_bar_open`、`next_close` 或 `mixed_next_bar`，混合成交要補 `fill_details`。
- 曾用來選案的歷史前推填 `historical`，未參與決策的保留樣本填 `untouched`，凍結後新增樣本填 `forward`。金額使用相同幣別，百分比的 2% 填 2，機率的 2% 填 0.02。
- 手動提供 DSR 時，保留試驗總數 `trials_k` 與相同長度的 `trial_sharpes_daily`。重複試驗仍納入搜尋次數，PBO 計算另去除重複報酬路徑。

### 原始資料與對帳

| 檔案 | UTF-8 欄位 | 檢查重點 |
| --- | --- | --- |
| `equity.csv` | `date,equity` | 首列為起始前一天的本金，其後每個曆日的含倉權益須大於零 |
| `trades.csv` | `date,pnl,risk`，選填 `regime` | 按平倉順序記錄費後損益與正的初始風險金額 |
| `candidates.csv` | `date` 加每組試驗各一欄 | 小數日報酬與權益日期對齊，含目標策略和至少兩條相異路徑 |
| `folds.csv` | `train_end,start,end,is_cagr,oos_cagr` | 訓練先於測試，測試窗不重疊，年化報酬用小數 |
| `stress.csv` | `kind,variant,net,pf` | 參數擾動和 1.5 倍、2 倍成本重跑，填費後淨利與獲利因子 |
| `scenarios.csv` | 自適應十一欄或[固定倍數範本](skill/templates/scenarios-template.csv) | 每列代表一次重跑，自適應批次須附 `plan.json` |

日期用 `YYYY-MM-DD`。第一行示範完整輸入，年化基準假設為零。CSV 計算值會覆蓋相應設定。第二行用兩份指標檔比較，僅同類型且成功評分時提供相對第一份的分差。期間、本金、成本、評分版本及情境方法須一致。

```sh
python -B -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --scenarios scenarios.csv --volatility-plan plan.json --json
python -B -X utf8 skill/scripts/scorecard.py baseline.json candidate.json --json
```

[analytics.py](skill/scripts/analytics.py) 計算滾動 3、6、12、24 月報酬、獲利集中度、折減夏普比率（DSR）、回測過度擬合機率（PBO）、前推效率（WFE）與 1、5、10 筆區塊重抽樣。預設 `--runs 10000 --seed 161`。搭配逐筆資料時，`--maintenance` 可指定低於本金的正數金額做重抽樣壓力線。

[scorecard.py](skill/scripts/scorecard.py) 整合各項證據。先查 `diagnostics.unreconciled_pnl`，再讀 `summary`。保存完整報告，單獨重送 `metrics` 會遺失對帳證據。改用盤中含倉資料時，基準和各情境須使用相同頻率，同步重算最大回撤、未回高時間、Calmar 及本金回撤。

## 5. 七層計分與資金限制

[計分模型](skill/scripts/model.py)根據[計分曲線](skill/scripts/anchors.py)彙總 A 至 G。執行分數已含在總分內，證據覆蓋率另列。

| 構面 | 滿分 | 分項與配分，按程式計分順序排列 |
| --- | ---: | --- |
| A · 獲利能力 | 12 | 年化超額報酬 5、按初始風險換算的費後期望值 4、獲利因子 3 |
| B · 回撤與損失 | 20 | 最大回撤 8、最長未回高時間 4、最差月份 4、最大連虧筆數 4 |
| C · 風險調整後績效 | 10 | Sharpe 4、Sortino 3、Calmar 3 |
| D · 統計品質 | 13 | 交易筆數 2、DSR 3、SQN 2、移除前三大贏單 3、PBO 3 |
| E · 穩健性 | 20 | 正報酬前推視窗比例 4、WFE 3、參數擾動 4、成本 3、市況 3、重抽樣 3 |
| F · 交易執行 | 10 | 按策略類型檢查七項，依序為 2、2、2、1、1、1、1 分 |
| G · 資金風險與壓力測試 | 15 | 初始風險 4、波動適應 3、反向壓測 3、跳空與成交 3、風險漂移 2 |

### F 層如何判斷執行能力

在 `profile` 指定策略類型，`execution` 填對應鍵。表中為前五項，各類型最後兩項均是 F6 `native` 原生平台對帳及 F7 `paper` 模擬交易。

| 類型 | F1 | F2 | F3 | F4 | F5 |
| --- | --- | --- | --- | --- | --- |
| `generic` | `capital` | `gap` | `delay` | `liquidity` | `data_gap` |
| `stocks` | `cash_limit` | `corporate_actions` | `delay` | `liquidity` | `survivorship` |
| `txf` | `margin` | `overnight_gap` | `delay` | `rollover` | `data_gap` |
| `crypto_spot` | `cash_limit` | `flash_crash` | `delay` | `liquidity` | `exchange_outage` |
| `crypto_perp` | `liquidation` | `funding` | `delay` | `liquidity` | `exchange_outage` |
| `intraday` | `margin` | `session_close` | `delay` | `liquidity` | `data_gap` |
| `portfolio` | `shared_capital` | `joint_drawdown` | `delay` | `correlation` | `data_gap` |

[保證金試算](skill/scripts/margin.py)對 `txf`、`intraday` 和 `crypto_perp` 為必填。下方是合成範例的 `risk_control` 局部設定，費率僅供示範。各波動情境也要提交成對的 `entry_leverage` 及 `holding_leverage`。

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

用進場前名目曝險相對權益的最大比率乘原始費率，再用持倉盯市的最大比率乘維持費率。任一需求超過權益 100% 時，F1 為零、評級最高 C。比較 `summary.resilience.margin_stress` 中的 `declared_capital_check` 與 `effective_capital_check`。即使試算通過，F1 仍需原執行證據。若引擎確認資金不足，應填 `capital_shortfall=true`，直接否決。拒單、追繳與強平後的替代成交須由引擎另行模擬。

### G 層如何計分

[風險與反向壓測](skill/scripts/resilience.py)以**壓力等級**判斷各關，逐場實際倍數另列。以下規則適用於自適應與固定對照。

| 壓力等級 | 1.5 | 2 | 3 | 5 | 10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| G2 各關分值 | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 |
| G3 截至此關，兩種回撤均須低於 | 10% | 20% | 30% | 30% | 30% |
| G3 各關分值 | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 |

- **G1 初始風險**　須有事前預算、基準 P95 及最大初始風險。超出預算歸零。上限經驗證、P95 ≤2%、全體最大初始風險 ≤3%、預算 ≤3% 各得 1 分。
- **G2 波動適應**　逐關要求費後淨利為正、筆數至少達基準 20%、最大初始風險不超過期初本金 3% 與已知預算的較低值。未提供預算時先以 3% 檢查，缺證仍列出。
- **G3 反向壓測**　從基準起，沿途每個有交易的波動測點均須低於該關門檻。等於即觸及，含額外測點。途中缺少本金回撤，或任何必測等級的筆數少於基準 20%，都會使受影響的關卡失分。
- **G4 跳空與成交**　各 1.5 分。每類至少測到 2 倍，該類所有測點須費後獲利、筆數至少達基準 20%，高點回撤 ≤25%。
- **G5 風險漂移**　比較末段與初段各三分之一交易的初始風險中位數。比值 ≤1.5 得 2 分，超過 1.5 到 2 得 1 分，超過 2 或缺值為零。

### 首次觸及怎麼看

設 C 為期初本金，E 為當下權益，H 為截至該刻的最高權益，初值為 C。權益走過 100 → 80 → 200 → 170 時，`max(100 × (H−E)/H)` 在第一次下跌達 20%，`max(100 × (H−E)/C)` 在第二次下跌達 30%。兩個最大值要分開計算。

`summary.resilience.first_hit_multiple` 記錄相對高點的首次觸及，`first_capital_hit_multiple` 記錄回撤金額占期初本金的首次觸及。1 代表基準已觸及，`null` 代表已測點沒有觀察到觸及。請同時查 `missing`、`inactive`、`low_participation` 和 `missing_capital_multiples`。

## 6. 解讀分數、評級及實盤判斷

| 原始等級 | A+ | A | B+ | B | C+ | C | D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 最低分數 | 93 | 85 | 78 | 70 | 62 | 55 | 0 |

`raw_grade` 取決於數字總分。`quality_grade` 套用所有限制中最嚴格的一級，數字總分不變。最大初始風險涵蓋基準和全體情境。波動回撤取各波動情境的兩種回撤中較高者。

| 最高級別 | 可能觸發的情形 |
| --- | --- |
| B+ | 僅有歷史驗證、缺 DSR 或 PBO、必要壓測或保證金證據不足、風險上限未驗證、G 低於 12/15 或最大初始風險 >3% |
| B | 參數未凍結、交易少於 100 筆、PBO ≥50%、初始風險超出預算或 >5%、波動回撤 >25% 或目前波動超過 `range_limit` |
| C | 資金檢查失敗、假設保證金需求超過權益、模擬破產率 ≥5%、初始風險 >10% 或波動回撤 >40% |
| D | 初始風險 >20% 或波動回撤 >60% |

**驗證可信度**代表證據覆蓋。統計與穩健性占 30 分、G 層 19 項合計 10 分、執行 20 分、參數凍結 10 分、樣本筆數 10 分、驗證方式最高 20 分。已確認的失敗也有證據，不能據此推算未來獲利機率。

**未評分的情形**　情境確認資金不足或高點回撤達 100% 會優先否決。其他否決條件包括未計成本、前視檢查失敗、缺樣本外驗證、規則不清、已知偏誤、同棒收盤成交、`validation=none`、不足一年或 30 筆、費後期望值非正、獲利因子低於 1.1 或基準回撤超過 50%。

| 退出碼 | 狀態 | 如何處理 |
| --- | --- | --- |
| 0 | `scored` | 已完成計分，仍需閱讀最終評級與實盤判斷。 |
| 1 | `incomplete` 或 `veto` | 沒有數字分數，查看 `missing` 或 `veto`。 |
| 2 | `invalid` | 修正型別、重複欄位、單位或矛盾資料。JSON 錯誤輸出至 stderr。 |

- `not_ready` 表示遭否決或有執行檢查失敗，須先處理失敗原因。
- `insufficient_evidence` 表示尚需補證、釐清警訊或評級限制，或完成前瞻驗證。
- `manual_review` 表示已有前瞻資料、執行檢查完整、未留待解問題，可交人工審查。工具不會核准實盤。

## 7. 從固定倍數升級與驗證

舊資料沒有原行情時，請保留固定倍數並標記自適應壓測尚未驗證。**不要把舊結果加上識別碼後當成新重播。** 固定格式省略 `plan_id` 與 `--volatility-plan`，報告顯示 `mode=fixed`。下方是標準範例的固定 10 倍紀錄。

```csv
kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage
volatility,10,28,900,35,2,false,29,12,13.2
```

從 3.1 或更早版本升級時，補跑等級 5 和 10，提供基準及各波動情境所需的槓桿、保證金與回撤。舊七欄和八欄 CSV 可讀，缺證會影響分數。保留原版本以重現歷史報告。下列對照能檢查固定匯入是否仍正常。

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/volatility-stress.csv --json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/margin-stress.csv --json
```

| 合成資料 | F／10 | G／15 | 分數與評級 | 造成差異的條件 |
| --- | ---: | ---: | --- | --- |
| [標準範例](skill/templates/scenarios-example.csv) | 6 | 13.8 | 63.8/100 · C+ | 基準回撤已觸及 10% 和 20%，以 30% 為門檻的三關都通過。 |
| [2 倍時風險超標](examples/volatility-stress.csv) | 6 | 7.4 | 57.4/100 · C | 最大單筆初始風險達 2.1%，超過 2% 預算。本金回撤觸及 30%。 |
| [10 倍時保證金吃緊](examples/margin-stress.csv) | 4 | 13.8 | 61.8/100 · C | 開倉槓桿升至 22 倍。按範例假設的 5% 計算，原始保證金需求達權益的 110%。 |

兩組對照都有正淨利。第二組超出預算使 G1 少 4 分、G2 少 0.6 分，本金回撤達門檻使 G3 少 1.8 分。第三組 F1 少 2 分。三組覆蓋率同為 76.0/100。

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

[倉庫測試](tests/)核對雙語指令、範例、評分表與來源。[技能測試](skill/tests/)涵蓋歷史窗隔離、倍數上下限、識別碼、舊版相容與保證金邊界。如需[回報問題](https://github.com/HsinPu/trading-strategy-scorecard/issues)，請提供 Python 版本、指令與最小合成輸入，避免上傳帳戶資料。

## 8. 參考來源與授權

下列 16 筆來源及[原始資料索引](docs/README.md)保留績效指標、統計方法與回測解讀的背景。逐場波幅公式、5／60 場視窗、調整上下限、配分、評級門檻與範例費率由本專案設定，尚未經跨市場校準。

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
