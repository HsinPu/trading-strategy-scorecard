# Eight evidence checks in v4.4.0

[繁體中文](review.md) · [Paired accounts](walkforward.md) · [Replay protocol](resilience.en.md) · [Synthetic adapter](../scripts/demo.py)

Apply the same policy to individual instruments and portfolios. Keep the 33 items and 1,000 points. These thresholds express research policy. A score has no interpretation as a probability of future profit. Rebuild the manifest and both ledgers for this release. An older result needs its own tagged scorer.

## 1 Validation and the official total

A veto takes priority over missing evidence. Withhold the official score and grade in either case. Otherwise apply [transfer deductions and compression](transfer.md) using the lowest applicable ceiling. Divide that result by ten for the percentage score. Grade it and apply the tightest grade restriction. Show confidence separately.

| Eligible evidence | Ceiling | Grade limit |
|---|---:|---|
| Historical only | 799, further limited by search | B |
| Untouched holdout with at least 90 calendar days and 30 trades | 899 | A− |
| Forward period with at least 180 days and 50 trades | 1,000 | A+ |
| Any eligible period has nonpositive net | 799 | B |
| Eligible, positive net, finite PF below 1.10 | 849 | B+ |

Match strategy and parameters, first disclosure after freeze, unused data and reconciled books. Require a stage start strictly after review_plan.used_through. A forward stage must also start after freeze. Attribute trades by signal and disclose carryovers. The validation label alone cannot elevate a stage. Only eligible forward validation, at least 850 and A−, complete execution checks and no outstanding limits or alerts can reach manual review. This is never trading authorization.

## 2 Search exposure

In review_plan supply mode, source, used_through, universe, training and batches. The cutoff is the last UTC day used in design, selection feedback or rule changes. List positive integer trials and source per batch. Reconcile to selection_audit.trials and max(1, rounds) batches, including the original search if there was no feedback. Keep repeated candidates. See [The Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf) for multiple testing background.

Without an eligible independent period apply this ceiling even when D2 and D5 already earn zero. Retain the existing discounts for those two items. Count historical reuse once. Trial count includes correlated trials.

```text
size = 10 × min(10, floor(log10(trials)))
reuse = 25 × I(rounds ≥ 2 or walk_reused)
stress = 25 × I(stress_reused)
ceiling = 799 − size − reuse − stress
```

## 3 Repeating selection

- static requires an unfitted single fixed rule designed before the first test with at most one batch and no feedback. Send empty universe, training and selection_replays. Ordinary WFE applies.
- nested requires a frozen procedure designed before the first outer test, every candidate ID in universe and an outer window of at most 366 days. Training only sees bars and labels completed through train_end. Supply every trial in every fold. Require at least two different IDs. Rank eligible candidates by highest net per trade, break ties by ascending ID and choose CASH if none qualifies.
- reconstruction is a historically selected procedure whose full search cannot be repeated inside each training cutoff. Submit empty universe and empty candidates in each receipt. Retain observed WFE but give E2 zero and limit the score to 749 and B−. Treat it as research only.

The design uses chronological [time splits](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) and [nested selection](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html). Use [build_nested](../scripts/selection.py) from the trusted engine. Assign provisional model IDs in walk_spec.windows. The replay callback receives only a candidate ID and its own copy of the training prefix. The deployment callback supplies the winner's module records. Register each returned model_id before exporting the final plan. Run the outer account separately. Never load executable code from an evidence file.

Each selection_replays row gives fold_id, model_id, source, prefix_id, candidates, active_modules and modules. Use the manifest's prefix fingerprint of UTC-normalized bars. Each candidate supplies model_id and trades. Match its selected net to the training CAGR. The outer walk trade carries fold_id, model_id and module_id from its signal. A missing candidate or fold withholds the total. Inconsistent winners, timestamps, cutoffs or plan IDs invalidate the submission. A digest alone cannot establish that an engine never read other files.

## 4 Training under the deployed rule

Set training.min_trades ≥ 16, min_pf ≥ 1.10 and min_expectancy ≥ 0 in account currency. Require mean net strictly above min_expectancy. No losses leaves PF null. Count and expectancy still apply.

For every enabled module submit module_id, rule_id computed by selection.rule_identity(model_id, module), trades under the actual rule in isolation and shared trades after competition for capital. Include enabled modules with no entries. Use unique shared IDs. Nested shared receipts must reproduce every order of the winning training account. Each order includes trade_id, symbol, signal_at, entry_at, exit_at, units, gross, fees, slippage and pnl. Supply turnover for proportional costs and actual in-bound features for both module samples.

