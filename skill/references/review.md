# v4.4.0 的八項驗證規則

[English](review.en.md) · [33 項配分與資格](scorecard.md) · [重播手冊](resilience.md) · [合成範例](../scripts/demo.py)

適用於單商品及組合。先固定策略、成本、商品、時間、候選和參數，再登記情境。以下門檻是專案採用的研究政策。分數不表示獲利機率，反向行情也不預測未來。保留既有 33 項、1,000 分和資金不足否決規則。新資料不可只改版本號，須重新產生計畫和兩帳證據。

## 1 驗證階段限制正式得分

先判否決，再判缺件。前兩者都沒有正式總分或評級。其餘依[新版公式](transfer.md)從未取整的 33 項小計扣除兩項分數，按最嚴上限壓縮，再除以十顯示百分制。先按封頂後的分數判級，再套最嚴的評級限制。可信度獨立顯示。各種上限不累加扣分。

| 有效證據 | 上限 | 最高評級 |
|---|---:|---|
| 歷史資料，沒有合格獨立期間 | 799，再依第 2 項限分 | B |
| 獨立保留期至少 90 個日曆日及 30 筆 | 899 | A− |
| 合格前瞻期至少 180 個日曆日及 50 筆 | 1,000 | A+ |
| 任一達標驗證期淨利非正 | 799 | B |
| 達標驗證期淨利為正，有限 PF 低於 1.10 | 849 | B+ |

階段須同策略、同參數、未參與選案、封存後才首次揭露且帳務相符。起日須晚於 review_plan.used_through。前瞻期還須在封存後開始。按原始訊號計入，期初帶倉另記。填寫 validation 無法直接升級。只有前瞻合格、至少 850 分及 A−、所有執行項通過且沒有限制和待查事項，才可送人工審查。不得自動授權交易。

## 2 搜尋規模和重複使用

review_plan 記錄 mode、source、used_through、universe、training、batches。used_through 是最後用來設計選案程序或調整規則的 UTC 日期。每批列正整數 trials 和來源 source。筆數須對回 selection_audit.trials，批數為 max(1, rounds)。沒有查看驗證結果時仍登記初始搜尋。保留重複候選，另按既有方法計 DSR 與 PBO。

只要尚無合格獨立期間，即使缺候選日報酬、D2 和 D5 已是零，也採用下列上限。

```text
規模 = 10 × min(10, floor(log10(trials)))
歷史重用 = 25 × I(rounds ≥ 2 或 walk_reused)
壓測重用 = 25 × I(stress_reused)
歷史選案上限 = 799 − 規模 − 歷史重用 − 壓測重用
```

例如 10,000 筆試驗，兩批且使用過前推及壓測，上限為 709。歷史重用只計一次。這條上限與 D2、D5 的證據折扣各自記錄。試驗次數不等同獨立樣本數。[多重挑選與修正夏普比率](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf)說明選案偏誤的背景。

## 3 逐窗重做選案

| mode | 適用條件 | 評分 |
|---|---|---|
| static | 無擬合、單一固定模型、設計早於首測、無重用、至多一批 | 提交空的 universe、training 與 selection_replays，維持原 WFE 規則 |
| nested | 完整候選與選法於首測前確定，每個測試窗不超過 366 天 | 逐窗對回候選、勝者、訓練帳及測試帳後才可給 E2 |
| reconstruction | 舊版能還原實際規則，但無法逐窗重建當時的完整選案 | universe 及各窗 candidates 為空陣列。保留原始 WFE，E2 零分，最高 749／B−，限研究 |

內層只見訓練截止前的棒和已完整平倉的標籤。外層按選中的模型執行下一窗。逐年或更短窗均可。請參考[時間序列切分](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)及[巢狀驗證](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html)的概念。本實作依時間先後切分，不洗牌。

由受信任的來源引擎呼叫 [build_nested](../scripts/selection.py)。先填好 walk_spec.windows，每窗可先用佔位模型名。replay 只接收候選 ID 和該窗的獨立行情副本。deployment 回傳選中模型各模組的單獨和共用帳紀錄。將回傳的勝者 ID 寫回各窗後匯出計畫。實際外層績效要另外重播。不得從證據檔載入可執行函式。

- universe 要有全部試驗 ID，至少兩個且不重複。每窗候選均須在場。合資格者以每筆費後淨利最高者得選，同分取字串排序最前者，無合格者為 CASH。其他選法無法按此規則核對時採歷史重建。
- selection_replays 每列填 fold_id、model_id、source、prefix_id、candidates、active_modules、modules。prefix_id 取計畫 prefixes 於該訓練截止的 UTC 棒指紋。候選列為 model_id 和 trades。勝者合併帳須與訓練年化報酬反推的淨利相符。
- 同一筆前推成交的 fold_id、model_id、module_id 要與訊號所屬窗一致。候選漏交或缺窗不發總分。冒用模型、超過截止、修改已登記計畫或竄改勝者拒收。指紋僅驗內容，仍須人工確認原始引擎沒讀外部未來資料。

## 4 正式進場條件及共用帳

training 最低標準為 min_trades ≥ 16、min_pf ≥ 1.10、min_expectancy ≥ 0。可事前加嚴。每筆淨利均值須嚴格高於 min_expectancy，金額與帳戶同幣別。無虧損時 PF 留空，筆數和期望仍須達標。沒有成交不算合格。

