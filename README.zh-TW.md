# 交易策略評分卡

**v4.2.0** · 繁體中文 · [English](README.md) · [安裝版技能](skill/SKILL.md) · [版本紀錄](CHANGELOG.md) · [驗收紀錄](docs/acceptance-v4.2.md)

每一筆交易都只用當時已訓練完成的模型，原回測的獲利還能保留多少？評分卡用同一份行情對照兩本帳。**定稿帳**用最後選定的策略重播歷史，**前推帳**逐窗使用測試開始前就凍結的模型。你的回測引擎負責下單、成交和記帳，評分卡負責產生壓測計畫、核對證據，並依 33 個細項計算 1,000 分的總成績。

## 評分總結｜合成範例

| 策略與期間 | 判定 | 正式得分／1,000 | 百分制／100 | 最終評級 | 人工審查 |
| --- | --- | ---: | ---: | --- | --- |
| [單一商品](skill/templates/metrics-example.json) · 2020-01-01 至 2021-02-03 | **通過** | **922.67** | **92.267** | **A** | 可送審 |

範例超過 850 分與 A− 門檻，執行檢查齊備，無額外限制。兩帳必要壓測完成 **38／38** 組，風險控制得 **174.84／200**。其中的前瞻驗證和執行紀錄都是合成資料。驗證可信度 **100／100** 代表證據覆蓋程度。通過只表示可以進入人工審查。

