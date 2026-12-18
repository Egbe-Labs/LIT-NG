# LIT NG evaluation framework

`EVAL.md` is the canonical specification. Question text is frozen into two JSON
datasets by `python -m evals.build_datasets`. Ground truth is independent, initially
unverified, and never loaded by `run_evaluation.py`.

## Integrity workflow

1. Independently review each answer against local PDF pages and populate
   `ground_truth.json` with citations, verbatim evidence, reviewer and timestamp.
2. Run `python -m evals.verify_ground_truth`. Formal scoring is blocked until all
   eligible ground-truth records pass.
3. Run a two-item pilot, for example:
   `python -m evals.run_evaluation --suite decision --context E02 --pilot`.
4. Inspect raw responses and costs before authorising complete E01–E04 runs.
5. Score and report with `score_evaluation.py` and `generate_report.py`.

Use `--dry-run` to validate payload construction without calling Savant. API prices
are configuration, not assumptions: set `SUBQ_INPUT_USD_PER_M` and
`SUBQ_OUTPUT_USD_PER_M` to the applicable verified rates for the run.

