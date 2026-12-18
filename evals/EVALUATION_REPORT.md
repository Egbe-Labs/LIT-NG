# LIT NG Savant evaluation framework report

Date: 2026-12-16  
Status: framework validated; live model evaluation and formal statutory scoring pending

## Benchmark inventory

- 50 reasoning questions (`R01`–`R50`) preserved verbatim from `EVAL.md`.
- 50 binary questions (`D01`–`D50`) preserved verbatim from `EVAL.md`.
- Independent ground-truth store contains 100 records, all initially marked
  `unverified`; it is never loaded by the inference runner.
- All ten PRD functional requirements retain explicit evaluation coverage.

## Pilot validation

A two-question, non-billing dry-run pilot was completed before any complete benchmark.
It verified corpus selection, payload construction, run isolation, frozen hashes and
ground-truth non-disclosure. It did not call Savant and is not a model result.

| Experiment | Context | Documents | Pages | Characters |
|---|---|---:|---:|---:|
| E01 | Individual relevant legislation | 1 | 16 | 33,287 |
| E02 | Selected related legislation | 8 | 480 | 1,248,380 |
| E03 | Entire validated corpus | 178 | 6,541 | 14,105,223 |
| E04 | Seeded shuffled full corpus | 178 | 6,541 | 14,105,223 |

E03/E04 are approximately 3.53M tokens by the deliberately rough characters/4
estimate. Actual provider token usage must be taken from a live API response; the
framework records it and must not claim full-context success if the provider rejects
or truncates the request.

## Measurements implemented

- statutory accuracy and reasoning dimensions through independent reviewer scores;
- exact binary accuracy against verified ground truth;
- local citation-ID validity and citation coverage;
- unsupported/invalid citation counts as a hallucination indicator;
- invalid output, missing and duplicate answer detection;
- latency, token consumption, configured API cost, retries/errors and finish reason;
- corpus hash, context size, model ID, experiment, seed and prompt configuration;
- eligible denominators and exclusions for unverified/ambiguous items.

## Integrity and blockers

Formal scoring is intentionally blocked because 0/100 ground-truth records have yet
to complete independent statutory review. Missing Second, Fourth and Fifth
constitutional Alteration Acts, the absent Police Act 2020 and identified text-quality
defects may make some questions unscorable. Such items must be marked unsupported or
ambiguous rather than guessed.

The initial pilot matrix was explicitly a dry run. A live two-item pilot has since
been completed as recorded below. Actual pricing variables still need to be set from
the applicable account terms before cost reporting or complete E01–E04 execution.

## Live pilot update — 2026-12-18

A live E01 pilot was completed for D01–D02 after two preserved diagnostic iterations
identified and corrected document-routing aliases. The final run used the original
1999 Constitution for both questions:

- D01: `YES` — valid output; 92,708 prompt tokens, 44 completion tokens.
- D02: `NO` — valid output; 92,709 prompt tokens, 81 completion tokens, including
  92,672 cached prompt tokens.
- Both responses complied exactly with the required one-line format.
- Run directory: `evals/results/20261218T005231Z-ef088a1f/`.

These answers are not formally scored because independent human-reviewed ground truth
remains incomplete. The local Section 214 text supports provisional D01=YES and
D02=NO, but model-assisted review is not promoted to gold truth.

