# Maintenance notes

- v4.4.0 keeps the 33-item subtotal. The default synthetic study has a 749 ceiling and earns 719.47. The nested dense control earns 880.23. Verify the batch rank separately from review eligibility. See [release checks](docs/acceptance-v4.4.md).

- v4.3.0 distinguishes replay coverage from sample sufficiency. The 42/42 default example earns 749 after caps. Use --nested --dense to exercise the manual review branch and verify both CSV additions against full.json. See [acceptance](docs/acceptance-v4.3.md).

- In v4.2.0 keep the fixed and walk accounts separate. Compare retention over matched signal dates and restart target counts at deployment. Use the weaker combined G2/G3 pair at every level. Keep G4 keys in a consistent order so CLI text matches the Python report across processes.
- The v4.2.0 single-asset example has 134 fixed trades and 124 active trades, 38 required replays and a score of 922.674546385154. The two-asset fixture requires 70 replays. Validate both inline and split-file examples against [the release record](docs/acceptance-v4.2.md).

- For user-facing reports, lead with the review verdict and both score scales. A scored result may still fail a check. Only `manual_review` passes the review gate. Keep evidence confidence separate from points and distinguish vetoes from missing inputs.
- The v4.1.0 example completes 19 replays. The two-bar compound runs each have 26 closes against a 30-trade minimum. They earn zero in G4 and still supply realized losses to G1. Check both effects together when refreshing the [acceptance record](docs/acceptance-v4.1.md).
- v4.1.0 keeps 33 items. Preserve the regular and extreme E3 components separately. Compute G1 from the worst realized rates over unchanged accounts and G4 from four category minima. The D2/D5 feedback discount changes points only. Keep DSR and PBO unchanged. Do not reuse v4.0.0 identifiers or rescale old scores.
- v4.0.0 binds full-account replays to a manifest. The adaptive and target groups are both mandatory. Keep each G2/G3 pair together. A thin run contributes zero locally but its observed drawdown persists. Keep the full precision until display. A projected F1 failure and actual shortfall lead to different outcomes.
- Compare the CLI JSON with Python data, including nested dictionary keys. JSON object keys must be strings. Normalize timestamp offsets before grouping sessions and deduplicating trades.
- Run the v3.4.0 test suite and old report consumers on that tag. Version 4 has a different schema, maximum and grading policy.

## Historical versions

- v2.0.0 rejects missing core risk inputs. Defaulting them to zero could previously award full risk credit. Test missing, nonfinite, string boolean, invalid probability and duplicate-key inputs separately.
- Separate declarations, observed checks and unknowns. Historical selection caps the grade. Evidence coverage includes failed checks. Backtest paths and confidence scores cannot certify live readiness.
- Candidate matrices use aligned decimal daily returns. Repeated trials count toward the DSR search scope. Duplicate paths are removed for CSCV. Rerun stress scenarios in the source engine.
- Use only synthetic fixtures for public tests. Preserve the MIT notice.
- The English and Traditional Chinese READMEs cover the same workflow. A passing CLI test alone does not detect missing tables or outdated migration instructions in one language.

- v2.1.0 derives the closing decision after P&L reconciliation. A high grade or full coverage can coexist with a failed execution check. For v2, keep the six-layer total unchanged and test the JSON and text conclusions together.

- v3.0.0 uses seven layers. CSV trade risk uses opening capital. Supplied scenario rows replace the complete JSON array. Distinguish inactive, missing, adverse and insolvent scenarios. First observed crossings can occur before larger multiples recover. Recompute earlier reports under one version before comparing.

- v3.1.0 needs two independent drawdown maxima from the same equity series. A 100 → 80 → 200 → 170 path gives 20% versus peak and 30% versus opening capital. Keep the peak-based insolvency veto separate. Test the seven-column import, missing capital marks and a profitable over-budget observation.
- Validate both READMEs against the implemented grade thresholds and scenario header. The volatility example changes risk and capital drawdown at 2×. The margin example changes both leverage columns at 10×. Distinguish their within-version score difference from the policy change across versions.

- v3.2.0 adds two required volatility runs. A fixture with 200 baseline trades needs at least 40 trades in every required run. An intermediate breach at 8× affects the 10× checkpoint even if the 10× observation recovers. Confirm both the original capital check and the effective F1 decision.
- The 16 archived publications are the shared bibliography for both languages. Official exchange links describe contract mechanics. Example rates, score weights and grade ceilings are local research assumptions.

- v3.3.0 uses the five latest completed ranges and the previous 60 within each group. Keep the unrounded synthetic close across factor changes. A constant schedule should reproduce the fixed control under the same initial price and rounding convention. Test prefix stability and isolation between groups.
- In the two-group synthetic fixture, level 3 ends at 2× for day and 5× for night. Level 10 spans 5.5× to 19×. The current-ratio check uses 5.5×. Rebuild the plan after changing the ranges or levels and regenerate the tagged synthetic batch. A matching identifier alone cannot verify engine reruns.

- v3.4.0 keeps the 5/60 adaptive plan and the five-session point plan independent. Both demo plans use the same 132 session ranges. Rebuild their identifiers when inputs change. Test a scored batch, a funding veto and the legacy path without targets. Keep the 16 archived sources and both exchange links in both guides.