- 每個啟用模組交 module_id、rule_id、trades、shared。rule_id 為 selection.rule_identity(model_id, module)。trades 以實際准入、停損、出場、成本單獨重播。shared 是共用資金和倉位後，依實際成交分配的子集。共用帳的 ID 不得重複，完整選案時須逐筆拼回勝者。
- 訓練交易填 trade_id、symbol、signal_at、entry_at、exit_at、units、gross、fees、slippage、pnl。成交額計費另附 turnover。模組兩帳還須填符合每個 features 邊界的實際觀測值。提交所有已啟用模組，沒有成交的模組也要交空陣列。
- D3 乘上兩帳最低範圍覆蓋率與各模組單獨重播的最低合格窗比率之較小者。分母為該模組啟用窗數。單獨或共用帳有任何不合格窗，最高 749／B−。單獨與共用的筆數、PF、淨利、平均淨利和合格狀態分列。

## 5 反向、交替與真實高波動

兩帳都須執行 path-inverse 和 path-rotation。每個商品各自依場次時間排序。前者全程反向，後者每五場切換，第一組保持原方向。第一根以原開盤為雙方基價，切換時以切換前最後一根的原始和合成收盤作為 P、S。

- 原方向報價為 S × 價格 ÷ P，反向報價為 S × P ÷ 價格。反向時交換高低來源，逐價按 tick 四捨五入。保留時間、跳空、交易限制。方向量隨價格反向交換。原引擎重算訊號與實際成交。不得把原帳損益改符號。
- 在各自有效區間檢查相鄰收盤變化是否真的反向。沒有任何反向變化最高 749／B−。任一路徑淨利非正或有限 PF 低於 1.10，最高 799／B。
- 真實高波動用訊號時已開場的盤別，取前一個已完成同盤的 (高 − 低) ÷ 開，相對再往前 60 個同盤資料排序第 45 個。前一場須為正且至少達該值，參照窗須有變化。暖身未滿列未知。每商品、每帳最少 max(30, ceil(該商品成交數 ÷ 5)) 筆。過少、淨利非正或有限 PF 低於 1.10，最高 799／B。保留交易 ID 以供追查。這組僅取原帳子集。

## 6 極端行情能否驗證

未交或雙向未達標屬缺件。實測資金不足仍直接否決。每帳情境至少 max(30, ceil(該帳基準成交數 ÷ 5)) 筆。一般情境和複合情境出現零筆或不足，保留總分且最高 749／B−，對應的 G2、G3 或 G4 依原規則歸零。參數變動由 E3 處理。單商品基本 14 個情境，加一組擾動的三條路徑和四個複合情境，雙帳共 42 次。

原始合成價先記最低價、非正棒數及首次出現，再以最小跳動保護引擎。無效路徑不給相應壓測分，最高 749／B−。目標波幅出現非正價時，原始命中數僅供診斷，缺少有效的雙向證據不發總分。若策略有固定價格上限，在 assets 登記 entry_ceiling。各情境收盤超過上限的棒占比達 90%，最高 749／B−。此占比只量測行情可用性，實際拒單筆數另查引擎。

## 7 近 30 及 50 筆

兩帳依 UTC 平倉時刻和交易 ID 排序。逐一滑動，保留首個失敗、最差淨利、最大回撤、最新窗與失敗次數。每窗從原始本金開始按費後已平倉淨利累加，另報高點回撤百分比。這項檢查只看平倉，盤中回撤仍依原分項查核。

每窗須淨利大於零，有限 PF 至少 1.10，最大金額回撤小於期初本金 10%。同一帳最新一種窗失敗最高 799／B，兩種皆失敗最高 749／B−。任一種筆數不夠最高 849／B+。過往警訊可追溯，只有最新窗觸發這項限制。重疊的窗不可視為獨立試驗。

## 8 平台成本

每商品 cost_spec.rates 填來回每單位的 fee 和 slippage，另可填 fee_bps 和 slippage_bps。各自應計額為固定金額 × units ＋ 對應基點 × 雙邊成交總額 turnover ÷ 10,000。核對固定帳、前推帳及訓練交易的 gross − fees − slippage = pnl，容差半個 unit 加數值誤差。gross 使用扣摩擦前的毛利，避免把已扣滑價的成交價重扣。缺帳不發總分，內部矛盾拒收。

| cost_spec.basis | platform_costs 證據 | 限制 |
|---|---|---|
| platform | 逐筆 trade_id、symbol、signal_at、entry_at、exit_at、units、gross、fees、slippage、pnl、source，對固定帳。alignment 的 clock、volume、roll 各填引擎和平台的兩個字串，比對時鐘、成交量定義與換月規則 | 一致才保留 F6 原查驗資格 |
| aggregate | 每期 start、end、trades、pnl、source。日期互斥，依 UTC 平倉日涵蓋每一筆 | 對齊仍最高 849／B+，F6 不給分 |
| assumed | 只有費率與來源，不附平台表 | 最高 849／B+，F6 不給分 |

已提交的對帳資料有差異，最高 749／B−。彙總筆數相同才可用 (毛利 − 平台淨利) ÷ units 總和推算等效成本。不能從年報倒推實際費稅或滑價拆分。跨期部分平倉須先還原一致的完整交易歸屬。

## 可重現測試

```text
python -B -X utf8 scripts/demo.py sample --nested --dense
python -B -X utf8 scripts/scorecard.py sample/full.json --plan
python -B -X utf8 scripts/scorecard.py sample/full.json --json
python -B -X utf8 -m unittest discover -s tests
```

使用[拆檔指令](scorecard.md#輸入順序)時，nested 及 reconstruction 另附 `--selection-replays sample/selection_replays.csv`。完整收據見 review、summary 和 dual。只有同版、同口徑且 comparison_key 一致才可比較兩案分差。
