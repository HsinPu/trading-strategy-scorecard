# v4.2.0 acceptance record · 驗收紀錄

[English workflow](../README.md#quickstart) · [繁體中文操作](../README.zh-TW.md#quickstart) · [Previous baseline](acceptance-v4.1.md)

Python 3.12.4 on Windows. All figures below come from the repository’s synthetic fixtures. The test suite measures software behavior. It supplies no brokerage or live-market evidence.

## Evaluation summary · 合成範例評分總結

| Fixture / 範例 | Verdict / 判定 | /1,000 | /100 | Grade / 等級 | Review / 送審 | Coverage / 重播 |
| --- | --- | ---: | ---: | --- | --- | ---: |
| Single asset / 單商品 | Passed / 通過 | 922.67 | 92.267 | A | Eligible / 可送人工審查 | 38/38 |
| Two symbols / 雙商品 | Passed / 通過 | 933.95 | 93.395 | A | Eligible / 可送人工審查 | 70/70 |

Both fixtures include a simulated forward period, all execution evidence and 100/100 confidence. Each crosses 850 with at least A− and no remaining restrictions. Only the individual fixture outputs are meaningful here. Their instruments and comparison keys differ.

兩個案例的前瞻期間、訂單與執行證據均由測試程式產生。可信度 100／100 代表欄位完整。兩者的商品及比較鍵不同，不能用分差排名。合成案例只用來驗證軟體。

## Reproduce · 重現

Use a clean checkout. Run the commands in section 1 of either README with a fresh sample directory, then run both suites from the repository root.

```powershell
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

| Check / 檢查 | Expected evidence / 預期證據 |
| --- | --- |
| Repository tests / 儲存庫測試 | 24 tests. Includes CLI return codes, cross-process rendered output, paired intraday data and bilingual source parity. |
| Installed skill / 安裝套件 | 56 tests. Includes stop compression, deployment timing, paired replay identity, module coverage, retention and validation caps. |
| Inline, generated and split files / 整檔、產生器、拆檔 | Equivalent JSON results, including nested walk-forward evidence. Unrounded single-asset score 922.674546385154. |
| Portfolio / 組合 | `generate(("txf","crypto_spot"))` yields 933.9535936321971. Each account has 35 required replays and 36 margin projections including its baseline. |
| Archive / 存檔 | Both guides retain the 16 source files, original publication links and two TAIFEX references from v4.1.0. |

## Seven independent checks · 七個核對點

1. Fixed and walk baselines close 134 and 124 trades. D1 gives 14.88 for the latter. 固定帳保留供對照，A–C 的來源欄為 walk。
2. The sample has three paired windows. Full WFE is 1.073865. Omitting one at a time gives 1.030574, 1.071635 and 1.123369. 用最低效率套曲線及同期保留率後，E2 得 25 分。只改善定稿帳的對照測例會使 E2 降低。
3. Single-asset tests return 12 primary and seven additional receipts per account. In each of the two compound families the two-bar delays close 26 fixed and 24 walk trades. 兩帳門檻都是 30 筆，因此複合類別各自得零分，重播仍然完成。移除前推的一組必要情境只剩 37／38，不核發總分。
4. Bounds include their endpoints. A complete out-of-range order reduces D3. 觀察時間晚於送單時拒絕輸入，不能當成正常成交。
5. In the active fixture 41 trades per tail give median stop ratios of 2 and 4/3. 最弱係數為 2/3，G5 得 13.333333 分。
6. A separate fixture registers a second module with only one trade. 該模組未達樣本門檻，E1 歸零，評級最高 B。
7. A qualifying forward window with zero net caps the score at 799. Positive net with PF below 1.10 caps it at 849. Both retain the item subtotal. 後續階段上限和全帳否決分開驗證。

## Reproducibility identifiers · 重現識別

| Item | SHA-256 / ID |
| --- | --- |
| [Synthetic JSON](../skill/templates/metrics-example.json) | `8a3920ee3f128d773eb38c3feebf9c142afbbaadf3048dd27ca38fcfa873c79d` |
| [Blank settings](../skill/templates/metrics-template.json) | `42bd3c2ae704583c83133bd15755c799f36597b17b18a22f15e23e7cbdc925fb` |
| [Paired evaluation](../skill/scripts/walkforward.py) | `48b88bdbf466ea041ed36fe54ef7729b0f947d9475f346852e4682beba318cdb` |
| Fixed plan | `7cc2abe3f1603bbb2f4b66d9495f715fd8c3659812357b645e367f1b400e41a5` |
| Walk plan | `8fab719c83b699d81062e84f40a8f5f816f5f265f35113ab3d921dc4824ce663` |
