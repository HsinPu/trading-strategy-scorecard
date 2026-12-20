# 交易策略評分卡

**v3.4.0** · [English](README.md) · 繁體中文 · [版本紀錄](CHANGELOG.md) · [技能入口](skill/SKILL.md)

如果行情從一個起點漲了 20,000 點，接著又跌了 20,000 點，原本的策略還能成交嗎？持倉期間的資金夠用嗎？**v3.4.0 新增目標波幅壓測**，讓你指定一波行情的點數，逐棒核對實際走出的漲跌，再檢查策略的交易、回撤和資金。波段可以跨日、跨盤，沒有單日限制。結果只描述指定情境，無法預測日期、方向或機率。

評分卡把獲利、風險、統計、穩健度與執行證據合併成 **100 分**，另列評級上限、證據覆蓋和待補項目。程式在本機建立壓測計畫、檢查資料並評分。實際重建行情、撮合與盯市由你的回測引擎負責。

| 想確認的問題 | 做法 | 報告位置 |
| --- | --- | --- |
| 市場近期特別平靜或劇烈，該放大多少？ | 按盤別比較前 5 場與更早 60 場，逐場算倍率 | `volatility_schedule` |
| 一波行情達到指定點數，策略還撐得住嗎？ | 跨盤取前 5 場高低跨度，分別重播五個目標，驗證上漲和下跌 | `target_stress` |
| 舊報告可否重現？ | 沿用原版本、固定倍數情境及原成本，獨立保存結果 | `mode=fixed` |

## 1. 先跑合成範例

需要 Python 3.10 以上，只用標準函式庫。以下從儲存庫根目錄執行。預設文字報告為繁中，`--json` 輸出英文字段。程式不連券商，也不送單。

```sh
git clone --branch v3.4.0 --depth 1 https://github.com/HsinPu/trading-strategy-scorecard.git
cd trading-strategy-scorecard
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json
```

[範例設定](skill/templates/metrics-example.json)內含固定倍數結果。先確認 **63.8/100、C+、證據覆蓋 76.0/100**。執行檢查的 `delay` 失敗，`native` 和 `paper` 缺證，因此 `live_decision` 為 `not_ready`。

### 重建兩份計畫

先從[同一段合成行情的場次波幅](examples/adaptive-ranges.csv)建立自適應計畫，搭配[自適應情境表](examples/adaptive-scenarios.csv)評分。`--extra 4` 是這份範例的一部分，省略會改變計畫識別碼。

```sh
python -B -X utf8 skill/scripts/adaptive.py examples/adaptive-ranges.csv demo-plan.json --extra 4
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/adaptive-scenarios.csv --volatility-plan demo-plan.json
```

| 可以核對的結果 | 預期值 |
| --- | --- |
| 日盤、夜盤各 66 場 | 各 65 場暖身，最後一場各自調整 |
| 等級 3 最後一場 | 日盤 2 倍，夜盤 5 倍 |
| 等級 10 最小／中位／最大 | 5.5／10／19 倍 |
| 本金回撤首次達 30% | 加測的等級 4。即使等級 5、10 低於 30%，仍保留首次觸及紀錄 |
| G 層與總分 | 12.6/15、**62.6/100，C+**，執行判斷仍為 `not_ready` |

接著從[各場高低價](examples/target-sessions.csv)建立目標計畫，連同[目標結果表](examples/target-runs.csv)一起評分。保留剛才的 `demo-plan.json`。

```sh
python -B -X utf8 skill/scripts/target.py examples/target-sessions.csv demo-target-plan.json --anchor 500000 --targets 1000 2000 5000 10000 20000
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/adaptive-scenarios.csv --volatility-plan demo-plan.json --target-plan demo-target-plan.json --target-runs examples/target-runs.csv --json
```

應得到 **63.2/100、C+、G 層 13.2/15**。目標計畫共有 132 場，5 場暖身、127 場可用。五個目標都通過 G2，G3 通過 5,000、10,000、20,000 點。`not_ready` 仍然有效。兩份範例的損益、槓桿與交易筆數是手工設定的測試值，方向次數可依下一節重算。分差來自證據和配分變化，不能用來推論策略變好了。

### 驗證資金不足的處理

