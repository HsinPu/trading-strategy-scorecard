# 交易策略評分卡 v4.4.0

滿分 1,000。33 個細項先加總，再依[跨期、波動與排名規格](transfer.md)扣分並壓縮上限區間。先讀[八項證據與計分規則](review.md)或 [English](review.en.md)。可信度、資格判定、評級上限和送審結論各自保留。所有示範數據均為合成。

## 輸入順序

1. 從 [空白設定](../templates/metrics-template.json) 建立新案。先確認稽核事實、研究選案範圍、成本、撮合例外、帳戶及商品。禁止填入範例的通過值。未測保留 null 或省略。
2. 使用 Python 3.10 以上的標準函式庫。在技能目錄執行 `python -B -X utf8 scripts/demo.py sample`，可查看全部 JSON、拆檔設定和 CSV 欄名。完整範例為 [metrics-example.json](../templates/metrics-example.json)。
3. 備妥設定、商品和原始行情後用 `python -B -X utf8 scripts/scorecard.py sample/full.json --plan` 將計畫輸出到標準輸出。實際研究須替換自己的輸入。用來源引擎逐次重播，留存策略、參數、資料、觸價、成交與資金記錄。計畫雜湊僅核對內容。
4. 將重播併回資料後，用 `python -B -X utf8 scripts/scorecard.py sample/full.json --json`。省略 `--json` 查看文字。Python 從 scripts 匯入 `model.score(dict)` 產生相同物件。未通過格式檢查時 Python 拋例外，CLI 送出標準錯誤，結束碼 2。
5. 可拆成 CSV，與內嵌表取聯集。同鍵同內容只計一次，重複鍵衝突、非有限值、重複表頭、反向時間與錯配計畫均為錯誤。CSV 內的布林、陣列、數值、物件使用 JSON 字面值，空格位用空欄。識別碼及日期為純文字。禁止執行輸入內的程式。

```text
python -B -X utf8 scripts/scorecard.py sample/settings.json --assets sample/assets.csv --bars sample/bars.csv --equity sample/equity.csv --trades sample/trades.csv --execution sample/execution.csv --walk sample/walk.csv --stress sample/stress.csv --candidates sample/candidates.csv --stages sample/stages.csv --scenarios sample/scenarios.csv --perturbations sample/perturbations.csv --challenges sample/challenges.csv --platform-costs sample/platform_costs.csv --json
```

## 設定與記帳

| 類別 | 輸入及判定 |
| --- | --- |
| 版本 | version 為 4.4.0，schema_version 為 4，max_score 為 1000。策略與凍結參數用 strategy_id、params_id，帳戶用 account。source 指向可稽核資料。name 僅供顯示。 |
| 範圍 | start、end 為含首尾 UTC 記帳日期 YYYY-MM-DD。timezone 保存來源時區，所有事件時間用帶偏移的 ISO 8601，轉 UTC 後配對。商品交易場次依 start 與 session 分組，跨午夜不切盤。 |
| 金額 | currency 是整個資料包的共同幣別，金額須由來源端完成換匯。unit 是對帳容許的最小貨幣單位。capital 是正期初本金。benchmark_pp 是年化百分點。costs、sizing 填具體假設。 |
| 稽核 | costs_included、lookahead_checked、has_oos、params_frozen、rules_clear、known_bias 由可查證事實確認。frozen_at 為版本凍結時間。validation 記錄聲明，實際階段由證據重算。warnings 列未解除問題。 |
| 成交 | fill_rule 支援 next_open、next_bar_open、next_close、mixed_next_bar、event、same_close。混合撮合須填 fill_details，記錄結算、延遲與限價例外。同收盤成交否決。 |
| 帳戶 | base_shortfall 為原引擎資金不足，確認時附 first_shortfall_at。保證金試算與現金限制另見 F1。 |

下列每組表名皆可直接加兩個連字號當成 CLI 參數。重播表可重複匯入。每份輸入沿用同一份帳戶、單位和期間，禁止跨幣別併表。

