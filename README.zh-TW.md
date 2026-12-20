# 交易策略評分卡

**v4.1.0** · [English](README.md) · 繁體中文 · [技能入口](skill/SKILL.md) · [版本紀錄](CHANGELOG.md) · [驗收紀錄](docs/acceptance-v4.1.md)

這套通用評分工具可在 Python 命令列執行，也可安裝為代理工具的 Skill。原回測引擎負責執行策略，評分卡產生壓測行情、核對交易與權益，再說明 33 個細項如何加總成 1,000 分。即使無法核發總分，仍可查閱已驗證的細項。

## 評分總結｜合成範例

| 策略與期間 | 策略判定 | 正式得分（滿分 1,000） | 百分制（滿分 100） | 最終評級 | 實盤人工審查 |
| --- | --- | ---: | ---: | --- | --- |
| [單商品範例](skill/templates/metrics-example.json) · 2020-01-01 至 2021-02-03 | **通過** | **928.87** | **92.887** | A | 可送審 |

這個範例達到 850 分及 A− 的最低門檻，所有執行檢查通過，沒有其他限制。必要重播完成 **19/19** 次，其中兩次因交易筆數不足得零分，G 層風險控制合計 **181.504113/200** 分。

範例的前瞻期間與執行證據都是模擬資料。**驗證可信度為 100/100**，單獨衡量證據完整程度，不加入策略得分。通過只代表可送人工審查，任何分數都不會授權交易。

