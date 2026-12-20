# v4.1.0 acceptance record · 驗收紀錄

Windows · CPython 3.12.4 · local synthetic fixtures · standard-library scorer

## Reproduction

Run the commands below in the repository root. The tests generate temporary bundles. The optional skill metadata validator uses its own PyYAML dependency.

```powershell
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --plan
```

| Check | Observed |
| --- | --- |
| Repository suite | 22 passed |
| Installable skill suite | 47 passed |
| Independent installed copy | 47 passed and matching CLI JSON |
| Skill front matter | Both copies passed validation |
| Generic example | 12 primary and 7 additional replays, 928.8740367009477 / 1000, final A, synthetic manual_review |
| Futures and spot | 22 primary and 13 additional replays, 940.3242314513735 / 1000, final A |
| Blank settings | Pending evidence, exit 1, null score and grade |
| v4.0.0 input | Refused by v4.1.0 with exit 2. The original v4.0.0 tag replays its own fixture at 943.85345720835 / 1000. |

## Accounting controls

- The generic fixture has 134 baseline trades and a minimum of 30. The two-bar compound variants close only 26. Both markets are complete, so each affected G4 category legitimately contributes zero. Gap and execution contribute 7.033553 and 6.599713. G1 starts at 40 and is multiplied by `1 − 0.125 × 7/26`. Total G is 181.50411281509463.
- The ordinary and extreme parameters in this fixture earn 15 and 20. A matched 30% decline in extreme net reduces the extreme part to 10. A thin extreme result retains just the regular component. Tests exercise zero parent profit, higher as well as lower profits, absent regular runs, deployment and training scope, and stale identifiers.
- DSR and PBO retain their numeric values. A repeated walk and stress search multiplies each contribution by 0.5. Missing disclosure withholds the total and removes four coverage points when both statistics otherwise exist.
- Complete CSV, JSON, and Python scoring reconcile. A copied price identifier, conflicting fill, altered registration, mismatched selection count, duplicate friction receipt or incorrect costs or lags is rejected. Missing required replays block the total. Capital failure on any replay takes precedence. Execution evidence without a source remains unverified.
- An isolated reviewer exercised the packaged example, altered audit and execution fields and checked withholding. Follow-up regression cases cover blank execution sources, missing registration diagnostics and incomplete disclosure coverage.

## Evidence fingerprints

Using UTF-8 with LF line endings and one final newline on Windows.

| v4.1.0 evidence | SHA-256 |
| --- | --- |
| [Synthetic JSON input](../skill/templates/metrics-example.json) | `38eeb1c08554d8ecb9cd135dc69de464960f3062c5f45b21eb7547169d2c3fb2` |
| CLI JSON on that input | `4e0ab67d8bc5021ba415efd350595161685716494d10d47e532643373446d321` |

## 驗收界線

驗收對象為通用計分、資料核對、缺件與否決、分項及報表輸出。範例含模擬前瞻和執行資料。單商品範例的兩棒複合情境只有 26 筆，行情與帳本俱全，按規則歸零。若直接缺少任一組，則不核發總分。實際資金不足優先否決。完整的識別碼及費用延遲表仍須與原始委託和成交記錄交叉檢查。評分器無法自行證明已揭露所有選案，也不能保證未來交易效果。

[Prior acceptance](acceptance-v4.md) · [Scoring contract](../skill/references/scorecard.md) · [Replay guide](../skill/references/resilience.en.md) · [重播手冊](../skill/references/resilience.md)