Multiply D3 by the lesser of the weakest in-bound share on either account and the weakest isolated training pass rate over enabled folds per module. Any isolated or shared failure limits the result to 749 and B−. Report counts, net, PF, mean net and qualification for both samples.

## 5 Reversal, rotation and observed volatility

Require path-inverse and path-rotation for both accounts. The former uses reciprocal prices throughout. The latter starts in the original direction and switches every five sessions per symbol. Start both bases at the first raw open. At each switch use the previous raw and synthetic closes as P and S. Apply S × price ÷ P or S × P ÷ price, respectively. Swap high and low sources on reversal and round to the nearest tick, half up. Preserve timestamps, gaps and execution constraints and reverse directional volume consistently. Recompute signals and orders. No opposite close-to-close move during the active period limits the score to 749 and B−. Nonpositive net or finite PF below 1.10 on either path limits it to 799 and B.

Classify original trades only. Use the most recent session start by signal time. Compare the immediately preceding completed session of that clock group using (high − low) / open against the 45th sorted observation of the preceding 60, excluding the session tested. Require positive range, a nonconstant reference and a value at or above the threshold. Count warmup separately. Require max(30, ceil(symbol trades / 5)) qualifying trades per account and symbol. Thin evidence, nonpositive net or finite PF below 1.10 limits the result to 799 and B.

## 6 Stress coverage

Missing runs or absent two-sided target evidence withhold the score. Observed insolvency vetoes it. Primary and compound stress replays need max(30, ceil(ledger trades / 5)) trades each. A completed but thin or empty replay limits the result to 749 and B−. Give the corresponding G2, G3 or G4 component zero where applicable. E3 handles perturbations. The single-symbol example needs 14 primary replays, three perturbation runs and four compound runs per account, 42 in total.

Record the raw minimum, first nonpositive quote and affected bar count before applying a one-tick floor for the engine. An invalid path earns no affected stress credit and limits the result to 749 and B−. Raw target hit counts on an invalid path provide diagnostics only and cannot establish mandatory coverage. Register assets.entry_ceiling where a fixed entry limit exists. If at least 90% of synthetic closes exceed it, cap at 749 and B−. Check actual rejected orders separately.

## 7 Last 30 and 50 trades

Sort each account by UTC exit time and trade ID. Move each window one trade at a time. Rebase each closed-trade equity path at original capital. Track first failure, worst net, maximum drawdown, failure count and latest observation. Preserve intraday checks separately. Require net above zero, finite PF at least 1.10 when losses exist and absolute drawdown below 10% of opening capital. One failing latest window limits the result to 799 and B. Both failing on a single account limit it to 749 and B−. An unavailable window limits it to 849 and B+. Earlier failures remain visible. Overlapping observations are dependent.

## 8 Platform reconciliation

In cost_spec supply basis, source and rates keyed by symbol. Round-trip fee and slippage are per unit. Each amount is its fixed rate times units plus fee_bps or slippage_bps times two-sided turnover divided by 10,000. Reconcile gross before friction minus fees and slippage to pnl on both accounts and training fills within half a currency unit plus floating-point tolerance. Avoid charging embedded slippage twice. Missing ledgers withhold the total. Contradictions inside the engine ledger invalidate it.

- platform supplies every fixed trade by ID with symbol, signal_at, entry_at, exit_at, units, gross, fees, slippage, pnl and source. For each of clock, volume and roll give an [engine, platform] pair of source labels in cost_spec.alignment. Only matching evidence can preserve existing F6 credit.
- aggregate supplies start, end, trades, pnl and source for disjoint periods covering all fixed exits by UTC day. Align cross-period allocations first. A match still limits the total to 849 and B+ and F6 earns zero.
- assumed supplies no platform rows. Limit the result to 849 and B+ and F6 to zero.

Mismatches limit the result to 749 and B−. Infer equivalent total cost per unit from gross minus statement net divided by total units only if trade counts agree. An annual report cannot establish the fee and slippage breakdown.

## Reproduction

```text
python -B -X utf8 scripts/demo.py sample --nested --dense
python -B -X utf8 scripts/scorecard.py sample/full.json --plan
python -B -X utf8 scripts/scorecard.py sample/full.json --json
python -B -X utf8 -m unittest discover -s tests
```

For [split inputs](scorecard.md#輸入順序) also supply `--selection-replays sample/selection_replays.csv` for nested and reconstruction. Read review, summary and dual. Only compare scored results sharing version, denominator and comparison_key.
