# Trading Strategy Scorecard — GitHub Copilot instructions

Follow `AGENTS.md` in the repository root. It is the single source of instructions for this repo.

Quick summary:
- Score any trading strategy: `python skill/scripts/scorecard.py <metrics.json>` (stdlib Python, no dependencies).
- Build the input from `skill/templates/metrics-template.json`; worked example: `skill/templates/metrics-example.json` (60.4/100, grade C).
- Before scoring, the GIGO audit fields must be confirmed by the user: `costs_included`, `fill_rule` (next_open / next_close), `lookahead_checked`. Never assume they are true.
- Report: total (1 decimal), grade (A+ … D), layer subtotals (A/B/C/D/E), veto status, weakest item, and any `註:` consistency warnings.
- Do not change anchor tables or scoring logic unless asked to release a new version.
