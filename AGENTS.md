# Trading Strategy Scorecard v4.0.0

Use [SKILL.md](skill/SKILL.md) and the [scoring contract](skill/references/scorecard.md) for Codex, Hermes, Claude Code, Gemini CLI, Copilot, Cursor and Aider. Run from skill/ or prefix scripts and templates with skill/ from this root.

- Confirm audit facts. Never supply invented values or convert missing execution evidence to passed checks.
- Use the CLI as the scoring authority. Report missing data or vetoes without a score. Include quality, grade limits, coverage, readiness, weakest items and warnings. Close each review with the CLI summary from SKILL.md, including overall points out of 1,000 and 100, all active limits and a reasoned live decision. No trading approval, trading instructions or profit promises.
- Keep the runtime standard-library only. Separate input analytics, policy and CLI. Change anchors or weights only for explicit version work. Sync VERSION, model.py, skill metadata, both READMEs, references, adapters and examples.
- Run `python -B -X utf8 -m unittest discover -s tests -v` and `python -B -X utf8 -m unittest discover -s skill/tests -v` before release. Publish synthetic fixtures only. See [MEMORY.md](MEMORY.md).
- Keep both READMEs aligned by section. Check commands, CSV headers, profile names, scoring thresholds and link targets in both languages before publishing.
- See [G](skill/references/resilience.md). Preserve grade caps and capital vetoes in CLI and library tests. Distinguish declared bounds, observed risk and independent engine reruns. Do not extrapolate a safe operating range.
- Build a v4 manifest from original bars. Require five adaptive and five target levels plus gap and execution. Verify both close directions on every stressed asset. Use joint and single-asset reruns for portfolios. Retain both drawdown maxima, initial risks, source IDs and shortfall timing, including unselected runs.
- Preserve all verified details when no total is allowed. Use the original tag for old results. Keep the project synthetic engine distinct from external execution verification.