[否決範例](examples/target-veto.csv)只把 20,000 點那列的 `capital_shortfall` 改成 `true`。沿用上一步產生的兩份計畫。

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/adaptive-scenarios.csv --volatility-plan demo-plan.json --target-plan demo-target-plan.json --target-runs examples/target-veto.csv --json
```

預期退出碼為 `1`，`status=veto`，原因為 `capital shortfall: target@20000pt`。這次評估沒有總分。請保存引擎首次觸線的時間、當時持倉與權益。縮小測試範圍取得的分數不能代表這次結果。

## 2. 如何重播跨場漲跌 20,000 點

### 先決定點數、起始價和資金

在看結果前固定商品、點值、最小跳動、時區、場次切分、缺棒規則、成本、資金、風險預算與策略版本。指定 **五個嚴格遞增的正點數**。本例用 1,000、2,000、5,000、10,000、20,000 點，可依商品更換，最高值可以超過 20,000。五個目標各自從原行情重播一次。

`--anchor 500000` 指第一筆合成開盤價。期初本金另行固定。改變起始價會改變名目曝險，也可能改變百分比訊號、下單能力和保證金需求。若要測多種價位，每種起始價都要獨立建計畫、重播並保留報告。測試期間不可事後提高本金來消除資金不足。

### 從原行情建計畫

依[場次範本](skill/templates/target-sessions.csv)匯出完整場次，每場一列。`start` 採同一時區、無時差尾碼的 ISO 本地時間，嚴格遞增。跨午夜的夜盤保留為同一場。原始價格應符合 `0 < low ≤ high`。同時使用自適應計畫時，逐列比對時間、盤別及 `high − low`。

```csv
start,session,high,low
2024-01-01T09:00,day,10050,9950
2024-01-01T18:00,night,10050,9950
2024-01-02T09:00,day,10050,9950
```

用 [target.py](skill/scripts/target.py) 產生 `targets.json`。輸入檔包含完整歷史，但當場倍數只用開盤以前已結束的場次。第 i 場先計算，再把該場高低價放進歷史。

```sh
python -B -X utf8 skill/scripts/target.py sessions.csv targets.json --anchor 500000 --targets 1000 2000 5000 10000 20000
```

```text
W = max(high[i-5:i]) - min(low[i-5:i])
m = max(1, T / W)    # W > 0
```

`W` 是相連五場的**最高價減最低價**，涵蓋日夜盤和場間價差。日夜盤在這裡共用一個時間窗。`T` 是這次要重播的目標。前五場為 `warmup`，滿五場但 `W=0` 為 `flat`。兩者都用 1 倍，不能作為達標證據。若整段沒有 `ready` 場次，建表失敗。

| 前五場跨度 W | 目標 T | 當場倍數 m | 理由 |
| ---: | ---: | ---: | --- |
| 100 | 20,000 | 200× | 低波幅會產生很大的倍率 |
| 2,500 | 20,000 | 8× | 按近期跨度換算 |
| 25,000 | 20,000 | 1× | 已夠大，維持原始變動 |

公式未設固定倍數上限。倍率只能決定變價幅度，無法保證下一段真會走到目標。只要前五場的高低區間改變，下場就可能換倍率。

### 用原策略引擎變價並重撮

1. 讓 `targets[j]` 對應每一場的 `sessions[i].factors[j]`。固定該場倍率。第一場相對原開盤移到 `anchor`，其後各場以兩份行情各自的前場收盤為基準。
2. 對每根棒的開、高、低、收套用下式。`P` 為原始價格，`C` 為原收盤，`S` 為合成價。跨場跳空也按新場倍率計算。保留未取整的合成收盤，只在輸出四價時按最小跳動取整。
3. 若產生非正價格或溢位，停止並記錄情境。不可把價格截為零、偷改倍率，或用全期最低點反推有利的起始價。
4. 以凍結的策略重新計算指標、委託、成交、滑價、成本、停損、持倉風險和含倉權益。保留逐棒及逐筆紀錄，才能核對實際重播。直接把原損益乘倍率會漏掉換單、停損及空手時段。

```text
S(first) = anchor + (P - original_first_open)
S(i) = S_close(i-1) + (P - C(i-1)) * m(i)
```

### 逐棒驗證方向與達標次數

從首個 `ready` 場次的合成開盤建立起算價。每根棒只看合成收盤相對起算價的點差。達到 `+T` 記一次上漲，達到 `−T` 記一次下跌。兩者都用這根收盤作為新起算價。即使一次跳過兩倍目標，也只計一次。未達標就保留起算價，換場或午夜都沿用。遇到無有效窗的場次清除起算價，下一個有效場次重新建立。

下例以一場一棒、最小跳動 1 點示範。原開盤等於前場原收盤，前五場都收在 10,000，合成開盤為 500,000。第 6 場開盤設定起算價。

| 場次 | 原收盤 | W | m | 合成收盤 | 相對本次起算價 | 計數與新起算價 |
| ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 6 | 10,050 | 100 | 200 | 510,000 | +10,000 | 未達標，沿用 500,000 |
| 7 | 10,100 | 100 | 200 | 520,000 | +20,000 | 上漲 1 次，改用 520,000 |
| 8 | 10,000 | 150 | 133⅓ | 506,667 | −13,333 | 未達標，沿用 520,000 |
| 9 | 9,950 | 150 | 133⅓ | 500,000 | −20,000 | 下跌 1 次，改用 500,000 |

其後原收盤皆為 10,000。全段 `up_moves=1`、`down_moves=1`。`max_up_points` 與 `max_down_points` 各取相對當時起算價的最大方向位移，以非負數記錄，跳空可能超過目標。只有盤中高低差、收盤從未越線，不能算達標。只漲到目標也無法證明經歷過相同點數的下跌。

### 交回結果並核對識別碼

使用[目標結果範本](skill/templates/target-runs.csv)，每個已測目標各一列。`target_points` 必須在計畫中，`plan_id` 使用目標計畫的識別碼。其他欄位依序記錄兩種回撤、費後淨利、平倉筆數、最大單筆初始風險、實測資金不足及兩種槓桿。

```csv
target_points,up_moves,down_moves,max_up_points,max_down_points,drawdown_pct,drawdown_capital_pct,net,trades,max_risk_pct,capital_shortfall,entry_leverage,holding_leverage,plan_id
```

已重播但沒有交易時，交易相關數值填零，行情達標紀錄照實保留。未重播就省略該列。目標 CSV 需要完整欄位。用 `--target-plan` 搭配 `--target-runs`，或把 `target_plan`、`target_runs` 放在 `risk_control`。程式會重建計畫、檢查識別碼與方向資料的一致性。實際到價順序和成交必須回查原引擎紀錄。

## 3. 同一段行情的自適應倍數

要檢驗不同波動環境，用 [adaptive.py](skill/scripts/adaptive.py) 讀取原始的逐場高低差。按照時間排序，每個盤別各自累積歷史。不能用策略盈虧、合成價格或全期分位數校準。跨年截檔驗證時，比對共用場次和倍率。截短計畫會改變整份 `plan_id`。

```csv
start,session,range_points
2024-01-01T09:00,day,100
2024-01-01T18:00,night,100
2024-01-02T09:00,day,100
```

### 兩段不重疊的歷史

`R` 是同盤別最近 5 個完整場次的波幅中位數，`B` 是再往前 60 場的中位數。先固定本場倍率，再納入本場實際波幅。對壓力等級 `k`，只調整超過 1 倍的部分。

```text
s = min(2, max(0.25, B / R))
m(t, k) = 1 + (k - 1) * s
```

下表固定 `B=100` 點。當 `R=50` 時，等級 3 實際放大 5 倍。`R=200` 時，同一等級放大 2 倍。若低波後突然出現大行情，第一波仍可能遇到很高的倍數。

| R（點） | B/R | s | 等級 3 的 m | 等級 10 的 m |
| ---: | ---: | ---: | ---: | ---: |
| 25 | 4 | 2 | 5 | 19 |
| 50 | 2 | 2 | 5 | 19 |
| 100 | 1 | 1 | 3 | 10 |
| 200 | 0.5 | 0.5 | 2 | 5.5 |
| 500 | 0.2 | 0.25 | 1.5 | 3.25 |

| `status` | 何時出現 | 實際處理 |
| --- | --- | --- |
| `warmup` | 該盤別歷史不足 65 場 | s 取 1，沿用 k。第 66 場起才可能調整 |
| `zero_range` | 歷史已足，但 R 或 B 為零 | s 取 1，另列次數 |
| `adaptive` | 兩個中位數均為正 | 套用公式。R 等於 B 時，m 仍等於 k |

### 從壓力等級到實際成交

固定檢查 1.5、2、3、5、10 五級。可以加測中間等級，以下加測 4。依 `levels[j]` 取得各場的 `factors[j]`，每級獨立按第 2 節的前收價公式重建行情。跳空與延遲、滑價等執行壓測另外重跑。

```sh
python -B -X utf8 skill/scripts/adaptive.py ranges.csv plan.json --extra 4
```

依[自適應情境範本](skill/templates/scenarios-adaptive.csv)回填。每組 `kind,multiple` 只能出現一次。`volatility` 的 `multiple` 填等級 `k`。全部列含 `gap` 和 `execution` 都用**自適應計畫**的 `plan_id`。目標點數另用自己的識別碼。

```csv
kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage,plan_id
```

```sh
python -B -X utf8 skill/scripts/scorecard.py settings.json --scenarios scenarios.csv --volatility-plan plan.json --json
```

在 `summary.resilience.volatility_schedule` 查各盤別暖身次數與每級實際倍率的最小值、中位數、最大值。`range_limit` 取最高有成交等級在**全部場次的最小倍率**，包含暖身及空手場次。固定模式用最高有交易倍數，全無交易則為 1。範例單場最高 19 倍，共同測到的範圍只到 5.5 倍。目標波幅不會擴大這條界線。

若用相同口徑取得的 `risk_control.current_multiple` 為 6，範例會標記 `outside_range` 和 `revalidation_required`，應擴大範圍重跑。缺讀值時 `outside_range=null`。評分器不追蹤即時行情，已測範圍也無法保證未來安全。

## 4. 匯入自己的證據

### 安裝與稽核

Codex 使用者可將整個 [skill/](skill/) 複製到專案的 `.agents/skills/trading-strategy-scorecard/`。其他代理工具放在各自的技能目錄，保留子目錄與授權，遵循 [AGENTS.md](AGENTS.md)。在 `skill/` 內執行時移除指令的 `skill/` 前綴，根目錄範例改用 `../examples/`。

依[評分契約](skill/references/scorecard.md)與 [G 層手冊](skill/references/resilience.md)，複製[空白設定](skill/templates/metrics-template.json)為 `settings.json`。未知用 `null`，核實失敗用 `false`，核實通過才用 `true`。請勿沿用合成範例的稽核值。

- 確認 `costs_included`、`lookahead_checked`、`has_oos`、`rules_clear`、`params_frozen` 及 `known_bias`。成交規則 `fill_rule` 可用 `next_open`、`next_bar_open`、`next_close` 或 `mixed_next_bar`。混合成交要附 `fill_details`。
- 已用於選案的歷史前推用 `historical`，保留且未參與選案的樣本用 `untouched`，凍結後新增行情用 `forward`。同一批統一幣別。2% 在百分比欄填 2，機率欄填 0.02。
- 手填 DSR 要提供試驗數 `trials_k` 和等長的 `trial_sharpes_daily`。重複試驗仍計入搜尋次數，PBO 另去除重複報酬路徑。

### 檔案與對帳

日期用 `YYYY-MM-DD`。下列檔案依證據提供，程式算出的指標會取代同名設定。要加測波幅時另附第 2 節的目標檔案。

| 檔案 | UTF-8 欄位 | 檢查重點 |
| --- | --- | --- |
| `equity.csv` | `date,equity` | 首列為起始前一天的本金，其後每個曆日的含倉權益須大於零 |
| `trades.csv` | `date,pnl,risk`，選填 `regime` | 按平倉順序記錄費後損益與正的初始風險金額 |
| `candidates.csv` | `date` 加每組試驗各一欄 | 小數日報酬與權益日期對齊，含目標策略和至少兩條相異路徑 |
| `folds.csv` | `train_end,start,end,is_cagr,oos_cagr` | 訓練先於測試，測試窗不重疊，年化報酬用小數 |
| `stress.csv` | `kind,variant,net,pf` | 參數擾動和 1.5 倍、2 倍成本重跑，填費後淨利與獲利因子 |
| `scenarios.csv` | 自適應十一欄或[固定倍數範本](skill/templates/scenarios-template.csv) | 每列代表一次重跑，自適應批次須附 `plan.json` |

第一行示範零息基準與完整輸入，請改用實際確認的基準。第二行比較兩份指標，只有同類型且都能計分才列出與第一份的差額。比較時固定版本、期間、本金、成本、情境範圍和目標組。

```sh
python -B -X utf8 skill/scripts/scorecard.py settings.json --equity equity.csv --benchmark-pp 0 --trades trades.csv --candidates candidates.csv --folds folds.csv --stress stress.csv --scenarios scenarios.csv --volatility-plan plan.json --target-plan targets.json --target-runs target-runs.csv --json
python -B -X utf8 skill/scripts/scorecard.py baseline.json candidate.json --json
```

[analytics.py](skill/scripts/analytics.py) 計算 3、6、12、24 個月滾動報酬、獲利集中度、DSR、PBO、前推效率 WFE 和 1、5、10 筆區塊重抽樣。預設 `--runs 10000 --seed 161`。有逐筆資料時，可用 `--maintenance` 設定低於本金的正金額作為重抽樣資金線。

[scorecard.py](skill/scripts/scorecard.py) 整合輸入。先查 `diagnostics.unreconciled_pnl` 和 `diagnostics.risk_sources`，再讀 `summary`。保留完整報告，單存 `metrics` 會遺失對帳證據。若改用盤中含倉權益，基準與情境的頻率要一致，同步重算最大回撤、未回高月數、Calmar 和本金回撤。

## 5. 分數怎麼算

[模型](skill/scripts/model.py)依[配分曲線](skill/scripts/anchors.py)合計七層。F 已計入總分，證據覆蓋另列。

| 構面 | 滿分 | 分項與配分，按程式計分順序排列 |
| --- | ---: | --- |
| A · 獲利能力 | 12 | 年化超額報酬 5、按初始風險換算的費後期望值 4、獲利因子 3 |
| B · 回撤與損失 | 20 | 最大回撤 8、最長未回高時間 4、最差月份 4、最大連虧筆數 4 |
| C · 風險調整後績效 | 10 | Sharpe 4、Sortino 3、Calmar 3 |
| D · 統計品質 | 13 | 交易筆數 2、DSR 3、SQN 2、移除前三大贏單 3、PBO 3 |
| E · 穩健性 | 20 | 正報酬前推視窗比例 4、WFE 3、參數擾動 4、成本 3、市況 3、重抽樣 3 |
| F · 交易執行 | 10 | 按策略類型檢查七項，依序為 2、2、2、1、1、1、1 分 |
| G · 資金風險與壓力測試 | 15 | 初始風險 4、波動適應 3、反向壓測 3、跳空與成交 3、風險漂移 2 |

### G 層的兩組測試

[風險計算程式](skill/scripts/resilience.py)保留 15 分總額。未提供目標資料時 `target_stress=null`，原組 G2、G3 各有五關，每關 0.6 分。啟用目標組後，兩項各自分成原組 1.5 分、目標組 1.5 分，每關改為 0.3 分。兩組按各自順序獨立檢查。

| 關卡 | 1 | 2 | 3 | 4 | 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 原波動等級 | 1.5 | 2 | 3 | 5 | 10 |
| 範例目標點數 | 1,000 | 2,000 | 5,000 | 10,000 | 20,000 |
| G3 兩種回撤都須嚴格低於 | 10% | 20% | 30% | 30% | 30% |

- **G1 初始風險，4 分。** 先有事前預算、基準 P95 和最大初始風險。上限已驗證、P95 ≤2%、所有情境與基準的最大風險 ≤3%、預算 ≤3% 各得 1 分。突破預算整項歸零。初始風險含來回成本，以期初本金為分母。
- **G2 波動適應，3 分。** 逐關要求費後淨利大於零、交易筆數至少為基準 20%、單筆初始風險不超過 3% 與事前預算兩者中較低者。缺預算仍檢查 3% 並標示缺證。目標組另須兩個方向都達標。
- **G3 反向壓測，3 分。** 每一關從基準起回看沿途兩種回撤，碰線就失去該關分數，中間加測也算。必要關卡漏測、交易不足或目標未雙向達標會阻斷本關及後續關卡。G3 獨立判斷，不要求 G2 通過。同一筆 22% 回撤會擋下 10%、20% 兩關，仍可能通過後續 30% 關卡。
- **G4 跳空與執行，3 分。** 兩類各 1.5 分。每類至少一個 2 倍以上的測試，該類所有情境都須費後正淨利、交易筆數至少保留 20%、高點回撤 ≤25%。
- **G5 風險漂移，2 分。** 最後三分之一相對最初三分之一的單筆初始風險中位數比值 ≤1.5 得 2 分，超過 1.5 至 2 得 1 分，超過 2 或未知得零分。

合成範例兩組 G2 各過五關，共 3 分。原組在加測等級 4 已碰 30% 本金回撤，G3 只過等級 3。目標組通過後三關，合計 `(1 + 3) × 0.3 = 1.2` 分。加上 G1、G4、G5 共 9 分，得到 13.2/15。

### 如何找第一次觸線

設期初本金為 C，含倉權益為 E，從本金起算的歷史權益高點為 H。權益 100 → 80 → 200 → 170 時，`max(100 × (H−E)/H)` 在第一次下降達 20%，`max(100 × (H−E)/C)` 在第二次下降達 30%。兩個最大值要分開找。

| 位置，皆位於 `summary.resilience` | 高點回撤 | 本金回撤 | 基準已觸線 |
| --- | --- | --- | --- |
| 原波動組 | `first_hit_multiple` | `first_capital_hit_multiple` | 1 |
| `target_stress` | `first_hit_points` | `first_capital_hit_points` | 0 |

各欄分別查 10%、20%、30%。`null` 表示在已測範圍未觀測到，須一併核對 `missing`、`inactive`、`low_participation`、`missing_capital_multiples` 和目標 `observations[].issues`。目標範例兩欄都是 10% 與 20% 在基準觸線，30% 未觀測到。

### F 層執行與保證金

依 `profile` 在 `execution` 填入前五個檢查。所有類型的 F6 `native` 都要核對原生平台，F7 `paper` 檢查模擬交易。

| 類型 | F1 | F2 | F3 | F4 | F5 |
| --- | --- | --- | --- | --- | --- |
| `generic` | `capital` | `gap` | `delay` | `liquidity` | `data_gap` |
| `stocks` | `cash_limit` | `corporate_actions` | `delay` | `liquidity` | `survivorship` |
| `txf` | `margin` | `overnight_gap` | `delay` | `rollover` | `data_gap` |
| `crypto_spot` | `cash_limit` | `flash_crash` | `delay` | `liquidity` | `exchange_outage` |
| `crypto_perp` | `liquidation` | `funding` | `delay` | `liquidity` | `exchange_outage` |
| `intraday` | `margin` | `session_close` | `delay` | `liquidity` | `data_gap` |
| `portfolio` | `shared_capital` | `joint_drawdown` | `delay` | `correlation` | `data_gap` |

`txf`、`intraday`、`crypto_perp` 須做[保證金試算](skill/scripts/margin.py)。以下是 `risk_control` 的合成片段，費率僅供示範。基準、波動與目標情境都要記錄開倉及持倉槓桿。

```json
{
  "margin_stress": {
    "initial_rate_pct": 5,
    "maintenance_rate_pct": 4,
    "entry_leverage": 1.2,
    "holding_leverage": 1.25
  }
}
```

最高開倉名目曝險除以下單前權益所得的槓桿比率乘原始保證金率。持倉則用含倉權益計算的最高槓桿乘維持率。任一試算超過權益 100% 時，F1 歸零、評級最高 C。對照 `margin_stress` 裡的 `declared_capital_check` 與 `effective_capital_check`。通過試算仍要提供原檢查證據。拒單、追繳、強平和補位需由引擎重播，確認資金不足要填 `capital_shortfall=true`，直接否決。

## 6. 讀取評級與執行結論

`raw_grade` 由總分決定，`quality_grade` 套用最嚴格的上限。限制不改數值總分。計算情境回撤限制時取高點與本金回撤較大者，目標組也適用。

| 原始等級 | A+ | A | B+ | B | C+ | C | D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 最低分數 | 93 | 85 | 78 | 70 | 62 | 55 | 0 |

| 最高級別 | 可能觸發的情形 |
| --- | --- |
| B+ | 僅有歷史驗證、缺 DSR 或 PBO、必要壓測或保證金證據不足、風險上限未驗證、G 低於 12/15 或最大初始風險 >3% |
| B | 參數未凍結、交易少於 100 筆、PBO ≥50%、初始風險超出預算或 >5%、波動回撤 >25% 或目前波動超過 `range_limit` |
| C | 資金檢查失敗、假設保證金需求超過權益、模擬破產率 ≥5%、初始風險 >10% 或波動回撤 >40% |
| D | 初始風險 >20% 或波動回撤 >60% |

**證據覆蓋** `confidence` 獨立計算。統計與穩健度占 30 分，G 占 10 分（原 19 項，含目標為 24 項），執行 20 分、參數凍結 10 分、樣本數 10 分、驗證方式最高 20 分。已實測的失敗也算已知證據，覆蓋率無法預測獲利機率。

**否決條件** 包含任何實測資金不足、情境高點回撤達 100%、漏計成本、前視檢查失敗、無樣本外、規則不明、已知偏誤、同收盤成交、`validation=none`、不足一年、少於 30 筆、淨期望不為正、PF 低於 1.1 或基準最大回撤超過 50%。

| 退出碼 | 狀態 | 如何處理 |
| --- | --- | --- |
| 0 | `scored` | 已完成計分，仍需閱讀最終評級與實盤判斷。 |
| 1 | `incomplete` 或 `veto` | 沒有數字分數，查看 `missing` 或 `veto`。 |
| 2 | `invalid` | 修正型別、重複欄位、單位或矛盾資料。JSON 錯誤輸出至 stderr。 |

交付時列出 `summary` 的總分／滿分、原始與限制後等級、覆蓋率、G 層、執行通過／失敗／缺漏項目，連同 `caps`、`weakest` 和 `notes` 解釋 `live_decision`。

- `not_ready` 表示遭否決或執行檢查失敗。
- `insufficient_evidence` 表示仍需補證、釐清警訊或評級限制，或取得前瞻驗證。
- `manual_review` 要求前瞻證據、完整的執行檢查和無待解問題。這只允許交人工審查，工具不會核准實盤。

## 7. 舊版重現與自我測試

固定倍數檔案省略 `plan_id` 和 `--volatility-plan`。下列為原範例 10 倍那列。沒有原始行情時，保留舊報告並註明自適應及目標波幅未驗證。請勿把既有結果加上識別碼當作重播。

```csv
kind,multiple,drawdown_pct,net,trades,max_risk_pct,capital_shortfall,drawdown_capital_pct,entry_leverage,holding_leverage
volatility,10,28,900,35,2,false,29,12,13.2
```

```sh
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/volatility-stress.csv --json
python -B -X utf8 skill/scripts/scorecard.py skill/templates/metrics-example.json --scenarios examples/margin-stress.csv --json
```

| 合成資料 | F／10 | G／15 | 分數與評級 | 造成差異的條件 |
| --- | ---: | ---: | --- | --- |
| [標準範例](skill/templates/scenarios-example.csv) | 6 | 13.8 | 63.8/100 · C+ | 基準回撤已觸及 10% 和 20%，以 30% 為門檻的三關都通過。 |
| [2 倍時風險超標](examples/volatility-stress.csv) | 6 | 7.4 | 57.4/100 · C | 最大單筆初始風險達 2.1%，超過 2% 預算。本金回撤觸及 30%。 |
| [10 倍時保證金吃緊](examples/margin-stress.csv) | 4 | 13.8 | 61.8/100 · C | 開倉槓桿升至 22 倍。按範例假設的 5% 計算，原始保證金需求達權益的 110%。 |

用以下指令檢查[儲存庫測試](tests/)與[技能測試](skill/tests/)。[回報問題](https://github.com/HsinPu/trading-strategy-scorecard/issues)時附 Python 版本、指令和可重現的最小合成資料，請移除帳戶資訊。

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 -m unittest discover -s skill/tests -v
```

