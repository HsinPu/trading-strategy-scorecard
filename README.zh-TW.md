# 交易策略評分卡 v4.4.0

[English](README.md) · [技能入口](skill/SKILL.md) · [版本紀錄](CHANGELOG.md) · [發布驗收](docs/acceptance-v4.4.md)

## 評分總結 · 合成範例

| 策略判定 | 正式分／1,000 | 百分制／100 | 最終評級 | 人工審查 | 案例 |
|---|---:|---:|---|---|---|
| 未通過 | 719.47 | 71.947 | B− | 不可送審 | [預設範例](skill/templates/metrics-example.json) |
| 通過 | 880.23 | 88.023 | A− | 可送審 | 高交易密度、逐窗重選 |

預設案例的**原始小計為 922.67 分**。雖然 42 次重播全部完成，壓測證據仍限制正式分數。第二例通過人工審查門檻。兩例可信度都是 100／100，但驗證條件不同，不能互相比排名。取得送審資格不代表可以直接交易。

使用自己的回測引擎、歷史行情及交易紀錄，對照定稿模型與逐窗前推帳。適用於單一商品及共用資金的多商品組合。先看判定，再追查扣分和上限，最後檢查策略在不同時期與波動環境下的表現。

[快速執行](#quickstart) · [四項改善](#changes) · [八項驗證](#checks) · [輸入](#inputs) · [壓測](#paths) · [配分](#points) · [判讀](#decisions) · [升級](#migration) · [參考來源](#sources)

<a id="quickstart"></a>

## 1. 重現兩種結果

使用 Python 3.10 以上及標準函式庫，在乾淨的儲存庫根目錄執行。如需安裝到代理，將整個 [skill 目錄](skill)放入該代理的技能目錄，命名為 `trading-strategy-scorecard`。前兩行輸出預設範例的文字與 JSON 報告。後三行建立另一組合成研究、查看計畫並評分。

```powershell
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --json
python -B -X utf8 skill/scripts/demo.py sample --nested --dense
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --plan
python -B -X utf8 skill/scripts/scorecard.py sample/full.json --json
```

以下用分檔重算同一組逐窗重選範例。每張 CSV 會取代完整的同名陣列。固定模式省略選案重播表。

```powershell
python -B -X utf8 skill/scripts/scorecard.py sample/settings.json --assets sample/assets.csv --bars sample/bars.csv --equity sample/equity.csv --trades sample/trades.csv --walk sample/walk.csv --stress sample/stress.csv --candidates sample/candidates.csv --stages sample/stages.csv --execution sample/execution.csv --scenarios sample/scenarios.csv --perturbations sample/perturbations.csv --challenges sample/challenges.csv --platform-costs sample/platform_costs.csv --selection-replays sample/selection_replays.csv --json
```

請使用新的 sample 目錄。下列第一行混合兩個比較條件不同的案例，預期回傳空排名。第二行重複同一案例，驗證並列名次。

```powershell
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json sample/full.json --json
python -B -X utf8 skill/scripts/scorecard.py sample/full.json sample/full.json --json
```

<a id="changes"></a>

## 2. v4.4.0 的四項改善

[計算規格](skill/references/transfer.md)與[程式碼](skill/scripts/transfer.py)只用前推帳計算兩項新增扣分和研究指標。這些門檻屬於專案研究規則，分數無法換算成未來獲利機率。

### 1 | 接近上限時保留分差

過去小計 760 分和 900 分的兩組策略，可能同時被限制在 749 分。新版保留原有上限，**在上限和扣分都相同時**，仍可看出原本的先後順序。若有否決或必要證據缺漏，仍不給正式分數及評級。

- 把 33 項未取整分數加總為 `S = summary.uncapped_score`，再扣掉下述跨期與波動扣分，最低取零，得到 `A = summary.adjusted_score`。
- 所有適用上限取最低值 `C = summary.ceiling`。無限制時 C 為 1,000。分數開始壓縮的位置為 `H = 0.9 × C`。
- A 不超過 H 時，正式分就是 A。超過時使用 `H + (A − H) × (C − H) / (1000 − H)`。直線連接 (H, H) 與 (1000, C)。沒有上限時，正式分維持 A。
- 正式分除以十得到百分制。先用未取整分數評級，再套用評級限制。即使正式分低於 C，也可在 `summary.capped_by` 查到造成壓縮的限制。

**預設範例。** 以完整精度從小計 922.6745 扣除 1.1733 和 50，得到 871.5013。延遲兩棒的壓測只留下定稿帳 26 筆、前推帳 24 筆，都低於 30 筆門檻。此時上限 749，起點 674.1，算出正式分 **719.47**，評級 B−。兩帳已交齊重播結果，成交樣本不足仍會限制分數。

### 2 | 衡量前推績效有沒有衰退

每筆前推平倉交易先算 `R = 費後損益 / 該筆初始貨幣風險`。依平倉時間排序，同一時間以交易 ID 排序。前半取 floor(n/2) 筆，其餘歸後半。例如 101 筆就分成 50 和 51 筆。計算時不讀取後段留出測試的報酬。

| 指標 | 算法 | 扣分公式 |
|---|---|---:|
| 保留率 P | 後半平均 R 除以前半平均 R | 25 × (1 − P) |
| 獲利窗口占比 W | 平均 R 為正的窗口數除以所有登記窗口數。空窗及打平均不計為獲利。 | 25 × (1 − W) |

保留率限制在 0 到 1。分母非正或缺少該組資料，保留率取零。後半改善不另加分。若平均 R 從 0.40 降到 0.20，四個窗口有三個獲利，合計扣 `12.5 + 6.25 = 18.75` 分。可查 `review.transfer.folds`、`early_r`、`late_r`、`time_loss`。這項檢查只反映開發期間的變化，仍須另外驗證未使用過的資料。

### 3 | 檢查市場波動擴張與收斂時的獲利能力

依商品及盤別分開計算每個已結束場次的相對波幅 `(最高價 − 最低價) / 開盤價`。訊號所在場全部排除。最近五場的中位數嚴格大於再往前六十場的中位數時，歸為擴張。較小或相等歸為收斂。使用相對波幅，可以避免單純價格尺度改變就改變分類。

多商品先分別判斷，再合併同類交易。未滿 65 個歷史場次的交易留在整體平均值，另列於 `unclassified`。每組得分比例為 `限制在 0 到 1 的組別平均 R 保留率 × min(1, 筆數 / 20)`。保留率分母為全前推平均 R。取兩組較低比例，計算 `state_loss = 50 × (1 − 較低比例)`，避免優勢行情掩蓋弱勢行情。

**算例。** 整體平均 0.30R，某組 10 筆平均 0.15R，所得比例為 0.5 × 0.5 = 0.25。另一組拿滿時扣 37.5 分。缺少一種狀態就扣足 50 分，因此獲利策略也可能因樣本不足被扣分。請一併查看 `review.transfer.regimes`、`review.real_high` 和合成壓測，分辨狀態轉換、實際高波動及極端情境。

### 4 | 為可比較的策略建立獨立研究排名

批次執行時，**每份**報告都取得正式分、使用現行版本與結構、同為千分制且 `comparison_key` 相同，才會輸出 `research_ranking`。任一案缺分或不可比較，整批排名回傳空陣列，可從 `comparisons` 查原因。單案可讀取 `review.transfer.research_index`。

1. 前推 R 總和扣除最多三筆最大的**正 R**，保留全部虧損，再除以原始交易筆數。
2. 用未刪減的交易計算下行均方根 `sqrt(mean(min(R, 0)²))`，分母最低取 0.1。
3. 將第一步結果除以第二步分母，數值由高到低排列，可能為負值。完全同值並列，例如兩組並列第一，下一組是第三。

若五筆 R 為 `[3, 2, 1, 0.5, −1]`，去掉前三大贏單後平均為 −0.1，下行均方根約 0.447。即使原本獲利，研究指標仍約為 −0.224。排名不改動正式分、評級或送審資格。比較後段前應先鎖定選擇方式。共用進場或先前看過的測試期，都會限制歷史比較能支持的結論。

<a id="checks"></a>

## 評分所需的八項證據檢查

[驗證規則](skill/references/review.md)分別影響細項、總分與送審資格。缺少必要回報可能無法給分。已完成但筆數過少的情境可能同時使該項歸零及限制總分。多個上限並存時取最低。例如只用歷史資料試了 10,000 組、兩輪篩選，又重用前推及壓測結果，套用其他限制前上限為 `799 − 40 − 25 − 25 = 709`。

### 1 · 驗證階段限制正式得分

先判否決，再判缺件。前兩者都沒有正式總分或評級。其餘依[新版公式](skill/references/transfer.md)從未取整的 33 項小計扣除兩項分數，按最嚴上限壓縮，再除以十顯示百分制。先按封頂後的分數判級，再套最嚴的評級限制。可信度獨立顯示。各種上限不累加扣分。

| 有效證據 | 上限 | 最高評級 |
|---|---:|---|
| 歷史資料，沒有合格獨立期間 | 799，再依第 2 項限分 | B |
| 獨立保留期至少 90 個日曆日及 30 筆 | 899 | A− |
| 合格前瞻期至少 180 個日曆日及 50 筆 | 1,000 | A+ |
| 任一達標驗證期淨利非正 | 799 | B |
| 達標驗證期淨利為正，有限 PF 低於 1.10 | 849 | B+ |

階段須同策略、同參數、未參與選案、封存後才首次揭露且帳務相符。起日須晚於 review_plan.used_through。前瞻期還須在封存後開始。按原始訊號計入，期初帶倉另記。填寫 validation 無法直接升級。只有前瞻合格、至少 850 分及 A−、所有執行項通過且沒有限制和待查事項，才可送人工審查。不得自動授權交易。

### 2 · 搜尋規模和重複使用

review_plan 記錄 mode、source、used_through、universe、training、batches。used_through 是最後用來設計選案程序或調整規則的 UTC 日期。每批列正整數 trials 和來源 source。筆數須對回 selection_audit.trials，批數為 max(1, rounds)。沒有查看驗證結果時仍登記初始搜尋。保留重複候選，另按既有方法計 DSR 與 PBO。

只要尚無合格獨立期間，即使缺候選日報酬、D2 和 D5 已是零，也採用下列上限。

```text
規模 = 10 × min(10, floor(log10(trials)))
歷史重用 = 25 × I(rounds ≥ 2 或 walk_reused)
壓測重用 = 25 × I(stress_reused)
歷史選案上限 = 799 − 規模 − 歷史重用 − 壓測重用
```

例如 10,000 筆試驗，兩批且使用過前推及壓測，上限為 709。歷史重用只計一次。這條上限與 D2、D5 的證據折扣各自記錄。試驗次數不等同獨立樣本數。[多重挑選與修正夏普比率](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf)說明選案偏誤的背景。

### 3 · 逐窗重做選案

| mode | 適用條件 | 評分 |
|---|---|---|
| static | 無擬合、單一固定模型、設計早於首測、無重用、至多一批 | 提交空的 universe、training 與 selection_replays，維持原 WFE 規則 |
| nested | 完整候選與選法於首測前確定，每個測試窗不超過 366 天 | 逐窗對回候選、勝者、訓練帳及測試帳後才可給 E2 |
| reconstruction | 舊版能還原實際規則，但無法逐窗重建當時的完整選案 | universe 及各窗 candidates 為空陣列。保留原始 WFE，E2 零分，最高 749／B−，限研究 |

內層只見訓練截止前的棒和已完整平倉的標籤。外層按選中的模型執行下一窗。逐年或更短窗均可。請參考[時間序列切分](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)及[巢狀驗證](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html)的概念。本實作依時間先後切分，不洗牌。

由受信任的來源引擎呼叫 [build_nested](skill/scripts/selection.py)。先填好 walk_spec.windows，每窗可先用佔位模型名。replay 只接收候選 ID 和該窗的獨立行情副本。deployment 回傳選中模型各模組的單獨和共用帳紀錄。將回傳的勝者 ID 寫回各窗後匯出計畫。實際外層績效要另外重播。不得從證據檔載入可執行函式。

- universe 要有全部試驗 ID，至少兩個且不重複。每窗候選均須在場。合資格者以每筆費後淨利最高者得選，同分取字串排序最前者，無合格者為 CASH。其他選法無法按此規則核對時採歷史重建。
- selection_replays 每列填 fold_id、model_id、source、prefix_id、candidates、active_modules、modules。prefix_id 取計畫 prefixes 於該訓練截止的 UTC 棒指紋。候選列為 model_id 和 trades。勝者合併帳須與訓練年化報酬反推的淨利相符。
- 同一筆前推成交的 fold_id、model_id、module_id 要與訊號所屬窗一致。候選漏交或缺窗不發總分。冒用模型、超過截止、修改已登記計畫或竄改勝者拒收。指紋僅驗內容，仍須人工確認原始引擎沒讀外部未來資料。

### 4 · 正式進場條件及共用帳

training 最低標準為 min_trades ≥ 16、min_pf ≥ 1.10、min_expectancy ≥ 0。可事前加嚴。每筆淨利均值須嚴格高於 min_expectancy，金額與帳戶同幣別。無虧損時 PF 留空，筆數和期望仍須達標。沒有成交不算合格。

- 每個啟用模組交 module_id、rule_id、trades、shared。rule_id 為 selection.rule_identity(model_id, module)。trades 以實際准入、停損、出場、成本單獨重播。shared 是共用資金和倉位後，依實際成交分配的子集。共用帳的 ID 不得重複，完整選案時須逐筆拼回勝者。
- 訓練交易填 trade_id、symbol、signal_at、entry_at、exit_at、units、gross、fees、slippage、pnl。成交額計費另附 turnover。模組兩帳還須填符合每個 features 邊界的實際觀測值。提交所有已啟用模組，沒有成交的模組也要交空陣列。
- D3 乘上兩帳最低範圍覆蓋率與各模組單獨重播的最低合格窗比率之較小者。分母為該模組啟用窗數。單獨或共用帳有任何不合格窗，最高 749／B−。單獨與共用的筆數、PF、淨利、平均淨利和合格狀態分列。

### 5 · 反向、交替與真實高波動

兩帳都須執行 path-inverse 和 path-rotation。每個商品各自依場次時間排序。前者全程反向，後者每五場切換，第一組保持原方向。第一根以原開盤為雙方基價，切換時以切換前最後一根的原始和合成收盤作為 P、S。

- 原方向報價為 S × 價格 ÷ P，反向報價為 S × P ÷ 價格。反向時交換高低來源，逐價按 tick 四捨五入。保留時間、跳空、交易限制。方向量隨價格反向交換。原引擎重算訊號與實際成交。不得把原帳損益改符號。
- 在各自有效區間檢查相鄰收盤變化是否真的反向。沒有任何反向變化最高 749／B−。任一路徑淨利非正或有限 PF 低於 1.10，最高 799／B。
- 真實高波動用訊號時已開場的盤別，取前一個已完成同盤的 (高 − 低) ÷ 開，相對再往前 60 個同盤資料排序第 45 個。前一場須為正且至少達該值，參照窗須有變化。暖身未滿列未知。每商品、每帳最少 max(30, ceil(該商品成交數 ÷ 5)) 筆。過少、淨利非正或有限 PF 低於 1.10，最高 799／B。保留交易 ID 以供追查。這組僅取原帳子集。

### 6 · 極端行情能否驗證

未交或雙向未達標屬缺件。實測資金不足仍直接否決。每帳情境至少 max(30, ceil(該帳基準成交數 ÷ 5)) 筆。一般情境和複合情境出現零筆或不足，保留總分且最高 749／B−，對應的 G2、G3 或 G4 依原規則歸零。參數變動由 E3 處理。單商品基本 14 個情境，加一組擾動的三條路徑和四個複合情境，雙帳共 42 次。

原始合成價先記最低價、非正棒數及首次出現，再以最小跳動保護引擎。無效路徑不給相應壓測分，最高 749／B−。目標波幅出現非正價時，原始命中數僅供診斷，缺少有效的雙向證據不發總分。若策略有固定價格上限，在 assets 登記 entry_ceiling。各情境收盤超過上限的棒占比達 90%，最高 749／B−。此占比只量測行情可用性，實際拒單筆數另查引擎。

### 7 · 近 30 及 50 筆

兩帳依 UTC 平倉時刻和交易 ID 排序。逐一滑動，保留首個失敗、最差淨利、最大回撤、最新窗與失敗次數。每窗從原始本金開始按費後已平倉淨利累加，另報高點回撤百分比。這項檢查只看平倉，盤中回撤仍依原分項查核。

每窗須淨利大於零，有限 PF 至少 1.10，最大金額回撤小於期初本金 10%。同一帳最新一種窗失敗最高 799／B，兩種皆失敗最高 749／B−。任一種筆數不夠最高 849／B+。過往警訊可追溯，只有最新窗觸發這項限制。重疊的窗不可視為獨立試驗。

### 8 · 平台成本

每商品 cost_spec.rates 填來回每單位的 fee 和 slippage，另可填 fee_bps 和 slippage_bps。各自應計額為固定金額 × units ＋ 對應基點 × 雙邊成交總額 turnover ÷ 10,000。核對固定帳、前推帳及訓練交易的 gross − fees − slippage = pnl，容差半個 unit 加數值誤差。gross 使用扣摩擦前的毛利，避免把已扣滑價的成交價重扣。缺帳不發總分，內部矛盾拒收。

| cost_spec.basis | platform_costs 證據 | 限制 |
|---|---|---|
| platform | 逐筆 trade_id、symbol、signal_at、entry_at、exit_at、units、gross、fees、slippage、pnl、source，對固定帳。alignment 的 clock、volume、roll 各填引擎和平台的兩個字串，比對時鐘、成交量定義與換月規則 | 一致才保留 F6 原查驗資格 |
| aggregate | 每期 start、end、trades、pnl、source。日期互斥，依 UTC 平倉日涵蓋每一筆 | 對齊仍最高 849／B+，F6 不給分 |
| assumed | 只有費率與來源，不附平台表 | 最高 849／B+，F6 不給分 |

已提交的對帳資料有差異，最高 749／B−。彙總筆數相同才可用 (毛利 − 平台淨利) ÷ units 總和推算等效成本。不能從年報倒推實際費稅或滑價拆分。跨期部分平倉須先還原一致的完整交易歸屬。

<a id="inputs"></a>

## 3. 在雙帳保留各模型當時可用的資料

從[空白設定](skill/templates/metrics-template.json)開始。評估前凍結規則、商品範圍、成本與選案歷程。時間統一為 UTC，逐日核對權益與完整交易。保留訊號、委託、進出時間、`stop_distance`、初始風險、口數、毛利、費稅及滑價。未知資料不可從範例代填。

定稿帳把最後選出的模型套回歷史。[前推帳](skill/references/walkforward.md)只在各窗訓練截止後啟用當時選出的模型。每筆交易對回[登記窗口](skill/scripts/walkforward.py)，兩帳按相同訊號日期比較。歷史重建與獨立保留資料分開記錄。詳見[計分規格](skill/references/scorecard.md)。

<a id="paths"></a>

## 4. 串接原回測引擎

1. 對研究資料執行 `--plan`，保留 `plan_id`、`walk_plan_id` 和行情識別碼。可參照[合成範例程式](skill/scripts/demo.py)的回報方式。
2. 依[重播手冊](skill/references/resilience.md)將產生的行情送回原引擎，重新產生訊號、委託、成交、成本、含倉權益與資金事件。前推帳從啟用後重新計算目標波幅的雙向命中次數。
3. 依原計畫識別碼交回[情境](skill/templates/scenarios-template.csv)、[參數擾動](skill/templates/perturbations-template.csv)及[挑戰測試](skill/templates/challenges-template.csv)。先比對 `dual.total_complete` 和 `dual.total_required`，再逐列查成交數與無效價格。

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

[17 條計分曲線](skill/scripts/anchors.py)在節點間線性內插，範圍外取端點。保留 33 項的完整精度，先依[第二節](#changes)扣分及壓縮，再判定評級。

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

對照 `summary.uncapped_score` 的細項小計與 `summary.score_caps` 的各項上限，實際限制分數的原因列在 `summary.capped_by`。先用未四捨五入的正式分數評級，再套用評級限制。依序檢查 `review.recent`、`review.real_high`、`diagnostics.deterioration` 與 `summary.live_decision`。只有 `manual_review` 代表可送人工審查。

<a id="migration"></a>

## 7. 從 v4.3.0 重建研究

用 [v4.3.0 標籤](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.3.0)及[前版驗收](docs/acceptance-v4.3.md)重現舊報告。版號會影響計畫識別碼，升級時先固定相同參數，重建計畫。對回行情、雙帳委託紀錄與 33 項成績後，才能判斷差異是否來自新規則。把開發及後段報酬分檔，使用同一段後續資料比較排名。

重新產生計畫、選案證據、平台對帳與引擎回報。只改版號無法通過驗證。僅比較同版本、同分母、`comparison_key` 相同且已取得正式分數的研究。保留 [v4.2.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.2.0) 與原[驗收紀錄](docs/acceptance-v4.2.md)。

舊報告沿用原版程式。可查 [v4.1.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.1.0) 及其[驗收紀錄](docs/acceptance-v4.1.md)、[v4.0.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v4.0.0) 及其[驗收紀錄](docs/acceptance-v4.md)，以及[歷史範例](examples/README.md)所用的 [v3.4.0](https://github.com/HsinPu/trading-strategy-scorecard/tree/v3.4.0)。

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