[快速執行](#quickstart) · [七項改善](#changes) · [輸入](#inputs) · [壓測](#paths) · [配分](#points) · [判讀](#decisions) · [升級](#migration) · [參考來源](#sources)

<a id="quickstart"></a>

## 1. 執行完整範例

使用 Python 3.10 以上版本，評分程式只需標準函式庫。在儲存庫根目錄執行以下兩行，先看文字報告，再取得同一結果的 JSON。

```powershell
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --json
```

安裝為代理工具的技能時，請將整份 [skill 目錄](skill)複製到代理工具的技能目錄，命名為 `trading-strategy-scorecard`。腳本、範本、規格、測試和授權檔都要保留。在已安裝的技能目錄內執行時，省略指令中的 `skill/` 前綴。

用全新的 `sample` 目錄檢視合成引擎的資料。第二行列出逐棒壓測行情及必要重播清單，第三行對產生器已完成的重播結果評分。

```powershell
python -B -X utf8 skill/scripts/demo.py sample
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --plan
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --json
```

下列拆檔方式會得到相同的 JSON。`walk_spec` 和 `walk_account` 留在 `settings.json` 裡，其他最外層表格從 CSV 載入。

```powershell
python -B -X utf8 skill/scripts/scorecard.py sample/settings.json --assets sample/assets.csv --bars sample/bars.csv --equity sample/equity.csv --trades sample/trades.csv --walk sample/walk.csv --stress sample/stress.csv --candidates sample/candidates.csv --stages sample/stages.csv --execution sample/execution.csv --scenarios sample/scenarios.csv --perturbations sample/perturbations.csv --challenges sample/challenges.csv --json
```

正式研究請從[空白設定](skill/templates/metrics-template.json)開始，使用自己的原始行情、模型紀錄和執行證據。範例的稽核答案不可沿用。

<a id="changes"></a>

## 2. v4.2.0 的七項改善

完整欄位見[雙帳規格](skill/references/walkforward.md)和[計算程式](skill/scripts/walkforward.py)。以下每項都列出查核位置。除特別標明的隨附範例外，手算數值只用來示範規則。`clip(x)` 代表把數值限制在 0 至 1。

### 1 · 用當時能做出的交易評主要績效

定稿模型可能已看過整個開發期。保留定稿帳供對照，另用每個測試窗開始前已訓練完成的模型重播。至少兩個連續測試窗，末窗須到評估末日。按**原訊號時間**決定模型，跨窗持倉沿用原模型。每個截止點都要實際截斷行情重訓，確認訓練標籤連同最晚可用出場結果都已可知。

| 查核位置 | 計分用途 |
| --- | --- |
| `walk_baseline` | A–C、D1、D3、D4、E4–E6。包含報酬、回撤、連虧、樣本數、成本和模擬。 |
| `baseline` | 保留定稿帳的完整研究候選池，計算 D2、D5，並核對獨立驗證階段。 |
| `diagnostics`、`dual` | 同期績效衰退、模組證據及合併後的壓測分數。 |

隨附範例的定稿帳有 134 筆交易。前推自 2020-01-31 開始，共 124 筆，D1 採 **124 筆，得 14.88／15**。兩帳起始日不同，要看績效衰退應依下項取相同期間。缺少前推交易時，不能用定稿帳的獲利因子補分。已看過並用於選案的前推仍屬歷史驗證。

### 2 · 績效衰退與單一窗口依賴都要扣分

**E2 占 25 分。** 訓練和測試的年化成長率用小數表示。分別計算每窗 `log(1 + CAGR)`，以對應測試窗的日曆天數加權平均，再取指數減一。測試成長率除以訓練成長率就是前推效率 WFE。先計算所有窗口，再逐次移除一對訓練窗與測試窗重算。若某次移除後剩餘訓練成長率非正，該次效率記為零。完整訓練期的加權成長率必須為正。

取所有結果的最低值套用 [E2 曲線](skill/scripts/anchors.py)。兩帳再依訊號日選出共同前推期間的已平倉交易。`Rnet` 為前推淨利除以同期定稿淨利，`Rtrade` 為前推每筆平均淨利除以同期定稿每筆平均淨利。兩個保留率各自截在 0 至 1，分母非正時該項記零。

**E2 ＝ 最低 WFE 的曲線分 × min(clip(Rnet), clip(Rtrade))。** 例如完整 WFE 為 0.80，拿掉最佳年度後只剩 0.40，曲線給 8.3333 分。若總淨利保留 60%、每筆淨利保留 45%，最後得到 **3.75／25**。在 `diagnostics.deterioration` 可查兩帳同期損益、分窗紀錄及逐窗移除後的 `omit_wfe`。

### 3 · 兩本帳都要做壓測，逐項採較弱結果

每個基本情境和追加測試都要在兩帳各執行一次。共用行情與 `market_id`，定稿帳的回傳列使用 `plan_id`，前推帳則將 `walk_plan_id` 填入自己的 `plan_id` 欄。暖身期可用來估算當時波動，前推目標達標次數只從模型啟用後的有效行情起算。除了比對雜湊，仍須查核實際訂單及各窗採用的模型。

| 項目 | 合併計分方式 |
| --- | --- |
| E3 | 一般行情 15 分及極端行情 20 分各自取兩帳較低分，再相加。 |
| F1、G1 | 兩帳均要驗證保證金占用。G1 取計入實際虧損後的較低分。 |
| G2、G3 | 每級比較兩帳的合計，保留**同一帳同一情境的兩個分數**。組合先在各帳的聯合與逐商品情境中選最差的一對。 |
| G4、G5 | G4 四類各取兩帳最低分再加總。G5 取兩帳較低的風險漂移分，再按第 5 項調整。 |

例如同一關兩帳的 G2、G3 分別是（4，1）與（2，4）。前者合計 5 分，低於後者的 6 分，因此採**（4，1）**。若各取單項最低，會拼出從未發生的情境。可查 `dual.selected`、`dual.g4` 和 `items.E3.raw`。缺少必要重播時暫不給總分。任一必要情境實際資金不足即否決，即使該情境最後沒有被選為最低分。

### 4 · 核對成交條件有沒有超出訓練範圍

**D3 占 15 分。** 測試前在 `walk_spec.modules[].bounds` 登記每個進場模組的訓練資格。數值上下限含端點，類別用字串清單。兩帳每筆基準交易都要提供完全相符的特徵欄位，觀察時間不得晚於送單。需訓練的模組必填明確範圍，未經擬合的固定規則可用空物件。

成交條件全部符合才算涵蓋。依帳別與模組各算一次涵蓋筆數占比，無交易的模組取零。前推帳的系統品質指標 SQN 曲線分再乘上**最低涵蓋率**。涵蓋率未達 100%，評級最高 B。例如訓練最低 3 票，實際 40 筆中有 8 筆只有 1 或 2 票，該模組涵蓋率為 80%。若它是最弱的一組，原本 12 分會降為 **9.60／15**。

在 `diagnostics.walk.modules` 和 `diagnostics.fixed.modules` 查看 `outside_ids`、筆數及淨損益。超出訓練範圍的成交可以量化，缺欄位或引用未來資料則須修正證據。符合已登記的逐欄範圍，仍不能證明多項特徵的聯合分布相同。

### 5 · 檢查停損距離能否跟上市場波動

**G5 占 20 分。** 每筆風險金額維持不變時，同樣的停損距離在高波動期間可能很容易被觸及。逐筆記錄同單位的正數 `stop_distance` 和 `volatility`，並在 `volatility_source` 註明估計方法及回看長度。沒有明確停損的策略，須在測試前說明並驗證等價的初始虧損距離。無合理依據時保留缺項。

1. 兩帳各計原風險漂移分。按進場順序，取後三分之一與前三分之一的初始風險中位數相除。比值不超過 1.5 給 20 分，達 2 給零分，中間按 `40 × (2 − 比值)` 計算。
2. 另按模組與商品分組，依送單前波動排序，同值再依交易 ID 排序。最低及最高兩端各取 `floor(N/3)` 筆。先逐筆計算停損距離除以波動，再取低波組與高波組的中位數 L、H。
3. 取兩帳較低的風險漂移分，乘上所有組中最小的 `min(L/H, H/L)`。組內波動完全相同或不足 3 筆，該組尺度係數為零。

隨附範例的前推組有 124 筆，兩端各取 41 筆。L 為 2，H 約 1.3333，最低係數為三分之二，因此 **G5 得 13.33／20**。可查 `diagnostics.walk.stop_scales` 和定稿帳對應欄位。這項比例衡量尺度穩定性，不能單靠它決定最佳停損。

### 6 · 分開檢查每個進場模組

**E1 占 40 分。** 先依整體前推帳的獲利窗口比例套用曲線，再按相同的分窗逐一計算各模組有幾窗獲利。沒有交易和打平的窗口都留在分母。模組前推交易少於 30 筆、費後淨利非正，或有定義的獲利因子 PF 低於 1.10，該模組係數取零。其餘模組以獲利窗口占比為係數。

整體曲線分乘以最弱模組係數。係數為零時評級最高 B。例如整體五年皆賺，最弱的合格模組只有三年獲利，E1 就是 **40 × 3/5 ＝ 24 分**。在 `diagnostics.walk.modules` 查各組筆數、淨利、PF、`folds` 及 `profitable_folds`。測試前就要登記全部進場模組，避免看到績效後才移除弱組。

### 7 · 後續驗證失效時，正式總分也要受限

歷史細項相加可能仍然很高。先核對獨立樣本外或前瞻期間的凍結版本、參數識別、獨立性、日期、完整交易筆數及首次查看時間。只有符合資格的階段才會觸發下列數值上限。

| 合格驗證期間的結果 | 正式總分上限 | 評級上限 |
| --- | ---: | --- |
| 費後打平或虧損 | 799 | B |
| 費後獲利且有定義的 PF 低於 1.10 | 849 | B+ |
| 費後獲利且 PF 達 1.10 | 不另限分 | 仍套用其他限制 |

例如細項合計 912 分，合格驗證期虧損，正式成績降為 **799／1,000，79.9／100**。原本低於上限的分數不會被調高。多個限制同時成立時取最嚴格者。前兩種結果都不能送人工審查。請一起看 `summary.uncapped_score`、`score_caps` 與 `overall_score`。樣本不足不能證明驗證通過，只評歷史時也不會虛構後續成績。任一整本帳確認全期費後淨利非正，仍直接否決總分。

<a id="inputs"></a>

## 3. 建立定稿帳與前推帳

使用 `version = "4.2.0"`、`schema_version = 4`、`max_score = 1000`。完整欄位見[評分規格](skill/references/scorecard.md)、[壓測手冊](skill/references/resilience.md)和[合成引擎](skill/scripts/demo.py)。應向策略負責人確認稽核事實，未知欄位保留 null 或省略。

| 位置 | 應提供的證據 |
| --- | --- |
| 最外層設定 | 策略與參數識別、凍結與首次使用紀錄、帳戶、幣別、正起始本金、對帳容許單位、年化基準百分點、部位、成本、成交規則及例外。記帳採含首尾的 UTC 日期，事件使用帶時區偏移的 ISO 時間。 |
| `assets` 和 `bars` | 商品類型、交易特性、最小跳動、點值、開場時間與盤別、未加壓四價、目標模式和五個級距。跨午夜保留同一開場時間及暖身行情。 |
| `walk_spec` | `source`、`volatility_source`、有唯一識別與訓練範圍的 `modules`，以及按時間排列的 `windows`。每窗填唯一字串 `fold_id`、凍結的 `model_id` 和符合 `train_end < start ≤ end` 的 ISO 日期。固定設計可以重複使用同一模型識別。 |
| `walk`、`candidates` 和 `stages` | 日期須與登記的分窗完全相符。`is_cagr`、`oos_cagr` 採小數。候選每日報酬與定稿帳逐日對齊，須含受評策略。分別保留各驗證階段的獨立性及首次查看時間。 |
| 兩本帳各自提供 | `equity`、`trades`、`stress`、`base_exposures`、`base_shortfall`、適用時的 `first_shortfall_at`、`scenarios` 與 `challenges`。定稿帳放最外層，內嵌的 `walk_account` 另填 `source` 和 `plan_id`。本金、商品條件和撮合假設相同。 |
| 選用盤中估值 | 同時提供兩份 `intraday` 陣列，或搭配 `--intraday` 和 `--walk-intraday`。重新核算高點回撤、未回高時間、Calmar 和 G3 的兩個分母，保留日終對照。 |
| 執行及模擬 | 每項適用的 `execution` 查核都要附來源。登記 `simulation.runs`、`seed`、`maintenance`。用原引擎重撮 1.5 倍與 2 倍成本，核對兩帳 `stress` 表的原行情參數擾動結果。 |

每筆完整平倉保留唯一編號、商品、訊號、委託、進出場時間、費後淨損益、費用、初始風險、市況及分類時間。兩帳交易還需要下列欄位，其中 `fold_id` 在前推帳必填。以下片段對應的模組登記為 `{"id":"entry","bounds":{"prior_move":{"min":0}}}`。

```json
{
  "fold_id": "2",
  "module_id": "entry",
  "features": {
    "prior_move": 12
  },
  "observed_at": "2020-10-02T08:00:00Z",
  "stop_distance": 24,
  "volatility": 12
}
```

**逐帳核對損益。** 從各帳起始日前一天的本金列開始，逐日保留權益、淨入金及未平倉損益。期末權益減期初權益及淨入金，應等於費後平倉損益加上未平倉損益變化，誤差不得超過 `unit`。全期與每個前推窗都要核對。測試窗共 d 天時，年化成長率為 `(1 + 窗內淨利 / 原本金)^(365.25/d) − 1`。帳戶跨窗連續記帳，只有這項年化換算使用原本金作分母。

<a id="paths"></a>

## 4. 重建壓測行情與成交證據

查看結果前先填 `fitted`、選案紀錄及[參數改動](skill/templates/perturbations-template.csv)。部署參數須測，需擬合的策略還要另測重訓。用 `--plan` 產生計畫並補齊 `missing`。每次都要交由原引擎重算訊號、風險、成交、成本、持倉及含倉權益。

**自適應波動。** 依商品及盤別分組。最近五個已完成場次的高低差中位數為 a，再往前 60 場的中位數為 b。名目等級 k 分別為 1.5、2、3、5、10，實際倍數為 `1 + (k − 1) × min(2, max(0.25, b/a))`。若 a = 200、b = 100、k = 5，實際倍數為 3。暖身及零波幅視窗暫用 k 並標記。每個盤別都需要可用歷史，要查實際測到的範圍請看 `coverage`。

**雙向目標波幅。** 每個商品登記五個正值且遞增的點數，或按凍結時已知的參考價格將百分比換算成點數。對齊最小跳動後，五個級距仍須互異。例如 200,000 的 10% 是 20,000 點。跨盤別取前五個完整場次的最高價減最低價得到 W，倍數採 `max(1, 目標/W)`。波幅為零或視窗不足時，倍數用 1 並清除起算價。

兩種壓測都先取原棒四價相對前一根原始收盤的價差，乘上倍數，再加回前一根合成收盤並對齊最小跳動。目標行情的起始錨價會影響名目曝險。從第一個有效開盤起算，跨場用收盤價檢查，每次達標以該次收盤重新起算。200,000 → 220,000 → 200,000 可以跨多場完成正負兩萬點。僅盤中觸價不算。逐商品查 `directions` 和 `walk_directions` 是否兩個方向都達標。此測試評估特定情境下的策略表現，無法預測行情發生時間或機率。

**必要重播數。** 每帳跑五個自適應等級、五個目標等級，以及兩倍跳空和兩倍執行壓力。若有 M ≥ 2 個商品，每個目標須跑一次聯合及 M 次逐商品情境，每次都要重播完整組合。登記 P 個參數改動，極端對照行情 H 包含最高自適應與所有最高目標，每帳另加 `P × (1 + H) + 2 × H` 組。

| 一項參數改動的範例 | 基本情境 | H | 參數重播 | 複合重播 | 每帳 | 雙帳合計 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 單一商品 | 12 | 2 | 3 | 4 | 19 | **38** |
| 兩項商品 | 22 | 4 | 5 | 8 | 35 | **70** |

兩個基準帳和 E4 成本摘要另計。整體進度查 `dual.total_complete` 與 `dual.total_required`。[基本情境](skill/templates/scenarios-template.csv)及[追加測試](skill/templates/challenges-template.csv)均須回傳識別、出處、逐筆成交、權益路徑、未平倉損益變動、曝險與資金不足時間。以 `parent_id` 對回原行情。複合情境必須核對**進場與出場兩邊**的實際延遲及加倍後的總成本。回傳資料列不含價格和方向計數，原始訂單和完整權益路徑另存供驗算。

<a id="points"></a>

## 5. 核對全部 1,000 分

| 層級 | 滿分 | 細項及配分 |
| --- | ---: | --- |
| A 獲利能力 | 120 | A1 年化超額報酬 50 · A2 每筆淨期望值（風險單位）40 · A3 獲利因子 30 |
| B 損失與回撤 | 180 | B1 最大回撤 70 · B2 未回高時間 40 · B3 最差單月 35 · B4 連續虧損 35 |
| C 風險調整報酬 | 100 | C1 夏普比率 40 · C2 索提諾比率 30 · C3 卡瑪比率 30 |
| D 統計證據 | 120 | D1 平倉筆數 15 · D2 DSR 30 · D3 系統品質指標 15 · D4 移除前三大贏單 30 · D5 PBO 30 |
| E 穩健性 | 180 | E1 前推獲利窗口比例 40 · E2 前推效率 25 · E3 參數敏感度 35 · E4 成本增加 30 · E5 市況 25 · E6 蒙地卡羅模擬 25 |
| F 交易執行 | 100 | F1 資金 20 · F2 市場風險 20 · F3 延遲 20 · F4 曝險 10 · F5 資料與中斷 10 · F6 原生平台 10 · F7 模擬交易 10 |
| G 風險控制 | 200 | G1 計畫風險與實際虧損 40 · G2 波動下的獲利保留 50 · G3 回撤承受力 60 · G4 跳空與執行壓測 30 · G5 風險漂移與波動尺度 20 |

[17 條計分曲線](skill/scripts/anchors.py)在節點間線性內插，範圍外取端點。33 個細項以完整精度加總，再套用數值上限，正式總分除以 10 得百分制。前述七項改善搭配下列基礎規則。

- **D2、D5。** 登記 `selection_audit.rounds`、`trials`、`walk_reused`、`stress_reused` 和 `source`。修正夏普比率 DSR 保留所有試驗次數，回測過度擬合機率 PBO 則用相異報酬路徑。選案達兩輪或曾重用前推結果，兩項各扣原分的 25%，這兩個條件只合扣一次。重用壓測選案再扣原分的 25%。兩種扣分都適用時保留一半，統計原值另外顯示。
- **D4、E3。** D4 從前推淨利 B 扣除最多三筆最大贏單，按 `30 × clip(剩餘淨利 / B / 0.8)` 計分。E3 每個參數改動都要與相同價格下的原設定配對。最差絕對變動率在 10% 以內拿滿，30% 拿一半，60% 起為零。配對任一方淨利非正或筆數不足，對應分項歸零。極端擾動另依[樣本規則](skill/references/resilience.md)核算。
- **E4–E6。** 兩種加費情境各自須達 PF 1.10，再依淨利保留率給分，滿分為 10 和 20。E5 為 25 乘以交易至少 30 筆且淨利為正的市況占比。事先宣告至少三種市況，空組保留在分母。E6 用單筆重抽計分，另列 5 筆及 10 筆區塊重抽結果。
- **F1–F7。** 可合併[商品類型及交易特性](skill/scripts/margin.py)，例如 `stocks` 搭配 `intraday`。組合另查 `@account`。保證金商品分別以進場前槓桿乘原始保證金率、持倉盯市槓桿乘維持率。試算占用超過 100% 時 F1 失敗，實際資金不足則否決總分。
- **G1。** 驗證風險上限確實執行占 15 分，基準帳初始風險第 95 百分位數不超過 2% 占 10 分，最大計畫風險不超過 3% 占 10 分，事前預算不超過 3% 占 5 分。分母為期初本金。違反預算或確認未設預算，G1 歸零。預算狀態未知須補證。以 P、B 分別代表實際虧損超過計畫或預算的筆數占比，M 為最大實虧除以預算。分別在基準、單項與複合帳取各欄最大值，計畫分乘 `0.5 + 0.125(1−P) + 0.125(1−B) + 0.25 × clip(2−M)`。
- **G2、G3。** 自適應與目標各占 55 分。每關 G2 為 `5 × clip(情境淨利 / 基準淨利)`。初始風險超過預算和 3% 中較低者，該關 G2 歸零，無預算時用 3%。取高點回撤和本金回撤較大值為 D，從基準到本級含中途加測的最差值為 H。五級 L 依序是 10%、15%、20%、25%、30%，每關 G3 為 `4 × clip(1−D/L) + 2 × clip(1−H/L)`。平倉少於 `max(30, ceil(0.20 × 基準筆數))` 只讓該關歸零，回撤仍保留在 H。
- **G4。** 跳空、執行、自適應複合、目標複合各 7.5 分。每次以 7.5 乘淨利保留率和 `clip(1 − 回撤 / 25%)`，保留率限制在 0 至 1。前兩類採高點回撤，複合情境採較嚴重的分母。筆數不足該次零分。複合情境採兩倍總成本，進出場分別加測各延遲一根及各延遲兩根實際棒。每類保留最低分。

<a id="decisions"></a>

## 6. 先看判定，再看分數

報告開頭先列[評分總結](skill/references/scorecard.md#評分總結)，包括判定、兩種分數、最終評級及送審資格。接著交代主因、驗證階段和可信度，再列細項。限制原因請看 `summary.review_reasons`、`caps` 及 `score_caps`。

| CLI 結果 | 結束碼 | 如何判讀 |
| --- | ---: | --- |
| `scored` 且 `manual_review` | 0 | 通過人工審查的送審門檻。 |
| `scored` 且 `not_ready` 或 `insufficient_evidence` | 0 | 保留正式分數，列出失敗項目或未達的資格。 |
| `incomplete` | 1 | 列出待補資料及已驗證細項，暫無總分或評級。 |
| `veto` | 1 | 已確認的否決條件優先於缺件，取消總分與評級。 |
| `invalid` | 2 | 修正輸入格式。使用 `--json` 時從標準錯誤串流讀取診斷。 |

稽核未過、已知偏誤、同收盤成交或沒有驗證，都可能否決評分。兩個基準帳都要符合期間規則（按 365.25 日換算至少 1.0 年）、平倉至少 30 筆、費後淨利和期望值為正、PF 至少 1.10、高點回撤不超過 50%。所有帳都須檢查實際資金不足。否決時仍保留能驗證的細項。

| A+ | A | A− | B+ | B | B− | C+ | C | D |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ≥950 | ≥900 | ≥850 | ≥800 | ≥750 | ≥700 | ≥650 | ≥600 | <600 |

用未取整的正式總分判定原始等級，再套用最嚴格的評級限制。歷史驗證最高 B。獨立樣本外達 **90 個日曆日及 30 筆完整交易**，最高 A−。前瞻驗證使用凍結後新增行情，達 **180 日及 50 筆完整交易**，最高 A+。兩階段都須對帳並確認首次查看時間、獨立性與版本相符。跨界部位的損益計入權益，原有部位不增加完整交易筆數。

| 其他上限 | 符合任一項即適用 |
| --- | --- |
| A− | 30 至 99 筆交易，或 F6 原生平台、F7 模擬交易未驗證 |
| B+ | G 低於 150、缺 DSR 或 PBO、無預算、風險上限未驗證或執行失敗、最大初始風險超過 3% |
| B | 未凍結、訓練覆蓋不足、模組係數為零、PBO 達 50%、違反預算、初始風險超過 5%、壓測回撤超過 25%、當下波動超出已測範圍或 F2–F7 任一失敗 |
| C | 初始風險超過 10%、壓測回撤超過 40%、模擬破產率達 5%、F1 失敗或保證金試算超過權益 |
| D | 初始風險超過 20% 或壓測回撤超過 60% |

缺 F1–F5 必要證據時暫不給分。F6、F7 未驗證時各項零分。可信度另計統計 30、重播 10、執行 20、凍結 10、樣本 10 及驗證階段 20。已查明失敗也算有證據。**送人工審查須至少 850 分、最終至少 A−、前瞻驗證合格、所有適用檢查通過，且無未解除的警訊或評級限制。**

<a id="migration"></a>

## 7. 驗收與升級

在儲存庫根目錄執行兩套測試。[v4.2.0 驗收紀錄](docs/acceptance-v4.2.md)提供預期結果及異常案例。

```powershell
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

1. 舊報告沿用原版程式。可查 [v4.1.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.1.0) 及其[驗收紀錄](docs/acceptance-v4.1.md)、[v4.0.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.0.0) 及其[驗收紀錄](docs/acceptance-v4.md)，以及[歷史範例](examples/README.md)所用的 [v3.4.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v3.4.0)。
2. 找回選案歷程及原始行情，事先登記模組與分窗，產生新計畫並重建兩帳。只改版本號無法補齊缺少的證據。
3. 批次比較時一次傳入多份自足的 JSON。只有兩份都取得正式分數，且版本、分母及 `comparison_key` 一致，才會對第一份計算分差。比對也包含前推設計及盤中模式。不同版本的成績應分列。

<a id="sources"></a>

## 8. 參考來源與授權

[來源索引](docs/README.md)保留 16 篇文獻與下方的交易所連結，用來查考統計方法、市場規則和回測限制。權重、門檻、保留率、壓測排程及數值上限均為本專案的研究規則，尚未經跨市場校準。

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

台指期每點價值可查臺灣期貨交易所的[臺股期貨契約規格](https://www.taifex.com.tw/cht/2/tX)，名目部位與保證金的關係可查[保證金訂定方式](https://www.taifex.com.tw/cht/5/margingReqIndexFut?menuid1=12)。保證金合成測例中的 10% 和 5% 僅供示範，正式研究須核對適用期間的費率及規則。

程式與技能依 [MIT 授權](LICENSE)發布。來源存檔的著作權歸原作者所有。本工具僅供研究。
