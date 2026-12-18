# Implementation sequence
1. Scaffold repository, environment, tests and corpus validation CLI.
2. Inspect low-text pages, repair PRA 2014 encoding, targeted OCR; preserve provenance and quality flags.
3. Parse sections, subsections and schedules; validate page mappings against samples.
4. Verify Savant API contract, token budget and credentials; smoke test, then full-context test with approval.
5. Build vertical slice: question answering, citations and cross-Act analysis.
6. Add amendment tracking, conflict detection and temporal status.
7. Build graph and interactive document explorer.
8. Add compliance, gap analysis, policy impact and research reports.
9. Run benchmarks, measure citation accuracy, coverage, latency and cost; document failures.
10. Polish demo and verify current competition submission requirements.

Prioritize a working end-to-end demo before expanding; all ten FRs remain in scope. Do not mark stages complete without tests or evidence.
