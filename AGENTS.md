# Trading Strategy Scorecard v4.4.0

Use [SKILL.md](skill/SKILL.md) and the [scoring contract](skill/references/scorecard.md) for Codex, Hermes, Claude Code, Gemini CLI, Copilot, Cursor and Aider. Run from skill/ or prefix scripts and templates with skill/ from this root.

- Confirm audit facts. Never supply invented values or convert missing execution evidence to passed checks.
- Open every review with the [summary table](skill/references/scorecard.md#評分總結) from the reconciled CLI output. Show the manual-review verdict, both score scales, final grade and eligibility first. Give the main reason and separate confidence before the layers, grade limits, execution evidence and warnings. Preserve official scores when review is blocked. Withhold the score and grade for vetoed or incomplete cases. Never authorize trading or promise returns.
- Keep the runtime standard-library only. Separate input analytics, policy and CLI. Change anchors or weights only for explicit version work. Sync VERSION, model.py, skill metadata, both READMEs, references, adapters and examples.
- Run `python -B -X utf8 -m unittest discover -s tests -v` and `python -B -X utf8 -m unittest discover -s skill/tests -v` before release. Publish synthetic fixtures only. See [MEMORY.md](MEMORY.md).
- Keep both READMEs aligned by section. Check commands, CSV headers, profile names, scoring thresholds and link targets in both languages before publishing. Run the documented inline and split-file examples from a clean checkout. Check every archived citation and both exchange links against the previous release.
- See [G](skill/references/resilience.md). Preserve grade caps and capital vetoes in CLI and library tests. Distinguish declared bounds, observed risk and independent engine reruns. Do not extrapolate a safe operating range.
- Build a v4 manifest from original bars. Require five adaptive and five target levels plus gap and execution. Verify both close directions on every stressed asset. Use joint and single-asset reruns for portfolios. Retain both drawdown maxima, initial risks, source IDs and shortfall timing, including unselected runs.
- Require a search log and the registered deployment and training perturbations. Check original, highest adaptive and every top target parent. Verify doubled total cost and actual additional one-bar and two-bar delays on each leg. Check all replay funding, including altered-parameter probes. Report dual.total_complete against dual.total_required.
- Register the [walk-forward design](skill/references/walkforward.md) before any replay. Require the fixed and active ledgers, dated model IDs, module eligibility, pre-order risk distances and matching volatility measures. Keep the accounts separate until scoring each paired component. Inspect the E2 omissions and E1 module windows. Report the uncapped subtotal and any stage ceiling separately.
- Preserve all verified details when no total is allowed. Use the original tag for old results. Keep the project synthetic engine distinct from external execution verification.

Check review_plan batches, selection replays, deployed training samples, inverse and rotation runs, observed volatility, extreme coverage, recent windows and platform costs. Distinguish numeric ceilings from grade limits. See skill/references/review.en.md.

Report the item subtotal, time and volatility deductions, adjusted score, active ceiling and official score separately. Only compare eligible bundles with matching comparison keys. Research rank cannot override the review gate. See skill/references/transfer.md.
