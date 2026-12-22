# v4.3.0 · Release checks / 發布驗收

Run the [English](../README.md#quickstart) or [繁體中文](../README.zh-TW.md#quickstart) commands from a fresh checkout. Compare the complete JSON reports from the nested study and its split tables. All inputs are synthetic.

在乾淨目錄執行任一語言的快速範例，核對整份 JSON 與 CSV 分檔結果。所有數據均為合成測試，無實盤績效。

| Fixture / 範例 | Fixed / 定稿 | Walk / 前推 | Runs / 重播 | Subtotal / 小計 | Official / 正式 | Review / 送審 |
|---|---:|---:|---:|---:|---|---|
| Default / 預設 |134|124|42/42|922.67|749 B−|No / 否|
| Portfolio / 組合 |268|248|74/74|933.95|749 B−|No / 否|
| Nested dense / 逐窗重選高密度 |170|150|42/42|930.23|930.23 A|Yes / 是|

```powershell
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

Compare the source index and all 16 archived references against v4.2.0. Preserve both exchange links. Review the [eight checks](../skill/references/review.en.md) and [中文規格](../skill/references/review.md) when interpreting the difference between completeness and eligibility.