[快速上手](#1-快速上手) · [四項改善](#2-v410-的四項改善) · [輸入資料](#3-準備評分資料) · [行情重播](#4-建立與核對壓測行情) · [配分](#5-千分制如何計分) · [判讀結果](#6-判讀評分與送審結果) · [版本遷移](#7-驗收與版本遷移) · [來源](#8-參考來源與授權)

## 1. 快速上手

使用 Python 3.10 以上版本，執行時只需標準函式庫。以下指令從儲存庫根目錄執行。若安裝到代理工具，請將 [skill/](skill) 的內容放進技能目錄下的 `trading-strategy-scorecard`，保留 `SKILL.md`、腳本、範本、規格與測試。在安裝後的技能目錄執行時，請去掉指令中的 `skill/` 前綴。

先用隨附範例查看文字報告，再取得適合程式讀取的 JSON。

```powershell
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --json
```

要檢查輸入內容，可用 [demo.py](skill/scripts/demo.py) 在**全新目錄**產生合成資料。第二行會列出壓測行情及必要重播清單，第三行會對範例附帶的結果評分。

```powershell
python -B -X utf8 skill/scripts/demo.py sample
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --plan
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --json
```

實際研究請從[空白設定](skill/templates/metrics-template.json)開始，提供自己的行情，交由原引擎逐項重播後回傳帳本。請勿沿用範例的稽核答案、成本或模擬執行結果。

## 2. v4.1.0 的四項改善

本版維持配分與評級門檻，加強四項查核。選案曾看過哪些結果？換一組相近參數，在極端行情是否依然穩定？單筆實際虧損有沒有超出原計畫？大波動伴隨成本和延遲增加時，帳戶還能否承受？

| 檢查項目 | 滿分 | 從範例可以查到什麼 | JSON 欄位 |
| --- | ---: | --- | --- |
| [D2、D5](#d2-與-d5-選案結果重用) | 30 + 30 | 只做一批，未重用驗證結果，兩項得 0 + 30 分 | `baseline.selection_audit` |
| [E3](#e3-相同行情下的參數敏感度) | 15 + 20 | 兩組最差變幅皆為 4.3253%，合計 35 分 | `baseline.sensitivity` |
| [G1](#g1-計畫風險與實際虧損) | 40 | 有一個帳戶 26 筆中 7 筆超出計畫，從 40 降至 38.653846 分 | `resilience.actual_risk` |
| [G4](#g4-極端波動下的成交壓力) | 4 × 7.5 | 兩個複合情境筆數不足，整項剩 13.633267 分 | `resilience.g4_points` |

以下淨利都已扣除交易成本。`clip(x)` 將數值限制在 0 到 1 之間。計算全程保留精度，僅在顯示時取整或四捨五入。

### D2 與 D5 選案結果重用

v4.0.0 直接按兩條統計曲線計算 D2、D5。v4.1.0 再依搜尋紀錄調整得分。研究者可能看過同一段歷史前推結果後反覆改版，也可能用壓測結果決定保留哪個版本。即使幾組候選的每日報酬相同，這些選案決策仍要留下紀錄。

下列欄位取自合成範例。`fitted` 另行表示策略是否需要估計模型，用來決定 E3 是否必須重訓。

```json
{
  "fitted": false,
  "selection_audit": {
    "rounds": 1,
    "walk_reused": false,
    "stress_reused": false,
    "trials": 3,
    "source": "demo.py synthetic single batch"
  }
}
```

- `rounds` 是看過同一段歷史驗證結果後，據此決定取捨或改版的批數。沒看過填 0，固定做一批填 1。相同輸入重新對帳不增加批數。`walk_reused` 與 `stress_reused` 分別記錄前推、壓測是否曾影響選案或改版。
- `trials` 是實際試驗的設定總數，包含先前試驗與重複報酬路徑。`source` 指向可追查的搜尋紀錄。有 `candidates` 時，試驗數須等於報酬欄數。缺少申報會暫緩核發總分，欄數矛盾則拒收輸入。
- D2 用完整試驗數計算修正夏普比率（DSR）。D5 用相異報酬路徑估計回測過度擬合機率（PBO）。組合對稱交叉驗證會列出 8、10、12、14 區塊的結果，採 12 區塊計分。

先按各自曲線算出原分，再分別乘上相同係數。條件成立時 `I` 為 1，否則為 0。

`factor = 1 − 0.25 × I(rounds ≥ 2 OR walk_reused) − 0.25 × I(stress_reused)`

| 重複使用歷史結果或用前推選案 | 用壓測選案 | 各自保留的曲線分數 |
| --- | --- | ---: |
| 否 | 否 | 100% |
| 是 | 否 | 75% |
| 否 | 是 | 75% |
| 是 | 是 | 50% |

同時多輪選案又重用前推，第一項仍只扣一次。兩項折減都觸發時，原本合計 60 分剩 30 分。**以隨附範例實測**，D2 原得 0 分，D5 原得 30 分。只將申報改為兩批且兩個重用欄位都為真，D5 降到 15 分，總分從 928.87 降為 **913.87**，DSR 與 PBO 的統計值維持原值。

在 `baseline.selection_audit.D2` 和 `D5` 下查看 `before`、`deduction`、`points`。折減無法讓看過的樣本恢復獨立性，也不會解除 `known_bias` 否決。實際選案過程仍須與搜尋紀錄逐項核對。

### E3 相同行情下的參數敏感度

v4.0.0 的 35 分全部取決於原行情參數摘要中最大的淨利變幅。參數在平常行情看似穩定，波幅放大後可能差異很大。E3 將 **15 分給原行情，20 分給全部極端行情合計**。每次都拿同一條行情上、維持原參數的策略作比較，才能分辨參數改動的影響。

1. 查看結果前，用[參數登記表](skill/templates/perturbations-template.csv)列出每項改動。`variant` 必須唯一，`scope` 記錄類別，`change` 寫明原值與新值。可行時往上下兩側測試鄰近值。所有策略至少要有一項 `deployment` 部署參數改動。
2. `fitted: true` 時，還要登記 `training` 重訓改動。只用原先允許的訓練資料重估，記錄視窗與方法，再把同一個重訓模型套到每條行情。`fitted: false` 時不填重訓項目。
3. 保持一般成交規則，把每組改動跑在原行情（`parent_id = baseline`）、自適應最高級（含更高的登記加測）及所有第五關目標行情。組合須包含聯合與逐商品情境。原行情的 `stress` 摘要和重播淨利差額須在 `unit` 內，有定義的獲利因子（PF）也要核對。
4. 逐對計算 `deviation_pct = 100 × abs(擾動後淨利 / 同行情原參數淨利 − 1)`。獲利大幅增加與減少同樣列入敏感度。原行情與極端行情各取最差變幅，依下表分段線性內插。

| 最差變幅 | 保留比例 | 原行情滿分 15 | 極端行情滿分 20 |
| --- | ---: | ---: | ---: |
| ≤ 10% | 100% | 15 | 20 |
| 30% | 50% | 7.5 | 10 |
| ≥ 60% | 0% | 0 | 0 |

**手算範例**　原行情淨利從 100,000 降至 70,000，變幅為 30%。另一條極端行情上，原參數賺 50,000，擾動後無論賺 20,000 或 80,000，變幅都是 60%。E3 合計 **7.5 + 0 = 7.5/35**。隨附範例在原行情用 1,106 對比 1,156，兩組最差變幅都在 10% 內，得到 35 分。

原帳平倉 `N` 筆時，原參數對照帳和原行情擾動帳各須至少 `max(30, ceil(N/5))` 筆。極端行情的擾動帳則將公式中的 `N` 換成該組參數在原行情的平倉數。任一配對中有一方筆數不足或淨利非正，**所屬的整個分項**歸零。必要證據缺漏則待補。原帳確認淨利非正或任一帳戶實際資金不足，會否決正式總分。

在 `baseline.sensitivity.regular` 與 `baseline.sensitivity.extreme` 查看 `worst_pct`、`worst_run`、`parent_id`、`variant`、`zero_runs` 及 `points`。再用 `resilience.challenges` 查配對明細。造成歸零的情境可能與可計算出最大變幅的情境不同。

### G1 計畫風險與實際虧損

v4.0.0 的 40 分全部取決於第一步的計畫風險。進場時看似符合預算的停損，遇上跳空或延遲仍可能以更差的價格成交。新版增加第二步，檢查虧損超過計畫的頻率，以及最大虧損達到預算的幾倍。

**第一步，計算計畫分數 S。** 風險百分比一律用期初本金作分母。在 `risk_control` 設定 `budget_status = declared`，以百分點填寫 `budget_pct`。本金 12,000、預算填 2，代表每筆可承受 240。

| 檢查證據 | 分數 |
| --- | ---: |
| `limit_verified = true`，且 `limit_source` 能追溯到限制規則與邊界測試 | 15 |
| 原帳單筆初始風險第 95 百分位數 ≤ 2% | 10 |
| 所有未改參數帳戶的最大單筆初始風險 ≤ 3% | 10 |
| 事前宣告的單筆預算 ≤ 3% | 5 |

只要初始風險**高於已宣告預算**，即使該筆最終獲利，G1 仍整項歸零。確認沒有預算時填 `budget_status = none`，G1 為零，G2 採 3%。預算狀態不明會暫緩核發總分。若只缺上限執行驗證，扣掉該項的 15 分，評級最高 B+。

**第二步，量出實際虧損。** 納入原帳、全部基本情境與兩類複合情境，交易筆數較少的帳戶仍要查。改動參數的帳戶另列於 E3。先在每個有交易的帳戶分別計算下表三個值，再**逐欄各取最大值**。三個最差值可以來自不同情境。

| 指標 | 單一帳戶的算法 |
| --- | --- |
| P | 費後虧損超過該筆初始風險 `risk` 的筆數 ÷ 全部平倉筆數 |
| B | 費後虧損超過單筆預算金額的筆數 ÷ 全部平倉筆數 |
| M | 最大單筆費後虧損金額 ÷ 單筆預算金額 |

剛好相等不算超標。贏單保留在分母，零交易帳戶不提供比率。P、B 以小數帶入。嚴重程度這一項在虧損不超過 1 倍預算時拿滿，達到 2 倍時歸零。

`G1 = S × [0.5 + 0.125 × (1 − P) + 0.125 × (1 − B) + 0.25 × clip(2 − M)]`

**手算範例**　S = 40、P = 20%、B = 10%、M = 2.4，G1 得 **28.5/40**。隨附範例最差的 P 是 7/26，B 為零，M 小於 1，算出 `40 × (1 − 0.125 × 7/26) = 38.653846`。可見筆數不足的情境仍會影響實際虧損評估。

在 `resilience.actual_risk` 查看 `planned_points`、`factor` 與 `worst`。其中 `plan_rate`、`budget_rate`、`budget_multiple` 都列出對應的重播編號與數值。回到該情境的 `realized.worst_fill`，可查到最差交易的編號、平倉時間、虧損與原訂風險。

### G4 極端波動下的成交壓力

v4.0.0 只分跳空和執行兩類，各 15 分。行情劇烈波動時，滑價和延遲可能一起增加。新版 G4 將 **30 分分成四類，每類 7.5 分**。所有情境逐一計算後，**每類取最低分**，最後加總四個最低分。

| 類別 | 要重播的情境 | 本項採用的回撤 |
| --- | --- | --- |
| `gap` | 2 倍跳空與已登記的跳空加測 | 權益高點回撤 |
| `execution` | 2 倍執行壓力與已登記的執行加測 | 權益高點回撤 |
| `compound_adaptive` | 自適應最高級同時增加成本與延遲 | 高點及期初本金兩種回撤取大 |
| `compound_target` | 所有最高目標情境同時增加成本與延遲 | 高點及期初本金兩種回撤取大 |

每條極端行情都使用凍結策略，將含滑價、手續費與稅費的**每筆來回總成本加倍**。第一輪進場與出場都額外延遲 1 棒。第二輪從同一條行情重跑，兩邊都額外延遲 2 棒。兩邊各自從原本可成交的時點起算。原引擎需重算停損、持倉、後續委託、費用和含倉權益。單純平移舊成交時間，無法還原延遲造成的換單。

在[追加重播表](skill/templates/challenges-template.csv)的 `frictions` 為每筆已平倉交易填一列。例如 `["T7", 8, 16, 2, 2]` 表示交易 T7 原總成本為 8，加壓後為 16，進出各晚 2 棒。每個 `fills` 編號須恰好對應一次，原成本須為正，加倍後要涵蓋已付費用，兩邊的延遲都要符合計畫。費後損益已包含這些成本，不再重扣。零交易時，`fills` 與 `frictions` 都填空陣列。請保留附時間的原始委託紀錄以供查驗。

每次計分都以**未加壓的原始策略淨利**為分母。回撤以百分點帶入，10% 就填 10。

`7.5 × clip(run_net / baseline_net) × clip(1 − DD_pct / 25)`

**手算範例**　保留 80% 淨利、回撤 10% 時，該次得到 `7.5 × 0.8 × 0.6 = 3.60` 分。回撤達 25% 就歸零。隨附範例兩個延遲 2 棒的情境各平倉 26 筆，未滿 30 筆。證據完整，兩次均算完成，各自所屬類別得零分。按未取整值加總，G4 為 **7.033553245 + 6.599713416 + 0 + 0 ≈ 13.633267/30**。

`resilience.worst_g4` 列出各類採用的情境編號，`resilience.g4_points` 列出各類最低分。`resilience.challenges` 內的 `friction_summary` 可核對已查筆數、成本與延遲。實作詳見[四項檢查](skill/scripts/challenges.py)和[計分規則](skill/scripts/model.py)。

## 3. 準備評分資料

使用 `version = "4.1.0"`、`schema_version = 4`、`max_score = 1000`。全部輸入欄位見[欄位規格](skill/references/scorecard.md)，各情境的回傳格式見[繁體中文重播手冊](skill/references/resilience.md)或 [English replay guide](skill/references/resilience.en.md)。

| 證據 | 需要提供的內容 |
| --- | --- |
| 研究設定與稽核 | 固定策略及參數識別碼、搜尋範圍、帳戶、含首尾的 UTC 日期、來源時區、本金、幣別、最小記帳單位、年化基準百分點、部位規模、成本、成交規則與例外。向策略負責人確認稽核事實，未知項目省略或留 null。 |
| `assets`、`bars` | 商品市場、最小跳動、點值、商品類型、交易特性、目標波幅及原始開高低收。時間採帶時區偏移的 ISO 8601。跨午夜沿用同一次開場時間，每個盤別都須保留暖身資料。 |
| `equity`、`trades` 與選填的 `intraday` | 從研究起始日前一天開始逐日列出權益、淨入金及未平倉損益。每筆平倉保留唯一編號、訊號、委託、進場、出場時間、費後損益、已付費用、正的初始風險金額及訊號當時已知的市況。加入盤中含倉權益時，同步更新回撤、未回高時間、Calmar 與兩種回撤分母，保留日終對照。 |
| `candidates`、`walk`、`stages` | 逐日對齊各候選的小數報酬，包含受評策略。訓練先於測試，各測試窗互不重疊，年化複合報酬率用小數。記錄每個驗證階段首次使用時間、凍結時間與獨立性。 |
| `stress`、`simulation`、`execution` | 重撮 1.5 倍及 2 倍成本，列出原行情的參數擾動結果。提供模擬次數、亂數種子和維持資金金額。每項執行查驗都要附來源，按商品及適用的共用帳戶分列。 |
| [基本情境](skill/templates/scenarios-template.csv)、[參數登記](skill/templates/perturbations-template.csv)及[追加重播](skill/templates/challenges-template.csv) | 保留原引擎紀錄、計畫與行情識別碼、情境編號、逐筆成交、含倉權益路徑、未平倉損益變化、曝險及資金事件。每個追加情境用 `parent_id` 指向對照行情。 |

**逐帳核對損益。** 期末權益減期初權益及淨入金，應等於費後平倉損益加上未平倉損益變化，誤差不得超過 `unit`。全期與各驗證窗分開查。重播權益路徑要排除外部金流，保留首尾日期和重要高低點。識別碼相符仍須查驗原始重播紀錄。

若已依第 1 節產生 `sample`，下列 PowerShell 指令會從分開的檔案重建同一份評分。各續行末尾的反引號後面不可留空白。

```powershell
python -B -X utf8 skill/scripts/scorecard.py sample/settings.json `
  --assets sample/assets.csv --bars sample/bars.csv `
  --equity sample/equity.csv --trades sample/trades.csv `
  --execution sample/execution.csv --walk sample/walk.csv `
  --stress sample/stress.csv --candidates sample/candidates.csv `
  --stages sample/stages.csv --scenarios sample/scenarios.csv `
  --perturbations sample/perturbations.csv --challenges sample/challenges.csv --json
```

命令列會合併 JSON 內嵌資料與可重複指定的 CSV。CSV 內的陣列、物件、布林值和數字使用 JSON 格式，未知欄位留空。同鍵且內容相同的資料只計一次。欄位衝突、表頭重複、非有限數值或情境識別碼不符均屬輸入錯誤。

## 4. 建立與核對壓測行情

登記設定、原始行情與參數改動後執行 `--plan`，先處理 `missing` 所列缺項。`tasks` 提供基本行情，`challenges` 列出共用這些行情的追加測試。評分時會從原始資料重建計畫，核對 `plan_id` 與 `market_id`。每次都要交給原引擎重算決策、成交、曝險、成本及資金狀況。單純放大歷史損益無法重現這個過程。

### 自適應波動

按商品及盤別分組，最近 5 個**已結束**場次的高低差中位數為 `a`，再前 60 場的高低差中位數為 `b`。對 1.5、2、3、5、10 五個 `k` 值，在下一場開始前計算倍數。

`m = 1 + (k − 1) × min(2, max(0.25, b / a))`

當 `a = 200`、`b = 100`、`k = 5` 時，實際倍數為 3。暖身及零波幅視窗先用 `k` 並標示。每個盤別都要有可用的自適應歷史。當場高低只能影響後續場次。請從 `resilience.coverage` 查實際倍數，僅看名目等級無法確定已測範圍。

### 目標波幅須雙向達標

每個商品設定五個正值且遞增的目標。可採固定點數 `points`，或用 `percent` 乘上凍結當時或之前已知的 `reference_price` 換算。依最小跳動四捨五入後，再確認五關仍互異且遞增。例如 200,000 的 10% 是 20,000 點。

1. 跨盤別取前 5 個已完成場次的最高價減最低價，得到 `W`。原始價差乘上 `max(1, 目標 / W)`。視窗不可用或沒有波幅時，倍數用 1 並清除起算價。
2. 兩種波動壓測均從前一根合成收盤價出發，將原棒四價相對前一根原始收盤的差額放大，保留跳空並對齊最小跳動。目標路徑的起始價為 `anchor`，會影響名目曝險與保證金。
3. 用第一個有效合成開盤作起算價，跨場保留，逐棒用**收盤價**查驗。一旦達標，該次收盤就成為新起算價。例如從 200,000 漲到 220,000，再回到 200,000，可跨多場完成正負 20,000 點。只有盤中高低價碰到不算。

每個受壓商品都要完成上漲與下跌兩個方向。缺少任一方向都列為證據不足。這是條件式壓力測試，無法預測發生時間或機率。

### 到底要跑幾次

標準計畫包含自適應五關、目標波幅五關、2 倍跳空一次和 2 倍執行壓力一次。跳空與執行情境由原引擎在原行情內施加壓力。額外測試須事先登記。若商品數 `M ≥ 2`，每個目標都須做一次聯合及 M 次逐商品重播。逐商品測試只改動指定商品的行情，仍要重播整個共用帳戶。

用 `P` 表示登記的參數改動數，`H` 表示極端對照行情數，追加測試共 `P × (1 + H) + 2 × H` 次。下表不含原帳與另列的 E4 成本摘要。

| 無額外加測的範例 | 基本情境 | 極端行情 H | 參數重播 | 複合重播 | 合計 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 商品、1 項改動 | 12 | 2 | 3 | 4 | **19** |
| 2 商品、1 項改動 | 22 | 4 | 5 | 8 | **35** |

`resilience.complete` 與 `required` 只計基本情境，全部進度請看 **`total_complete / total_required`**。判讀時要分清下列三種情況。

| 觀察結果 | 如何處理 |
| --- | --- |
| 行情達標、帳本完整，但筆數太少或沒有交易 | 重播算完成，受影響分項得零分，保留已觀察到的虧損與回撤。 |
| 缺少必要證據、行情未雙向達標或全期帳本未對平 | 標記 `incomplete`，列出待補內容。 |
| 任一必要帳戶確認資金不足，包括擾動帳或最後未採計的情境 | 即使另有缺件仍優先 `veto`。依現有紀錄列出首次觸發時間、權益、資金線與缺口。 |

## 5. 千分制如何計分

| 層級 | 滿分 | 細項及配分 |
| --- | ---: | --- |
| A 獲利能力 | 120 | A1 年化超額報酬 50 · A2 每筆淨期望值（風險單位）40 · A3 獲利因子 30 |
| B 損失與回撤 | 180 | B1 最大回撤 70 · B2 未回高時間 40 · B3 最差單月 35 · B4 連續虧損 35 |
| C 風險調整報酬 | 100 | C1 夏普比率 40 · C2 索提諾比率 30 · C3 卡瑪比率 30 |
| D 統計證據 | 120 | D1 平倉筆數 15 · D2 DSR 30 · D3 系統品質指標 15 · D4 移除前三大贏單 30 · D5 PBO 30 |
| E 穩健性 | 180 | E1 前推獲利窗口比例 40 · E2 前推效率 25 · E3 參數敏感度 35 · E4 成本增加 30 · E5 市況 25 · E6 蒙地卡羅模擬 25 |
| F 交易執行 | 100 | F1 資金 20 · F2 市場風險 20 · F3 延遲 20 · F4 曝險 10 · F5 資料與中斷 10 · F6 原生平台 10 · F7 模擬交易 10 |
| G 風險控制 | 200 | G1 計畫風險與實際虧損 40 · G2 波動下的獲利保留 50 · G3 回撤承受力 60 · G4 跳空與執行壓測 30 · G5 風險漂移 20 |

[17 條計分曲線](skill/scripts/anchors.py)共 95 個節點。節點之間線性內插，超出範圍取端點。各項以完整精度加總，再除以 10 換成百分制。部分項目直接按下列公式換算。

- **D4** 從帳本扣除最多三筆最大的正獲利後，得 `30 × clip(剩餘淨利 / 原帳淨利 / 0.8)` 分。
- **E4** 成本 1.5 倍占 10 分、2 倍占 20 分。各次 PF 須達 1.10，再將配分乘上限制在 0 至 1 的淨利保留率。**E5** 以 25 乘上至少 30 筆且費後獲利的市況占比。須先宣告至少三種市況，空組也留在分母。**E6** 用單筆重抽計分，另列每 5 筆和 10 筆的區塊重抽結果。
- **F1 至 F7** 各項所有適用範圍均通過才給該項滿分。可合併[商品類型與交易特性](skill/scripts/margin.py)，例如 `stocks` 搭配 `intraday`。組合另查 `@account`。保證金商品須提供原始及維持保證金率與槓桿，分別用送單前權益和持倉盯市權益試算。試算占用超過 100% 時 F1 失敗，最高 C。實際資金不足則否決總分。
- **G2 與 G3** 分成自適應與目標波幅兩組，各占 55 分。G2 每關計 `5 × clip(該次淨利 / 原帳淨利)`，初始風險超過單筆預算與 3% 中較低者，該關 G2 歸零。G3 取兩種回撤最大值中較大的 `D`，再取同一路徑從原帳至該關、含中途加測的最差回撤 `H`。五關門檻 `L` 依序為 10%、15%、20%、25%、30%，每關計 `4 × clip(1 − D/L) + 2 × clip(1 − H/L)`。筆數不足只讓該關兩項歸零，已觀察回撤仍保留在 H。目標組每關從聯合及逐商品情境中選 **同一次重播的 G2 + G3 最低合計**。
- **G5** 按進場時間排序，末三分之一的初始風險中位數除以首三分之一的中位數，兩端各取 `floor(N/3)` 筆。1.5 倍以內得 20 分，之後線性遞減，2 倍起為零。

**兩種回撤分母。** 每次盯市，將距離當時權益高點的跌幅金額，分別除以該高點和期初本金，兩條序列各自找最大值。若權益走勢為 `100 → 80 → 200 → 170`，高點回撤最大值為 20%，發生在 80。本金回撤最大值為 30%，發生在 170。除了最大值，也保留第一次觸及門檻的紀錄。

**驗證可信度**另計 100 分。統計資料占 30、重播覆蓋 10、執行證據 20、參數凍結 10、交易樣本 10、驗證階段 20。有紀錄的失敗仍算證據，因此可信度滿分也可能未通過送審。

## 6. 判讀評分與送審結果

每份報告先列[評分總結](skill/references/scorecard.md#評分總結)，每個策略與期間各一列。先說明關鍵原因、驗證階段及可信度，再展開 A 到 G 與各項扣分。從對帳後的 `summary` 讀取 `overall_score`、`max_score`、`score_percent`、`raw_grade` 及 `quality_grade`。

| `status` | `summary.live_decision` | 報告呈現方式 | 評分結束碼 |
| --- | --- | --- | ---: |
| `scored` | `manual_review` | 通過，可送人工審查。列出兩種分數與最終評級。 | 0 |
| `scored` | `not_ready` | 未通過。保留兩種分數與評級，列出阻擋送審的檢查。 | 0 |
| `scored` | `insufficient_evidence` | 未通過。保留兩種分數與評級，說明還缺哪些條件。 | 0 |
| `veto` | `not_ready` | 未通過，取消正式總分與評級，列出否決原因和已驗證細項。 | 1 |
| `incomplete` | 見 `summary.review_reasons` | 待補資料，列出缺項，暫無總分與評級。 | 1 |
| `invalid` | 無判定 | 從標準錯誤串流讀取輸入錯誤。指定 `--json` 時會收到 JSON 錯誤訊息。 | 2 |

核心稽核失敗、存在已知偏誤、同收盤成交、無驗證、未滿一年（以 365.25 日計）、平倉少於 30 筆、原帳確認淨利非正、PF 低於 1.10、期望值非正、原帳高點回撤超過 50% 或實際資金不足，都可能否決正式總分。不得用局部加總、可信度或零分代替未核發的總分。

### 評級上限與送審門檻

| A+ | A | A− | B+ | B | B− | C+ | C | D |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ≥950 | ≥900 | ≥850 | ≥800 | ≥750 | ≥700 | ≥650 | ≥600 | <600 |

先按未取整總分判定原始評級，再套用所有限制中最嚴格的上限，分數保持不變。例如只做歷史驗證得到 910 分，原始評級為 A，最終最高 B。

| 驗證階段 | 該階段最低證據 | 評級上限 |
| --- | --- | --- |
| 歷史驗證 | 包含已檢視的歷史前推 | B |
| 獨立樣本外 | 獨立保留期間達 90 個日曆日及 30 筆完整交易 | A− |
| 前瞻驗證 | 凍結後新增期間達 180 個日曆日及 50 筆完整交易 | A+ |

獨立驗證須與凍結的策略及參數一致、對帳成功、凍結後才首次檢視，且沒有參與選案。跨界交易保留盯市損益，不列入完整筆數。已達標的驗證期間若淨利非正，最高 B。若費後獲利但 PF 低於 1.10，最高 B+。

| 其他評級上限 | 符合任一項即適用 |
| --- | --- |
| A− | 全期平倉 30 至 99 筆，或 F6、F7 仍未驗證 |
| B+ | G 低於 150 分、缺 DSR 或 PBO、未設風險預算、上限執行未驗證或失敗，或最大初始風險超過 3% |
| B | 參數未凍結、PBO ≥ 50%、初始風險超出預算或 5%、壓測回撤超過 25%、當下波動超出已測範圍，或 F2 至 F7 任一項失敗 |
| C | 最大初始風險超過 10%、壓測回撤超過 40%、模擬破產率 ≥ 5%、保證金試算超過權益，或 F1 失敗 |
| D | 最大初始風險超過 20%，或壓測回撤超過 60% |

F1 至 F5 缺少必要證據會暫緩核發總分。若只缺 F6 或 F7 的驗證，該項不給分，仍可核發總分。請查看 `summary.caps` 與 `summary.review_reasons`。**送人工審查須同時符合未取整總分至少 850、最終評級至少 A−、前瞻驗證達標、所有適用檢查通過，且無其他評級限制及未解警訊。**

## 7. 驗收與版本遷移

在儲存庫根目錄執行兩套測試，涵蓋命令列、安裝套件、重播核對與合成範例。[v4.1.0 驗收紀錄](docs/acceptance-v4.1.md)列出預期分數、異常案例及檔案指紋。

```powershell
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

- 舊成績請用當時的版本重現。[v4.0.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.0.0) 搭配[原驗收紀錄](docs/acceptance-v4.md)，[歷史範例](examples/README.md)使用 [v3.4.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v3.4.0)。
- 升級時保留舊報告，找回搜尋紀錄與原始行情，申報 `fitted`，登記參數改動後重建計畫。重播全部必要帳戶，包含複合情境。只改版本字串仍會缺少新版證據。
- 比較策略時，可在同一次評分傳入多份完整 JSON。命令列只會在兩者都有正式成績，且版本、分母與 `comparison_key` 相同時，分別對第一份計算分差。比對範圍包含帳戶、期間、行情、成本、規則、參數擾動與選案範圍。策略本身未變，僅評分政策改變也可能造成分差。

## 8. 參考來源與授權

下列 16 篇文獻與[來源索引](docs/README.md)提供績效衡量、統計及回測解讀的背景。五場跨度、5／60 場視窗、目標點數、倍率規則、配分、評級限制及範例費率均由本專案設定，尚未經跨市場校準。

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