## 8. 參考來源與授權

下列 16 篇文獻與[來源索引](docs/README.md)提供績效衡量、統計及回測解讀的背景。五場跨度、5／60 場視窗、目標點數、倍率規則、配分、評級限制及範例費率均由本專案設定，尚未經跨市場校準。

| 出處 | 參考主題 | 本機存檔 |
| --- | --- | --- |
| Bailey, Borwein, López de Prado & Zhu · [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf) | 過度擬合機率與 CSCV | [存檔](docs/references/bailey-backtest-overfitting.pdf) |
| Bailey & López de Prado · [The Deflated Sharpe Ratio](https://davidhbailey.com/dhbpapers/deflated-sharpe.pdf) | 多重試驗與非常態報酬 | [存檔](docs/references/bailey-deflated-sharpe.pdf) |
| Harvey & Liu · [Evaluating Trading Strategies](https://www.stat.berkeley.edu/~aldous/157/Papers/harvey.pdf) | 證據與統計顯著性 | [存檔](docs/references/harvey-liu-evaluating-trading-strategies.pdf) |
| CME Group · [Moving Beyond the Illusion of Backtests](https://www.cmegroup.com/articles/2026/moving-beyond-the-illusion-of-backtests.html) | 選案偏誤與回測限制 | [存檔](docs/references/cme-moving-beyond-backtests.md) |
| Portfolio Lab · [Deflated Sharpe ratio](https://portfolio-lab.net/knowledge/deflated-sharpe-ratio) | DSR 解讀 | [存檔](docs/references/portfoliolab-deflated-sharpe.md) |
| ml4trading · [Deflated Sharpe Ratio](https://www.ml4trading.io/docs/diagnostic/methods/deflated-sharpe-ratio/) | DSR 實作說明 | [存檔](docs/references/ml4trading-deflated-sharpe.md) |
| Quant Memo · [Walk-Forward Efficiency Ratio](https://quantmemo.com/concepts/walk-forward-efficiency-ratio) | 前推效率 | [存檔](docs/references/quantmemo-walk-forward-efficiency.md) |
| QuantMonitor · [System Quality Number (SQN)](https://quantmonitor.net/system-quality-number-sqn/) | 系統品質指標 | [存檔](docs/references/quantmonitor-sqn.md) |
| Wikipedia · [Sharpe ratio](https://en.wikipedia.org/wiki/Sharpe_ratio) | 夏普比率定義 | [存檔](docs/references/wikipedia-sharpe-ratio.md) |
| Investopedia · [What's a Good Sharpe Ratio](https://www.investopedia.com/ask/answers/010815/what-good-sharpe-ratio.asp) | 夏普比率解讀 | [存檔](docs/references/investopedia-good-sharpe.md) |
| TraderEdge · [Profit Factor, Win Rate & Expectancy](https://traderedge.app/blog/profit-factor-win-rate-expectancy) | 淨期望值與獲利因子 | [存檔](docs/references/traderedge-profit-factor.md) |
| BlockWest · [Measuring performance](https://blockwest.co/learn/trading-performance-metrics-explained) | 風險與報酬衡量 | [存檔](docs/references/blockwest-performance-metrics.md) |
| Stratifyre · [Performance Metrics](https://stratifyre.com/docs/backtesting/performance-metrics/) | 回測指標定義 | [存檔](docs/references/stratifyre-performance-metrics.md) |
| QuantPower · [Read a Strategy Backtest Report](https://quantpower.tech/backtest-performance-metrics) | 回測報告解讀 | [存檔](docs/references/quantpower-backtest-report.md) |
| StrategyQuant · [Ranking (Fitness)](https://strategyquant.com/doc-new/ranking/) | 排名與最佳化準則 | [存檔](docs/references/strategyquant-ranking.md) |
| TraderEdge · [What Is EdgeScore?](https://traderedge.app/blog/what-is-edgescore) | 綜合評分的設計案例 | [存檔](docs/references/traderedge-edgescore.md) |

台指期每點價值可查臺灣期貨交易所的[臺股期貨契約規格](https://www.taifex.com.tw/cht/2/tX)，名目部位與保證金的關係可查[保證金訂定方式](https://www.taifex.com.tw/cht/5/margingReqIndexFut?menuid1=12)。範例中的 5% 和 4% 僅供示範，正式研究須核對適用期間的費率及規則。

程式與技能依 [MIT 授權](LICENSE)發布。來源存檔的著作權歸原作者所有。本工具僅供研究。
