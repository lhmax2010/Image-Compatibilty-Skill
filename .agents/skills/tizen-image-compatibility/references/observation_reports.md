# Additional observation reports

These streamed CSVs are independent of Findings, compatibility/coverage gates and Runtime certification. Summary links and compact counts are available without SQLite. CSV-disabled reports retain aggregate observation counts only.

## Specialist referrals

external-referrals.csv marks pure performance, security-specialist, endurance and product-system requests EXTERNAL_REFERRAL with specialist_result NOT_VERIFIED, including requests carrying a success-like receipt. Original static facts and Finding status remain unchanged; they do not establish a specialist test PASS. Ordinary ABI probes are not converted to specialist certification.
