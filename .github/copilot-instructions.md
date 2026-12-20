# Trading Strategy Scorecard

Follow [AGENTS.md](../AGENTS.md) and [SKILL.md](../skill/SKILL.md). Run the CLI for all scores. Confirm audit data, give reasons for vetoes, and close each review with the overall score, quality grade, coverage, execution results and live decision from the CLI summary.

Include [risk and reverse stress](../skill/references/resilience.md) findings, coverage gaps and any required revalidation. Separate peak and opening-capital drawdown crossings. Report the effective initial risk limit, breaches and missing capital observations.

Check volatility evidence at levels 1.5, 2, 3, 5 and 10. Report missing leverage observations and explain any F1 margin override. Distinguish assumed margin rates from observed capital shortfalls.

For new studies use scripts/adaptive.py from skill/ on original session ranges. Freeze factors before the current range enters its group. Replay each level in the source engine with the matching plan_id, then supply --scenarios and --volatility-plan. Report actual factors, warmup counts and range_limit separately from level labels. Identify untagged controls as fixed. Keep synthetic fixtures separate from research evidence.

For point targets, build a separate target.py plan from the last five completed sessions across groups. Match the original timeline and ranges. Replay each path and verify both directions at bar closes across sessions. Pair --target-plan with --target-runs using the target plan_id. Report target_stress, including missing evidence and first crossings in points. Keep the synthetic price anchor distinct from capital. Never fall back to a narrower score after a veto.
