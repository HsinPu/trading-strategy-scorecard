# Changelog · 版本紀錄

## v4.4.0

- [Four changes](README.md#changes) preserve score differences near ceilings, measure walk-forward decay, test expansion and contraction, and rank comparable studies separately. Rebuild both account plans. See [acceptance](docs/acceptance-v4.4.md).
- [四項改動](README.zh-TW.md#changes)保留上限附近的分差、衡量前推衰退、檢查波動擴張與收斂，並提供獨立研究排名。原有 33 項配分不變，須重建雙帳計畫。

## v4.3.0

- [Eight evidence checks](skill/references/review.en.md) cover validation ceilings, search reuse, nested selection, deployed samples, market direction and volatility, stress coverage, recent outcomes and platform costs. Regenerate both ledgers and plans. The 33 weights are unchanged.
- [八項改進](skill/references/review.md)涵蓋驗證上限、選案重用、逐窗重選、正式條件樣本、方向與波動、極端覆蓋、近期表現及平台成本。保留 33 項配分，須重建雙帳和壓測計畫。見[驗收紀錄](docs/acceptance-v4.3.md)。

## v4.2.0

- The walk-forward ledger supplies the main performance scores. Matched net and per-trade retention and leave-one-window-out efficiency adjust E2. Both accounts must complete every stress replay.
- D3 checks training eligibility on actual orders. G5 measures stop distances relative to known volatility. E1 checks the weakest entry module across windows. Qualifying validation failures cap official points at 799 or 849.
- 前推帳主評，定稿帳保留供對照。按共同期間的淨利與每筆保留率、逐次移除一窗的效率計 E2。兩帳均須完成全部必要壓測。
- D3 核對成交是否落在訓練範圍內，G5 檢查停損與事前波動的比例，E1 檢查最弱進場模組。合格後續驗證失效時正式分數最高 799 或 849。
- Rebuild the manifest with `walk_spec` and submit `walk_account`. 舊報告沿用原標籤，升級須補齊雙帳重播證據。
- [English](README.md#changes) · [繁體中文](README.zh-TW.md#changes) · [Acceptance](docs/acceptance-v4.2.md)

## v4.1.0

- Repeated historical or walk-forward selection and reuse of stress results reduce D2 and D5. E3 tests deployed parameters and applicable retraining on matched regular and extreme prices.
- G1 now measures realized loss overruns. G4 includes doubled all-in costs with delayed entry and exit in both extreme market families. Missing mandatory replays withhold the official result. Actual funding vetoes apply to all registered accounts.
- 新增選案稽核、參數登記、複合重播與逐筆成本延遲欄位。維持 33 項及 1,000 分。舊成績請使用原始版本重現，升級需重建計畫。
- [English](README.md) · [繁體中文](README.zh-TW.md) · [Acceptance](docs/acceptance-v4.1.md)

## v4.0.0

- Breaking input and output change. Use [v4 evidence](skill/references/scorecard.md) and a complete manifest. Preserve old results with their original release.
- 33 items, 1,000 points, nine grades and independent coverage. Missing mandatory evidence and actual funding vetoes preserve verified components. Compare scoped results only.
- 兩組波動各 55 分。新增百分比換算、組合逐商品與聯合壓測、雙向驗證、分階段樣本及資金對帳。高分仍須通過送審條件。
- [English](README.md) · [繁體中文](README.zh-TW.md)

## v3.4.0

[English guide](README.md) · [繁體中文說明](README.zh-TW.md) · [Changes since 3.3.0](https://github.com/HsinPu/trading-strategy-scorecard/compare/v3.3.0...v3.4.0)

### 目標波幅壓測

- 新增 [target.py](skill/scripts/target.py)。每場開盤前，取過去連續五場的最高價減最低價，依指定的五個目標點數產生各場倍數。原自適應計畫保留日夜分組的 5／60 場算法。
- 由原引擎重播，按照逐棒收盤相對起算價的變動分別記錄上漲與下跌。跨場保留起算價，每次達標只算一次。用 `--target-plan` 和 `--target-runs` 匯入。兩種計畫的原始場次必須對齊，各自核對 `plan_id`。
- 目標組啟用後，G2、G3 各將 3 分平分給兩組。G1、F1、評級限制與資金否決一併檢查目標情境。G 層覆蓋項目從 19 增至 24。沒提供目標資料時保留原配分，報告標記未測。
- 兩版 README 加入跨場漲跌 20,000 點的演算、合成資料計分和資金不足否決範例。保留原有 16 篇文獻、存檔與期交所資料。

### Point-target stress

- [target.py](skill/scripts/target.py) schedules five point targets using the high-to-low span of the previous five consecutive sessions. Adaptive levels still use separate 5/60 histories per session group.
- Replay each path in the source engine. Carry the pivot across sessions and count one move per crossing close in the observed direction. Submit `--target-plan` with `--target-runs`. The schedules must agree on the original sessions and each batch must reference its own plan.
- With targets, G2 and G3 each split three points equally between the two sets. Target evidence also feeds G1, F1, grade ceilings and capital vetoes. G coverage expands from 19 to 24 items. Omitting targets preserves previous weights and leaves the test unobserved.
- Both guides walk through a 20,000-point rise and fall, a scored synthetic batch and a funding veto. All 16 publications, local archives and exchange references remain available.

## v3.3.0

[English guide](README.md) · [繁體中文說明](README.zh-TW.md) · [Changes since 3.2.0](https://github.com/HsinPu/trading-strategy-scorecard/compare/v3.2.0...v3.3.0)

### 逐場波動壓測

- [adaptive.py](skill/scripts/adaptive.py) 從原始場次高低點差建立倍數表。每個盤別分開計算最近 5 場與再前 60 場的波幅中位數 R 和 B。等級 k 的實際倍數為 `1 + (k−1) × min(2, max(0.25, B/R))`。前 65 場或中位數為零時沿用 k。當場資料於倍數確定後才加入歷史。
- 按表在原引擎重播，搭配 [十一欄情境表](skill/templates/scenarios-adaptive.csv) 和 `--volatility-plan` 匯入。重建計畫後，核對每列識別碼。`volatility_schedule` 分別列出盤別統計、真正的倍數分布與 `range_limit`。超界檢查採最高有交易等級的跨場最小倍數。
- 1.5、2、3、5、10 改以壓力等級表示，配分與回撤門檻維持原設定。無識別碼的固定倍數結果仍可讀。比較新舊方法時，使用相同策略、期間和成本分別重播。固定組和自適應組分開保存。
- 兩份 README 重新編排，保留 16 筆文獻、全部存檔與兩份期交所資料。新增日夜盤合成範例，涵蓋暖身、兩種波幅、額外等級 4 及回撤首次觸及。

### Session-based volatility stress

- Build a plan from the original high-low ranges for each group. The median of the latest five completed sessions is R. The median of the previous 60 is B. Level k becomes `1 + (k−1) × min(2, max(0.25, B/R))`. Use k during the first 65 sessions or when a median is zero. Each range enters history after its own factors are set.
- Replay in the original engine. Supply the eleven-column CSV and `--volatility-plan` together. The CLI recomputes the plan and checks each row identifier. `volatility_schedule` reports group counts, factor distributions and the common upper bound. The bound is the minimum factor across sessions at the highest traded level.
- The five stress levels, weights and drawdown thresholds retain their scoring roles. Untagged fixed runs remain readable. Keep controls and adaptive reruns separate under matching strategy, period and cost assumptions.
- Both guides retain the 16 publications, local archives and two exchange references. New [synthetic ranges](examples/adaptive-ranges.csv) and [paired outcomes](examples/adaptive-scenarios.csv) demonstrate warmup, separate histories and a drawdown crossing at extra level 4.

## v3.2.0

[English guide](README.md) · [繁體中文說明](README.zh-TW.md) · [壓測手冊](skill/references/resilience.md) · [Stress guide](skill/references/resilience.en.md) · [Changes since 3.1.0](https://github.com/HsinPu/trading-strategy-scorecard/compare/v3.1.0...v3.2.0)

### 升級要點

七層總分仍為 100 分，F 占 10 分，G 占 15 分。請用同一版本與同一批情境比較各策略。

- 波動必測 1.5、2、3、5、10 倍。G2 每個測點 0.6 分。G3 從基準累計檢查兩種回撤，每關 0.6 分，門檻依序為 10%、20%、30%、30%、30%。中途加測的觸及紀錄仍有效。G 層可信度改為 19 項證據分配 10 分。
- `txf`、`intraday`、`crypto_perp` 必須補上 `risk_control.margin_stress`。情境 CSV 新增 `entry_leverage`、`holding_leverage`，須成對填寫。原始或維持保證金試算超過權益時 F1 失敗，評級最高 C。實測資金不足仍直接否決。舊七欄及八欄檔案可讀，缺證不補分。
- 任一波動測點的兩種回撤超過 25%、40%、60%，評級分別最高 B、C、D。最大單筆初始風險超過 10%、20%，分別最高 C、D。目前波動高於有交易的最高測點時，最高 B 且須補測。
- 中英文 README 改按實際操作順序編排，列出架構、資料格式、分項配分、評級與實盤判定，保留原有 16 筆文獻和存檔，另列臺灣期貨交易所的兩份規格。

### Upgrade notes

The seven layers still total 100 points. Execution retains 10 points and stress testing retains 15. Compare strategies on one scoring version with matched scenarios.

- Run 1.5×, 2×, 3×, 5× and 10×. Each G2 test and G3 checkpoint earns up to 0.6. The cumulative G3 thresholds for both drawdown measures are 10%, 20%, 30%, 30% and 30%. Intermediate crossings still count. G coverage now allocates ten points across 19 observations.
- For `txf`, `intraday` and `crypto_perp`, supply `risk_control.margin_stress` and the paired scenario columns `entry_leverage` and `holding_leverage`. Projected initial or maintenance margin above equity fails F1 and caps the grade at C. A confirmed funding shortfall still vetoes scoring. Older seven- and eight-column files parse, with missing evidence identified.
- At any volatility level, drawdown above 25%, 40% or 60% caps the grade at B, C or D, respectively. Peak initial risk above 10% or 20% caps the grade at C or D. Current volatility beyond the highest active test limits the grade to B and requires revalidation.
- Both READMEs now follow the review workflow, from architecture and input formats through scoring and the final decision. They include 16 original references with repository copies and two Taiwan Futures Exchange sources.

### 合成範例 / Synthetic examples

| Input / 輸入 | F | G | Total / 總分 | Grade / 評級 | Coverage / 可信度 |
| --- | ---: | ---: | ---: | --- | ---: |
| [Standard / 標準](skill/templates/scenarios-example.csv) | 6 | 13.8 | 63.8 | C+ | 76.0 |
| [Risk / 單筆風險及回撤](examples/volatility-stress.csv) | 6 | 7.4 | 57.4 | C | 76.0 |
| [Margin / 保證金](examples/margin-stress.csv) | 4 | 13.8 | 61.8 | C | 76.0 |

三個範例都未通過成交延遲檢查，結論為 `not_ready`。All three fail the delay check and return `not_ready`. Run the commands in either README from the repository root.

## v3.1.0

[繁體中文說明](README.zh-TW.md) · [English README](README.md) · [G 層操作手冊](skill/references/resilience.md) · [Layer G guide](skill/references/resilience.en.md) · [v3.0.0 → v3.1.0](https://github.com/HsinPu/trading-strategy-scorecard/compare/v3.0.0...v3.1.0)

### 波動放大時，哪些分數會變？

總分仍為 100，G 層仍占 15 分。A 至 F、G1、G4、G5 的配分與計分條件維持原樣。這次收緊 G2、G3 與波動回撤評級上限，並增加可信度要核對的資料。

| 項目 / Item | v3.0.0 | v3.1.0 |
| --- | --- | --- |
| G2 · 波動適應 / Volatility | 正淨利與交易筆數 / Net and activity | 另驗各測點單筆初始風險 / Also check initial risk at each core multiple |
| G3 · 反向壓測 / Reverse stress | 高點回撤 / Peak drawdown | 同時檢查高點及本金回撤 / Require both peak and opening-capital drawdowns |
| B、C 上限 / Grade limits | 以高點回撤判定 / Peak only | 採兩者較大值 / Worse of the two |
| G 層可信度 / G coverage | 11 項分配 10 分 / 11 checks | 15 項分配 10 分 / 15 checks |
| 情境 CSV / Scenario CSV | 7 欄 / columns | 新增第 8 欄 `drawdown_capital_pct`，舊檔可讀 / Eighth column added, legacy files still load |

- 1.5、2、3 倍各自計算 G2。扣費後淨利為正、交易筆數至少達基準 20%，且最大單筆初始風險不超過預算與 3% 中的較低者，才得該點的 1 分。沒有預算仍按 3% 查核，預算缺項照列。
- 從 1 倍起算，G3 在 1.5、2、3 倍以內依序檢查 10%、20%、30%。任一回撤等於門檻即觸及。加測點較早觸及，往後回落也不會抹去紀錄。必要測點未測、零成交、交易過少，或沿途缺本金回撤，會讓受影響的關卡失分。
- 波動倍數大於 1 且不超過 2 時，任一回撤超過 25% 最高 B，超過 40% 最高 C。評級上限不改動數字分數。任一情境確認資金不足或高點回撤達 100% 則否決，單獨本金回撤達 100% 不觸發這項否決。
- 在 `risk_control.drawdown_capital_pct` 填基準值，再填每個情境。用相同頻率的含倉權益，分別求最大高點回撤和最大回撤金額占期初本金的比例。兩者可能發生在不同時間。`--equity` 會重算基準兩項，`--scenarios` 會取代整份情境清單。
- 若目前波動高於有交易的最高測點，檢查 `outside_range` 並回原引擎補測。`revalidation_required` 也可能由其他缺證、警告或 G 層上限觸發。未測區間仍屬未知。

### Upgrade notes

The scoring scale and layer weights stay fixed. A–F, G1, G4 and G5 retain their scoring rules. Rerun comparisons under one version and keep the original score with its version.

- Each of 1.5×, 2× and 3× now earns its G2 point only with positive net, at least 20% of baseline trades and maximum initial risk no higher than the smaller of the declared budget and 3% of starting capital. Without a budget, G2 uses 3% and the missing declaration remains visible.
- G3 checks both drawdowns from 1× through each endpoint. Reaching 10% through 1.5×, 20% through 2× or 30% through 3× loses the corresponding point. Include intermediate active runs. Missing or thin core tests and unknown capital drawdowns block affected points. Later recoveries cannot erase prior crossings.
- For volatility multiples above 1× through 2×, either drawdown above 25% caps the grade at B and above 40% at C. Only confirmed funding shortfalls or peak drawdown of at least 100% trigger the scenario veto. A decline equal to opening capital alone can leave positive equity.
- Add `risk_control.drawdown_capital_pct` and the eighth CSV field. Compute both maxima independently at the same marking frequency. `--equity` supplies both baseline daily values. `--scenarios` replaces all embedded observations. Extend the original engine tests if current volatility moves above the highest active run.
- In `summary.resilience`, read `volatility_risk_limit_pct` and `volatility_over_limit` for the effective limit and breaches. Compare `first_hit_multiple` with `first_capital_hit_multiple`. Inspect `missing_capital_multiples` alongside `missing` for gaps, including any untested core multiples. Check `outside_range` and `revalidation_required` before interpreting a missing crossing.

### 可重現的合成範例 / Reproducible synthetic examples

[標準情境 / Standard](skill/templates/scenarios-example.csv) · [提高 2 倍測點風險 / Higher risk at 2×](examples/volatility-stress.csv)

| 資料 / Input | v3.0.0 G1–G5 | v3.0.0 總分 / Total | v3.1.0 G1–G5 | v3.1.0 總分 / Total | v3.1.0 可信度 / Coverage |
| --- | --- | ---: | --- | ---: | ---: |
| 標準 / Standard | 4 + 3 + 1 + 3 + 2 | 63.0 | 4 + 3 + 1 + 3 + 2 | 63.0 | 76.0 |
| 風險升高 / Higher risk | 0 + 3 + 1 + 3 + 2 | 59.0 | 0 + 2 + 0 + 3 + 2 | 57.0 | 76.0 |
| 標準舊檔未補欄 / Legacy standard without capital marks | 4 + 3 + 1 + 3 + 2 | 63.0 | 4 + 3 + 0 + 3 + 2 | 62.0 | 73.3 |

兩個版本使用相同的共用欄位。v3.0.0 使用當版範例與前七欄。第二組在 2 倍時仍賺 5,400，但最大初始風險 2.1% 超過預算 2%，且高點回撤 24% 時本金回撤已達 30%。原版 G1 就已歸零，新版 G2 和 G3 再各減 1 分。第三列示範舊檔直接升級，四個本金回撤缺項讓可信度下降。全部數字僅用於測試。

The two versions share the same common fields. v3.0.0 uses its own sample and the first seven CSV columns. In the second case, the 2× run still earns 5,400. Peak initial risk reaches 2.1% against a 2% budget. Peak drawdown is 24% while capital drawdown hits 30%. G1 already scored zero in v3.0.0. G2 and G3 each lose one more point. The last row shows the effect of four missing capital observations on coverage.

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios skill/templates/scenarios-example.csv --json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/volatility-stress.csv --json
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

## v3.0.0

[繁體中文操作手冊](skill/references/resilience.md) · [English guide](skill/references/resilience.en.md) · [Complete scoring contract](skill/references/scorecard.md)

### 升級重點

這次變更會影響分數與評級，舊報告需在相同版本重新計算後才能比較。原 v2.1.2 仍可由 [Git 快照](https://github.com/HsinPu/trading-strategy-scorecard/tree/c4c57b518bc87579da7a323795ea86bad9cd7763) 取得。

| Quality layer / 品質構面 | v2.1.2 | v3.0.0 |
| --- | ---: | ---: |
| A Profitability / 獲利 | 15 | 12 |
| B Drawdown and losses / 風控 | 25 | 20 |
| C Efficiency / 效率 | 15 | 10 |
| D Statistics / 統計 | 15 | 13 |
| E Robustness / 穩健 | 20 | 20 |
| F Execution / 執行 | 10 | 10 |
| G Risk and stress / 資金風險與壓測 | 0 | 15 |
| Total / 合計 | 100 | 100 |

- 新增 `risk_control`、`--scenarios` 與 `summary.resilience`。舊 JSON 仍可讀取，未提供任何 G 證據時該層為零分，最高 B+。原有成本與參數壓測仍使用 `--stress`。
- 以固定期初本金衡量初始風險。逐筆重算 P95、最大值與早晚中位數，另列各年拿掉主要獲利交易後的結果、實際損失超過初始風險的次數。
- 波動測點可延伸超過 3 倍。回撤門檻採首次觀測，不假設遞增。零成交、成交稀少、超出已測範圍皆會提示。跳空、成交衝擊須由原引擎分別重跑。
- 加入評級上限及資金不足否決。已評分報告的驗證可信度改分配 10 分給 G 證據，總分仍為 100，獨立於品質分數。
- 合成範例改用與交易筆數相容的市況分類。完整結果 63.0／100，C+，可信度 76.0／100，G 得 13／15。成交延遲未通過，結論為 `not_ready`。

### Upgrade notes

The policy and coverage weights change in this major release. Recompute old and new candidates under one version before comparing. The table above lists every changed layer.

- Existing metrics files still parse. With no G evidence, G scores zero and the grade is capped at B+. Use the new `risk_control` object or supply engine reruns via `--scenarios`. Continue using `--stress` for cost and parameter tests.
- Trade CSVs produce risk percentiles, extremes, drift, realized risk overruns and annual concentration. Opening capital is the fixed denominator. The additional annual diagnostics carry no separate points.
- `summary.resilience` identifies the first observed 10%, 20% and 30% drawdown hits. Test beyond 3x without assuming monotone losses. Inactivity, low participation and current readings outside the tested range trigger review.
- New grade limits apply. A reported funding shortfall or scenario drawdown of at least 100% vetoes scoring. Coverage shifts ten points from statistical and robustness evidence to G evidence. Quality and coverage remain separate.
- The synthetic demo now uses a market classification consistent with its trade count. It scores 63.0/100 (C+), coverage 76.0/100 and G 13/15. The failed delay check leaves the decision at `not_ready`.

### Verification / 驗證

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios skill/templates/scenarios-example.csv --json
```

All thresholds are research defaults. No broker integration, order placement or live approval. 門檻為研究預設，技能不連接券商、不下單也不授權實盤。
