# v4.4.0 · Release checks / 發布驗收

Run the [English](../README.md#quickstart) or [中文](../README.zh-TW.md#quickstart) examples from a clean checkout. Compare structured output before rounding. All data are synthetic.

在乾淨快照執行兩套測試及雙語指令，逐欄比對整份 JSON 與分檔結果。表內為合成測試，無實盤交易。

| Fixture / 案例 | Runs / 重播 | Subtotal / 小計 | Time / 跨期扣分 | Regime / 波動扣分 | Adjusted / 調整後 | Ceiling / 上限 | Official / 正式 |
|---|---:|---:|---:|---:|---:|---:|---|
| Default / 預設 |42/42|922.67|1.17|50|871.50|749|719.47 B−|
| Portfolio / 組合 |74/74|933.95|1.19|50|882.76|749|722.06 B−|
| Nested dense / 高密度逐窗重選 |42/42|930.23|0|50|880.23|1,000|880.23 A−|

```powershell
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

The default and nested cases have different comparison keys. Their batch rank must be empty. Duplicating a valid input for a tie check gives two first places. Verify the 16 archived sources and both exchange links against v4.3.0.

預設和逐窗重選案例的比較鍵不同，混合批次應回傳空排名。重複同一份有效輸入應並列第一。對照 v4.3.0 檢查 16 份存檔及兩個交易所連結。
