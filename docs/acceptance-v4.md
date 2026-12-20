# v4.0.0 acceptance record · 驗收紀錄

Windows · CPython 3.12.4 · standard library · synthetic data only

## Reproduction

The release checks used independent temporary directories. The legacy tree came from the v3.4.0 Git tag at `07fe34008cc480b41caaa221d524731b23f48501`. Run the following in each version at the root, then in its skill directory.

```powershell
python -B -X utf8 -m unittest discover -s tests -v
```

| Version | Root suite | Skill suite | Failed |
| --- | ---: | ---: | ---: |
| v3.4.0 | 38 | 39 | 0 |
| v4.0.0 | 18 | 35 | 0 |

The v4 suite replaces obsolete grade and adapter expectations. It preserves causal schedule tests and exercises all 95 original anchors, midpoints, grade boundaries, 36 cap boundary cases, eligibility and data contracts. One test can cover several boundary inputs.

## Legacy control

From the v3.4.0 skill folder run the command below with and without --json. Both exits were 0. Result 63.8/100, C+, confidence 76/100, execution failed, not_ready. Historical reports must use their own version.

```powershell
python -B -X utf8 scripts/scorecard.py templates/metrics-example.json --scenarios templates/scenarios-example.csv --json
```

SHA-256 of the archived inputs and captured UTF-8 outputs with LF newlines

| File | SHA-256 |
| --- | --- |
| metrics-example.json | 1f46e98749231a62ce74976f7ec129431cd5a01ad67d0cef197d8a03077a6f65 |
| scenarios-example.csv | 877fc0e00e66df14aec09bbeb34fc286c7a84b77ffec793eef087de95da1c428 |
| Text | bc0bb7532abd27f855f119b2a126ebbc27f8a2f030eef43f5ce957a10203640a |
| JSON | 3594aabc48ad40698efe278a838e283c78c79ab669d992c4e039c5a1c36151de |

## Current integration

Use [the v4 commands](../README.md) and the [CSV invocation](../skill/references/scorecard.md). The [synthetic engine](../skill/scripts/demo.py) reruns its own open-to-close rule on transformed prices. Its execution, selection and stage evidence is simulated. Both v4 CLI modes exit 0. Python and JSON agree, and the split CSV inputs yield the same result. The old and new fixtures are different studies. No cross-version difference is defined.

| Case | Expected | Observed |
| --- | --- | --- |
| Single generic market | 12 tasks, paired G2/G3 | 12 tasks, 943.85345720835/1000, A, G 196.483533322497, synthetic manual_review |
| Futures and spot | 15 target tasks plus 7 others | 22 tasks, 955.243921126242/1000, A+ |
| Missing F7 only | Zero F7, A− ceiling, coverage 97.1 | Matched |
| Failed F7 | B ceiling, coverage 100, not_ready | Matched |
| Missing task plus funding failure | veto with missing list, no score | Matched |
| Bad format | Exit 2 with JSON error | Matched |
| Hand case with 151 baseline closes | Minimum 31, G 119.8 | Matched |
| Same case with 30 closes at adaptive level 2 | G 113.8 | Matched |
| Cash equities with intraday trait | Cash checks, session close, no automatic margin test | Matched |
| Perpetuals, futures, spot and intraday | Product-specific margins, scoped deduplication | Matched |

- Single-market plan_id `d3b35f76622ebd5482defde1dcc5256447d0ad052a352116431cc9ef68ada44b`
- Two-market plan_id `5dde18d33819e7fba1346e6c249a401209a17acbf82f9b3b6078d0e2c1fb4619`

## 驗收界線

已驗證通用評分器、合成引擎情境、手算規則及跨介面一致性。實際策略仍須從原引擎重新產生委託、成交、含倉權益及可核對的風險資料。未執行外部交易平台、券商連線、真實前瞻或實盤測試。合成查驗結果不得移植至研究報告。
