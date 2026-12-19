# Changelog · 版本紀錄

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
