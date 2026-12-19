# Changelog · 版本紀錄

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
