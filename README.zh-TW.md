# 交易策略評分卡

[English](README.md) · 繁體中文

**v2.0.0** 用 Python 3.10 以上的標準函式庫在本機評估回測，分開呈現策略品質、驗證可信度、評級上限與實盤準備檢查。無須 API 金鑰，不連券商或下單。

## 快速開始

```sh
git clone https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

合成範例品質 60.4 分、C 級，驗證可信度 75.3 分，成交延遲檢查未通過。使用自己的資料時，另存[空白範本](skill/templates/metrics-template.json)，未知留 null。確認手續費與滑價、成交規則、參數凍結、前視偏誤及樣本外證據。詳細欄位、公式、限制與來源見[評分規則](skill/references/scorecard.md)。

## 完整評測與版本比較

```sh
python -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --json
python -X utf8 skill/scripts/scorecard.py baseline.json candidate.json
```

範例基準為零息現金。依手上證據選用每日權益、逐筆交易、候選日報酬、逐窗前推及壓力重撮 CSV。支援 3／6／12／24 月滾動統計、移除最大獲利期間、三種連續抽樣長度、DSR、四種 PBO 分段與 WFE。成交成本與參數變更須由原引擎重撮。日終權益無法還原盤中最大回撤。

## 版本與評級

v2 六層配分依序為獲利 15、風控 25、風險調整效率 15、統計品質 15、穩健性 20、執行 10。支援通用、股票、台指期、加密現貨、永續合約、當沖及組合。驗證可信度反映證據覆蓋度，失敗的實測也算已測。權重與上限屬研究預設，尚無跨市場外部校準。

從 v1.6 升級須重新填表。加入 profile、validation、execution，以數值替代舊 Monte Carlo 和參數敏感度文字。DSR 須附試驗數與每日 Sharpe 陣列。風控必填欄位缺漏不給分。新舊分數不可直接比較。

## 安裝與測試

將完整 [skill](skill) 複製為技能目錄中的 trading-strategy-scorecard，專案 Codex 放在 `.agents/skills/`。重新散布時附上 [MIT 授權](LICENSE)。在倉庫根目錄執行 `python -B -X utf8 -m unittest discover -s tests -v`。回報問題請附 Python 版本和合成資料，勿上傳帳戶明細。僅供研究，非投資建議。
