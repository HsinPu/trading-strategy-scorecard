# v4.4.0 跨期與波動評分 · Transfer and ranking

適用於各商品與共用帳戶，沿用 [33 項](scorecard.md)、[八項驗證](review.md)及所有否決條件。門檻是研究政策。未取得正式總分的報告不計新指標或排名。所有計算保留完整精度。資料需重建計畫、雙帳和回報，版號參與計畫識別碼。

## 正式分數

1. **上限區間。** 先以 33 項小計 summary.uncapped_score 減下列兩項扣分，最低 0，得到 adjusted_score，即 A。C 是所有數值上限的最低值，沒有時為 1,000。令 H = 0.9C。A ≤ H 時正式分為 A，否則為 H + (A − H)(C − H)/(1,000 − H)。例如 C = 679，起點 611.1，A = 800 得 644.08 左右。滿分才映到上限，不會把原分墊高。capped_by 列生效的限制，評級與送審另判。
2. **跨期表現。** 僅取前推完整交易。每筆 R = 費後淨利 ÷ 初始貨幣風險，按平倉時間與交易 ID 排序，前半取 floor(n/2) 筆。以後半平均 R 除以前半平均 R 為保留率 P。另取所有登記窗中平均 R 為正的比例 W，空窗視為未獲利。扣 25(1−P) + 25(1−W) 分。所有保留率限制在 0 到 1，分母非正或沒有資料取 0。這是歷史穩定性檢查，無法直接測得未知未來的報酬。
3. **波動轉換。** 每商品每盤別分開計算已結束場次的 (高−低)/開。最近五場中位數大於再之前 60 場中位數為擴張，其餘含相等為收斂。訊號所在場完全排除。未滿 65 場列 unknown，只計入總體平均。組合按交易所屬商品分型後匯總。每組信用為該組平均 R 對全前推平均 R 的保留率乘 min(1,筆數/20)。扣 50 × (1−兩組較低信用)。缺一種狀態扣足 50 分，代表缺乏佐證。穩定低波動也可能因此受限。
4. **獨立排名。** 只排同版本、分母及 comparison_key 的有效報告。前推 R 總和扣除至多三筆最大正 R，除以原筆數，再除以 max(0.1, sqrt(mean(min(R,0)²)))。分母保留原始所有交易。可以為負，越高越好，相同值同名次。此值與正式分數、評級及送審相互獨立。批次有跨範圍或未評分個案，排名回傳空陣列。

在技能目錄執行 `python -B -X utf8 scripts/scorecard.py a.json b.json --json`，傳入完整研究包。單案查 review.transfer，批次查 research_ranking。先固定選擇方式，再以後段檢驗排名。若後段曾被查看，須標示回顧性驗證。不得為讓特定商品勝出而調權。

## English summary

Use only closed walk-forward trades, sorted by exit and trade ID. R is net P&L divided by initial monetary risk. Ratios below are clipped to [0,1] and set to zero for nonpositive denominators or absent cohorts. Subtract 25 points times the shortfall from one for each of second-half versus first-half mean R and the fraction of profitable registered folds by mean R. The first half contains floor(n/2) observations.

For each symbol and session clock, compare the median relative range (high minus low divided by open) over five completed sessions with the preceding sixty. Strict increases indicate expansion. Pool classified trades across symbols. Unclassified trades stay in the full mean. Each cohort receives its mean R retention versus the full walk mean times min(1,count/20). Deduct 50 times the shortfall from one of the weaker credit. An absent cohort earns zero credit.

Floor the adjusted subtotal at zero. Above 90% of the strictest ceiling, interpolate linearly from that point to the ceiling at 1,000. Keep grade and execution restrictions. For comparable scored bundles, research_ranking orders the sum of R after removing up to three largest winners divided by the original count and by the root mean square of negative parts across all trades, floored at 0.1. Ties share rank. This statistic never changes review eligibility. Freeze the decision before evaluating any later data.