| 表 | 欄位與驗收 |
| --- | --- |
| equity | date、equity、flow、open_pnl。首列是起始日前一天的本金，逐日無缺口。flow 為該日淨入金，open_pnl 為當日未平倉損益水位。使用扣累計金流的固定本金帳計日報酬，不套用外部資金的投資績效口徑。 |
| intraday | at、equity。合併原日終與盤中含倉權益，假定當日金流已先發生。同步重算最大回撤、最長未回高月數、Calmar、G3 的兩個分母。保留原日終結果。 |
| platform_costs | 固定帳平台逐筆或分期對帳。使用 [CSV 範本](../templates/platform-costs-template.csv) 與 cost_spec，詳見[成本](review.md#8-平台成本)。 |
| selection_replays | 每個訓練窗提供行情指紋、候選、正式模組單獨與合併帳。使用 [CSV 範本](../templates/selection-replays-template.csv)。 |
| trades | trade_id、symbol、signal_at、order_at、entry_at、exit_at、pnl、gross、units、fees、slippage、risk、regime、classified_at。有成交額費率時另填 turnover。每筆完整平倉一列，拆單先按交易合併。pnl 已扣費，fees 用於核對，risk 為實際成交的正初始風險金額。 |
| perturbations | 每個擾動填唯一 variant、scope（deployment 或 training）、change。部署擾動必填，需訓練的策略亦須列重訓。完整申報範圍應能對回研究紀錄。 |
| challenges | 以 parent_id 對應原行情或極端情境。逐筆、權益、資金、成本、雙邊延遲等見[重播規格](resilience.md)。 |
| candidates | date 加每個候選的每日小數報酬。須含受評路徑。DSR 保留試驗次數，PBO 用相異路徑，8／10／12／14 區塊並列，12 區塊計分。 |
| walk | train_end、start、end、is_cagr、oos_cagr。訓練先於測試，測試窗不重疊。以天數加權對數成長還原訓練與測試年化值，再計 WFE。CAGR 是小數。 |
| stress | kind、variant、net、pf、source。parameter 須逐一對回原行情擾動的淨利及有定義的 PF，沒有虧單時 PF 可留空。cost 需 1.5x 及 2x 原引擎重撮。 |
| stages | stage_id、strategy_id、params_id、start、end、first_seen_at、unused、source。untouched 與 forward 各自一段，不重疊。版本吻合、凍結後首次使用、未參與選案、對帳成功才具備資格。前瞻資料須在凍結後新增。 |
| execution | scope、check、result、source。每個商品用自己的 symbol 作範圍，共用帳用 @account。result 為 true、false、null。缺出處視為未查驗。 |
| assets、bars、extra、scenarios | 詳見[重播與風險規格](resilience.md)。同一計畫的目標情境也可以 --target-runs 匯入。 |

全期及各階段核對「期末含倉權益 − 期初含倉權益 − 淨入金」等於「已扣費平倉損益 ＋ 未平倉損益變動」。報告列實差、容許差及是否通過。全期對不上時先待補。跨界單保留金額及暴險，不進驗證期完整筆數。以 UTC 日曆日及同段有效交易同時達標判斷，獨立保留樣本 90 日 30 筆，前瞻 180 日 50 筆。已檢視的歷史前推仍歸歷史。

## v4.4.0 雙帳評分

以下是通用研究規則。門檻屬評分政策，無法推算未來獲利機率。以訓練及可交易時間確定分窗，不得按事後盈虧切分。欄位範例見[英文規格](walkforward.md)和[產生器](../scripts/demo.py)。

### 先登記，後重播

1. 固定帳沿用最外層，記錄選案過的定稿模型。另填 `walk_spec.source` 及 `volatility_source`，指向每次截斷訓練和下單前波動的原始證據。至少兩個連續的 windows，逐窗填字串 fold_id、model_id、train_end、start、end，日期與 walk 一一相符，末窗須到評估末日。模型可固定。每個標籤都要在該訓練截止日前可知。實體截斷重訓並比對模型與逐筆結果。
2. modules 事先登記每個獨立進場模組的 id 和 bounds。逐欄指定含端點的 min、max 或字串清單 values。需訓練者不可省略範圍，固定規則可用空物件。範圍是可稽核的訓練資格，無法證明聯合分布一致。
3. 兩本帳的 trades 均加 module_id、features、observed_at、stop_distance、volatility。features 與該模組 bounds 的欄位須完全相同，observed_at 不得晚於送單。距離與波動為同單位正數。無明確停損者須先證明等價初始風險距離的換算，無法證明就留缺。前推帳另依原訊號日填 fold_id，跨窗原倉沿用原模型。日期以 UTC 記帳。
4. `walk_account` 內填 plan_id（用 walk_plan_id）、source、trades、equity、stress、base_exposures、base_shortfall、必要時 first_shortfall_at，以及完整 scenarios、challenges。前推帳從第一個測試窗開始，前一天設原本金。含倉重評需兩帳都有 intraday，可分用 --intraday 與 --walk-intraday。每窗測試 CAGR 用扣金流並計浮損變化的窗內淨利除以原本金，按 365.25 天年化。逐窗對回權益與成交，容許差額為 unit。
5. 兩帳共用商品、執行清單與行情，槓桿分別計算。計畫雜湊只能核對登記內容，須另查實際採用的模型、訂單與截檔。缺必要證據不給總分，任一帳觸發否決優先。

### 雙帳基礎規則

| 改動 | 公式與取值 |
| --- | --- |
| 前推為主 | A–C、D1、D3、D4、E4–E6 取 walk_baseline。D2、D5 使用固定帳候選池並保留選案折扣。 |
| 績效衰退 | E2 取全窗 WFE 與逐次移除一組訓練及測試窗後 WFE 的最小值套曲線，剩餘訓練年化非正時該次取 0。再乘同測試期間按訊號日配對的費後淨利及每筆淨利兩種保留率較小值。各為 clip(前推 ÷ 定稿)，分母非正計 0。歷史重建另將 E2 設為 0。 |
| 雙帳壓測 | 普通與極端 E3 各取較低，G1 取較低，G2、G3 每級比較合計後同取較差一帳，G4 四類分別取最低。G5 見下。F1 兩帳保證金均須通過。 |
| 訓練覆蓋 | D3 的前推 SQN 曲線分乘兩帳最小的範圍內成交占比及各啟用模組中最低的訓練合格窗比率兩者中較小值。空模組取 0，覆蓋不足 100% 最高 B。 |
| 停損與波動 | 兩帳依模組及商品各按事前波動、交易 ID 排序，首尾各取 floor(N/3) 筆。令 L、H 為兩組「停損距離 ÷ 波動」的中位數。G5 取兩帳風險漂移分較低者乘所有組最小的 min(L/H,H/L)。不足三筆或波動完全相同的組別取 0。 |
| 進場模組 | E1 原正報酬窗占比曲線分乘最弱前推模組的獲利窗占比，空窗計未獲利。模組前推少於 30 筆、淨利非正或有定義的 PF 低於 1.10，該模組係數取 0。係數為 0 時最高 B。 |
| 後續失效 | 已符合資格的獨立樣本外或前瞻期打平或虧損，總分最高 799、最高 B。仍獲利但 PF 低於 1.10，最高 849、最高 B+。揭露 summary.uncapped_score 、adjusted_score 和 score_caps，以最嚴上限壓縮。沒有達標的後續觀察不套數值上限，保留驗證階段限制。 |

報告同列雙帳、前推分窗和模型、移除各窗後的效率、兩種保留率、每模組的筆數與費後成績、訓練範圍外成交、停損尺度及限制原因。重播以 dual.total_complete / dual.total_required 為準。舊報告保留原版本，版本或資料範圍不同的分數不可直接排名。

## 選案及重訓稽核

設定 `fitted` 表示凍結參數前有無估計模型。所有策略須申報 `selection_audit`，以實際搜尋日誌核對。缺資料保留未知，沒有完整申報就不核發總分。

| 欄位 | 定義 |
| --- | --- |
| rounds | 參考同一歷史驗證期間表現後，決定取捨或改案的批數。沒有查看為 0，一次固定批次為 1，非負整數。重跑相同輸入對帳不增加批數。 |
| walk_reused | 布林值。是否把歷史前推結果拿來篩選或改案。 |
| stress_reused | 布林值。是否把壓測結果拿來篩選或改案。 |
| trials | 含既往設定及重複路徑的正整數試驗總數。有 candidates 時須等於其報酬欄數。 |
| source | 能查閱搜尋次序、入選條件、淘汰及重複試驗的紀錄出處。 |

D2、D5 各按原曲線先算原分，再各乘 `1 − 0.25 × I(rounds ≥ 2 或 walk_reused) − 0.25 × I(stress_reused)`。I 表示條件成立時為 1。反覆使用歷史與前推屬同一筆扣分。假設兩個面向都被用於選案，原本合計 60 分只保留 30 分。這是評分政策，不改 DSR、PBO、可信度或驗證期資格。不可藉此解除已知偏誤否決。資料是否確實未被看過，仍須人工核對。

## 33 項配分

| 編號 | 項目 | 分數 | 欄位或規則 |
| --- | --- | ---: | --- |
| A1 | 年化超額報酬 | 50 | excess_return_pp |
| A2 | 每筆淨期望值 | 40 | expectancy_r |
| A3 | 獲利因子 PF | 30 | profit_factor |
| B1 | 最大回撤 | 70 | max_drawdown_pct |
| B2 | 回撤持續時間 | 40 | drawdown_duration_months |
| B3 | 最差單月 | 35 | worst_month_pct |
| B4 | 連續虧損 | 35 | max_losing_streak |
| C1 | 夏普比率 | 40 | sharpe |
| C2 | 索提諾比率 | 30 | sortino |
| C3 | 卡瑪比率 | 30 | calmar |
| D1 | 交易樣本數 | 15 | trades |
| D2 | 修正夏普比率 DSR | 30 | dsr |
| D3 | 系統品質 SQN | 15 | sqn |
| D4 | 移除前三大贏單 | 30 | top3 |
| D5 | 過度擬合機率 PBO | 30 | pbo |
| E1 | 前推獲利比例 | 40 | walk_forward_positive_ratio |
| E2 | 前推效率 WFE | 25 | wfe |
| E3 | 參數敏感度 | 35 | 兩帳 sensitivity |
| E4 | 成本增加 | 30 | costs |
| E5 | 市場環境 | 25 | regimes |
| E6 | 蒙地卡羅模擬 | 25 | mc_dd95_pct |
| F1 | 可用資金 | 20 | capital |
| F2 | 市場或持倉風險 | 20 | market |
| F3 | 成交延遲 | 20 | delay |
| F4 | 交易限制與曝險 | 10 | exposure |
| F5 | 資料與市場中斷 | 10 | data |
| F6 | 原生平台 | 10 | native |
| F7 | 模擬交易 | 10 | paper |
| G1 | 單筆計畫風險及實際超損 | 40 | planned_and_realized_risk |
| G2 | 波動適應能力 | 50 | volatility_adaptation |
| G3 | 回撤承受能力 | 60 | reverse_stress |
| G4 | 跳空、執行及複合壓測 | 30 | gap_execution_and_compound |
| G5 | 風險漂移 | 20 | risk_drift |

A 至 E 的 17 條曲線保留 [anchors.py](../scripts/anchors.py) 的原始 95 個節點。區間內線性內插，外側取端點，再按各項滿分換算。B3 取跌幅絕對值。E3 依同一行情內的費後淨利變幅，分別取原行情最差值（15 分）與所有極端重播最差值（20 分）。計算細節見[重播規格](resilience.md)。中途不取整。以下 clip 一律截在 0 至 1。

- D4 用正基準 B 扣掉最多三筆正贏單，不重撮。30 × clip(剩餘淨利 ÷ B ÷ 0.8)。
- E4 各次 PF ≥ 1.10 才得分。1.5 倍上限 10 分，2 倍上限 20 分，各乘 clip(該次淨利 ÷ B)。
- E5 先宣告 regimes 至少三個相斥市況，每筆須在訊號前或當時完成分類。25 × 費後獲利且至少 30 筆的組數 ÷ 全組數。空組留在分母。
- E6 在 simulation 設 runs、seed、maintenance 金額。依交易次序做 1、5、10 筆區塊重抽，單筆版本計分。DD95 的 0、15、30、50、75% 對應 1、1、0.75、0.25、0，線性內插。此值乘 25，再乘 0.5 加四項補分的總和。DD99、虧損率、破產率、資金不足率的補分分別為 0.2、0.1、0.1、0.1 乘以 clip(1 − 觀測值 ÷ 對應門檻)，門檻依序為 100%、20%、5%、10%。
- F1 至 F7 每項全部適用範圍均通過才取滿分。generic、stocks、txf、crypto_spot、crypto_perp、intraday、portfolio 的檢查清單見 [margin.py](../scripts/margin.py)。現股當沖使用 stocks 搭配 intraday 特性，保留現金限制。多商品自動併入共用資金、聯合回撤與相關性。可用 checklist(m) 列出所有範圍和欄名。
- G 共 200 分，按[壓測規格](resilience.md)重播。兩帳各自計算後合併。

## 資格、上限與判讀

確認費用未計、存在已知偏誤、無前視稽核未通過、規則不明、沒有樣本外、沒有驗證、同收盤成交、少於一年、少於 30 筆、PF 低於 1.10、期望值非正、原帳高點回撤超過 50%、已核實全期費後淨利非正、任一帳實測資金不足或權益耗盡，均否決。必要資料缺失先列待補。否決優先，缺項仍列。格式錯誤須修正後重送。

| 未取整下限 | 950 | 900 | 850 | 800 | 750 | 700 | 650 | 600 | 0 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 原始等級 | A+ | A | A− | B+ | B | B− | C+ | C | D |

歷史最高 B，獨立保留樣本最高 A−，前瞻最高 A+。達標驗證期的費後淨利非正時最高 B。評級上限同時取最低，數值上限合併[新版限制](review.md)與前述後續失效規則。

| 最高評級 | 觸發條件，符合任一項即適用 |
| --- | --- |
| A− | 全期 30 至 99 筆有效平倉，或 F6 原生平台、F7 模擬交易仍有未驗證項目 |
| B+ | G 低於 150 分、缺 DSR 或 PBO、未設單筆風險預算、G1 上限執行未驗證、最大單筆初始風險超過 3%，或已達最低樣本的驗證期費後獲利但 PF 低於 1.10 |
| B | 參數未凍結、PBO 達 50%、超過事前風險預算、最大單筆初始風險超過 5%、壓測回撤超過 25%、當下波動超出已測範圍，或 F2 至 F7 任一實測失敗 |
| C | 最大單筆初始風險超過 10%、壓測回撤超過 40%、蒙地卡羅破產率達 5%、保證金試算超過權益，或 F1 實測未通過但未確認資金不足 |
| D | 最大單筆初始風險超過 20%，或壓測回撤超過 60% |

缺 DSR、PBO、F6、F7 或 G1 執行查驗，只把對應貢獻設為零，保留原值未知。未知和已測失敗分列。可信度另計 100 分。統計證據 15 欄占 30、全部事前情境完成比例（dual.total_complete / dual.total_required）占 10、7 項執行的證據完整度占 20、凍結 10、前推樣本每 10 筆 1 分最高 10、階段 5／15／20。已測失敗也算有證據。缺選案稽核時 DSR、PBO 不列入統計覆蓋，缺完整 E3 時參數敏感度不列入。execution 的 source 省略、null 或空白均視為未查驗。

只有 scored 且總分至少 850、最終至少 A−、前瞻達標、所有適用執行查驗通過、無任何額外限制或待解警訊，才可交人工審查。其餘按原因回報 not_ready 或 insufficient_evidence。任何輸出都不授權交易。

先列 `summary.scope`、`capped_by`、`review` 的選案、逐窗訓練、平台成本、情境品質、真實高波動與兩帳滾動警訊。結果須列 `baseline.selection_audit` 的原始分、扣分及來源，`baseline.sensitivity` 的最差情境與失格組，`resilience.actual_risk` 的計畫分與三項最差值，以及 `resilience.g4_points`、`worst_g4` 與 `challenges` 的各項證據。v4.0.0 的原始成績保留於該版本。禁止只改 version 沿用舊情境或跨版本產生可比分差。

## 評分總結

每次回覆和書面報告都從「評分總結」開始。標題列明策略、期間與評分卡版本。多策略時增加「策略與期間」欄，每個策略各列一行，保留輸入順序，之後才逐一說明。下表為合成範例。

| 策略判定 | 正式得分（滿分 1,000） | 百分制（滿分 100） | 最終評級 | 實盤人工審查 |
|---|---|---|---|---|
| **未通過（待補驗）** | **749** | **74.9** | B− | 不可送審 |

內附合成範例在兩棒延遲時交易筆數不足。即使其他項目表現好，仍受壓測限制。

緊接著用一句話說明主因。優先列否決原因，再列缺少的證據或未達的條件。若資金不足且有紀錄，列出情境、首次觸線時間、當時權益、資金線及缺口。另起一行標示驗證階段及「驗證可信度」，再列各層、細項、原始等級、評級限制與查核依據。

- 判定只指能否送人工審查。僅 `summary.live_decision = manual_review` 顯示「通過／可送審」，不授權交易。
- `status = scored` 時，兩種分數及最終評級取自 `summary.overall_score`、`max_score`、`score_percent`、`quality_grade`。若為 `not_ready`，列「未通過／不可送審」。若為 `insufficient_evidence`，列「未通過（待補驗）／不可送審」。兩者都保留實際成績。判斷門檻用未取整結果。
- `status = veto` 時，列「未通過／取消計分／取消計分／不予評級／不可送審」。有缺項時仍以否決為主。
- `status = incomplete` 時，列「待補資料／尚無總分／尚無總分／尚未評級／不可送審」。輸入格式錯誤則直接列出錯誤，暫無判定。
- 未核發總分時僅保留可驗證細項，不排序，也不以零分、局部加總、縮減壓測或可信度代替。

## 來源

以下資料提供指標與驗證方法的背景。配分與門檻屬本專案規則。

- Stratifyre — [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/)
- CME Group — [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html)
- TraderEdge — [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy)
- TraderEdge — [What Is EdgeScore?](https://traderedge.app/blog/what-is-edgescore)
- StrategyQuant — [Ranking (Fitness)](https://strategyquant.com/doc-new/ranking/)
- QuantMonitor — [System Quality Number (SQN)](https://quantmonitor.net/system-quality-number-sqn/)
- Quant Memo — [Walk-Forward Efficiency Ratio](https://quantmemo.com/concepts/walk-forward-efficiency-ratio)
- Portfolio Lab — [Deflated Sharpe ratio](https://portfolio-lab.net/knowledge/deflated-sharpe-ratio)
- Bailey, Borwein, López de Prado & Zhu — [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf)
- Bailey & López de Prado — [The Deflated Sharpe Ratio](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf)
- Harvey & Liu — [Evaluating Trading Strategies](https://www.stat.berkeley.edu/~aldous/157/Papers/harvey.pdf)
- BlockWest — [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained/)
- QuantPower — [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics)
- Wikipedia — [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio)
- ml4trading — [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/)
- Investopedia — [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp)

註：權重、錨點、否決條款、profile 與等級線為本專案研究預設。
