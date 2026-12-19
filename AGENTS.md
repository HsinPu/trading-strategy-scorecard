# Trading Strategy Scorecard v3.2.0

Use [SKILL.md](skill/SKILL.md) and the [scoring contract](skill/references/scorecard.md) for Codex, Hermes, Claude Code, Gemini CLI, Copilot, Cursor and Aider. Run from skill/ or prefix scripts and templates with skill/ from this root.

- Confirm audit facts. Never supply invented values or convert missing execution evidence to passed checks.
- Use the CLI as the scoring authority. Report missing data or vetoes without a score. Include quality, grade limits, coverage, readiness, weakest items and warnings. Close each review with the CLI summary from SKILL.md, including overall points out of 100 and a reasoned live decision. No trading approval, trading instructions or profit promises.
- Keep the runtime standard-library only. Separate input analytics, policy and CLI. Change anchors or weights only for explicit version work. Sync VERSION, model.py, skill metadata, both READMEs, references, adapters and examples.
- Run `python -B -X utf8 -m unittest discover -s tests -v` and `python -B -X utf8 -m unittest discover -s skill/tests -v` before release. Publish synthetic fixtures only. See [MEMORY.md](MEMORY.md).
- Keep both READMEs aligned by section. Check commands, CSV headers, profile names, scoring thresholds and link targets in both languages before publishing.
- See [G](skill/references/resilience.md). Preserve grade caps and capital vetoes in CLI and library tests. Distinguish declared bounds, observed risk and independent engine reruns. Do not extrapolate a safe operating range.
- In v3.2.0, report peak and opening-capital drawdown crossings separately. Preserve earlier crossings at intermediate multiples. Check each active volatility run against the lower of the declared budget and 3%. Keep missing capital marks explicit in migration tests.
- Require 1.5×, 2×, 3×, 5× and 10× volatility reruns. Compare original and effective F1 evidence in `summary.resilience.margin_stress`. Keep hypothetical margin utilization separate from the engine's confirmed funding shortfall. Recheck both languages against the seven layer weights, execution profiles, synthetic examples and source index.
