# Maintenance notes

- v2.0.0 rejects missing core risk inputs. Defaulting them to zero could previously award full risk credit. Test missing, nonfinite, string boolean, invalid probability and duplicate-key inputs separately.
- Separate declarations, observed checks and unknowns. Historical selection caps the grade. Evidence coverage includes failed checks. Backtest paths and confidence scores cannot certify live readiness.
- Candidate matrices use aligned decimal daily returns. Repeated trials count toward the DSR search scope. Duplicate paths are removed for CSCV. Rerun stress scenarios in the source engine.
- Use only synthetic fixtures for public tests. Preserve the MIT notice.
- The English and Traditional Chinese READMEs cover the same workflow. A passing CLI test alone does not detect missing tables or outdated migration instructions in one language.
