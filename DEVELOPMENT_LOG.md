# Development progress log

## 2026-12-16

- Read the required handoff documents and confirmed all FR-01 through FR-10 remain in scope.
- Independently inventoried the NASS archive: 180 PDFs total (176 Legislation, 4 Unclassified).
- Confirmed the only retained Unclassified item should be the 1999 Constitution.
- Located five supplemental PDFs: PIA 2021, PRA 2004, PRA 2014, Nigeria Tax Act 2025, and the Sixth Alteration Bill.
- Added the first reproducible corpus preparation implementation and unit tests.
- Assumption: an archive path under `Legislation/Acts` is evidence of NASS classification, but not sufficient proof of current legal force. Manifest status therefore remains `enacted_status_unverified` pending legal-status validation.
- Assumption: the Sixth Alteration supplemental PDF is proposed legislation and is classified as a Bill regardless of ambiguous filename wording.
- Environment blocker encountered: sandboxed Windows processes failed with error 1920. Read-only inspection and development commands required the approved outside-sandbox execution path.
- First full extraction found at least one malformed PDF content stream. The pipeline was updated to preserve the page, record its extraction error, and require OCR rather than abort the corpus build.
- First completed build independently reproduced 178 included PDFs and 6,541 pages. It found four exact duplicates and excluded three non-Constitution Unclassified PDFs.
- The first extraction yielded 22,938,196 characters (5,734,549 characters/4), not the reported ~3.34M estimate. Layout-mode whitespace was a material contributor, so plain text became the primary extraction mode for a fair rerun.
- The supplemental file named `Nigeria-Tax-Act-2025.pdf` is byte-identical to the archive's `NIGERIA TAX ADMINISTRATION ACT, 2025`; it is excluded as an exact duplicate and the misleading source filename remains visible in reconciliation.
- Added curated supplemental metadata so the misspelled Sixth Alteration filename is unambiguously classified as a proposed Bill, never enacted law.
- Final plain-text run: 178 documents, 6,541 pages, 13,035,112 characters and 3,258,778 chars/4 estimated tokens. The estimate is ~2.4% below the reported ~3.34M; counts were not forced.
- Confirmed staged PDFs match manifest SHA-256 hashes. Found 339 OCR candidates and 473 heuristic encoding warnings; PRA 2014 pages 60–61 require inspection.
- Confirmed the Second, Fourth and Fifth constitutional Alteration Acts are absent. The Sixth document remains a proposed Bill.
- Verified the current official SubQ API contract and implemented an isolated Chat Completions adapter. Tests are mocked and explicitly not live; no credential or paid call was used.
- Built the first competition-facing React/Vite frontend vertical slice. It exposes Ask LIT, evidence, trace-map and corpus-health views; uses verified corpus metrics; and labels its constitutional example as demonstration analysis rather than a live Savant result.
- Production frontend build passed. Desktop and mobile pixel captures were inspected; responsive overflow found in the first mobile capture was corrected.
- Integrated `EVAL.md` as the canonical evaluation specification. Added frozen question dataset generation, isolated unverified ground truth, E01–E04 context assembly, Savant run capture, independent evidence validation, binary/reasoning scoring, cost and latency accounting, and Markdown report generation.
- Evaluation integrity rule: formal scoring is blocked until independent reviewers verify statutory evidence. Ground truth is never loaded into the inference runner.
- Implemented the end-to-end full-context vertical slice: FastAPI request orchestration, 178-document context assembly, Savant structured request, local exact-excerpt citation validation, status/coverage warnings and interactive React rendering.
- Live smoke test passed against `subq-savant-1.4` (51 prompt, 26 completion tokens).
- Approved live full-corpus run completed with 4,156,407 provider-reported prompt tokens, 5,169 completion tokens, 316.944 seconds latency and `finish_reason=stop`. Application context was not truncated.
- The first full run returned eight document-level citations and no structured claims. Four excerpts resolved uniquely to exact local pages; four remain unverifiable. The UI displays this 50% citation validity and does not promote unverifiable evidence.
- Tightened future structured output to require page-level `:pN` IDs plus non-empty claims and citations. Cached the audited first run so the demo can render without another large-context charge.
- Added full-context preflight estimates, explicit confirmation for uncached questions, per-question SHA-256 caches, asynchronous trace jobs and frontend progress polling. Cached questions do not trigger a provider call.
- Added a deterministic corpus-derived knowledge graph: 249 nodes (178 documents, 71 rule-based entities) and 389 evidence-labelled relationships. Textual mentions and unresolved amendment language are explicitly distinguished from verified legal relationships.
- Hardened provider disconnects into controlled job errors; the system never retries a large-context request silently.
- Ran three preserved live E01 pilot iterations for D01–D02. The pilots exposed two routing gaps and one strict-format failure; explicit original-Constitution routing fixed them. Final pilot returned valid `D01: YES` and `D02: NO` using the correct 137-page Constitution, with full document provenance and usage recorded.
- Formal pilot scoring remains blocked pending independent human ground-truth review; local corpus review is recorded as provisional only.
- Audited all 100 frozen evaluation questions for corpus-source availability, wording, Bill/Act status, E01 routing and multi-document suitability. All referenced-source occurrences matched the corpus; no E01 document mismatches remain.
- Preserved canonical wording and recorded proposed corrections separately. R01 and D03 remove the unsupported `2026` date from the Sixth Alteration Bill description; R10, D06 and D38 retain explicit coverage/classification cautions.
- Audit result: 61 items ready for pilot, 35 inherently multi-document items correctly marked E01 context-limited, and 5 wording/status caution records (with overlap). All 25 tests pass.
- Built a page-provenance section/subsection candidate index and a separate 100-item human ground-truth review queue. Refined duplicate handling selects operative section 214 at Constitution PDF page 76 over the contents-page entry.
- PRA 2014 remains encoding-defective and is excluded from section evidence until targeted OCR/repair; it is not silently presented as verified statutory text.
- Installed Tesseract 5.5.3 locally and completed targeted OCR of all 62 PRA 2014 pages at 250 DPI. The original PDF remained unchanged. OCR produced 138,497 characters with mean garble score 0.00089; output remains `ocr_unverified` pending PDF comparison.
- Created `corpus_repaired.jsonl` as a separate 6,541-page overlay with 62 repaired PRA pages, original-text hashes, stable page/citation IDs and extraction provenance. The immutable base `corpus.jsonl` was not modified.
- Recovered 120 ordered PRA 2014 section candidates; contribution section 4 resolves to PDF page 8. Application, evaluation and graph inputs now use the repaired overlay while preserving explicit OCR verification status.
- First fresh repaired-corpus full-context request ended with a provider `RemoteDisconnected` after about six minutes. The controlled job error was preserved and no automatic retry occurred. Full-context assembly was then whitespace-compacted without dropping documents, pages, citation IDs or statutory text to reduce transport/token overhead before any approved retry.

## 2026-12-18 — Trace history, benchmarks and trace-linked graphs

- Added `GET /api/history`, sourced only from successful, non-empty trace cache records bound to the current corpus hash. Failed, incomplete and stale-corpus runs are excluded.
- Added `GET /api/benchmarks`, exposing all 50 reasoning and 50 binary questions plus the four context configurations without loading or exposing the independent ground-truth dataset.
- Added frontend navigation and views for **History** and **Benchmarks**. Historical runs show the complete returned output, claims, citations, warnings and provider metadata; benchmark questions can be opened directly in Ask LIT.
- Replaced the disconnected graph experience for trace results with an evidence graph attached to every live and historical trace: question → claims → cited provisions/documents, with local citation status and corpus gaps visible.
- Added backend tests for successful-run filtering, corpus-hash binding and non-exposure of benchmark answers.
- Verification: Vite production build passed. Python test execution is blocked on this host because Windows denies reads from locally installed pytest packages; the runtime also lacks project dependencies, so the full backend suite has not been claimed as passing.

## 2026-12-18 — Corpus-wide law-to-law knowledge graph

- Replaced the agency/word-mention graph with a genuine legislative network containing only corpus law documents as nodes.
- Added directed, evidence-bearing relationships for `amends`, `repeals`, `replaces`, `implements`, `operates_under` and `references`; title-derived amendment links are dashed and explicitly marked for review.
- Rebuilt `data/corpus/knowledge_graph.json`: 178 law nodes, 75 connected laws and 87 directed links. Bills, enacted-status-unverified Acts and the Constitution remain distinct document categories; missing laws are not fabricated as nodes.
- Replaced the frontend graph page with a large SVG network using arrowheads, cross-links, relationship colours, law search, relationship filters, zoom controls, node/edge selection and a cited-evidence inspector.
- Kept trace-specific evidence graphs separate from the corpus-wide legislative graph.
- Verification: 9 targeted backend tests passed and the Vite production build passed.

## 2026-12-18 — Selectable multi-question benchmark batches

- Verified from SubQ documentation that Savant has no separately documented Batch API; it supports multiple questions in one Chat Completions/Responses prompt and strict structured array output.
- Added manual benchmark selection and 10/20/30/50 presets scoped to the visible reasoning or binary suite.
- Added full-corpus batch preflight, explicit cost/risk confirmation, asynchronous execution, exact question-ID completeness checks, local citation-ID validation and persistent machine-readable results under `evals/results/ui-batches/`.
- Ground-truth files are never loaded into the batch inference path. Provider disconnects are marked `provider_outcome_unknown`, record that tokens may have been consumed and are never retried automatically.
- Verification: 39 backend tests passed, frontend production build passed, and a non-inference 10-question preflight verified 178 documents / 6,541 pages / approximately 3.45M estimated input tokens.

# 2026-12-18 — Competition demo video

- Produced a self-contained 1920×1080 MP4 product demo from local application screenshots and cached successful trace evidence; no Savant request was made.
- Demo covers the corpus scale, full-context question flow, the successful 4,156,407-input-token constitutional trace, local citation validation, status warnings, legislative graph and all ten functional capabilities.
- Verified the final MP4 container signature (`ftypisom`), resolution (1920×1080) and duration (38.04 seconds).
- Added a reproducible browser/canvas renderer and local upload helper under `tools/`; no new packages were downloaded.

# 2026-12-18 — Long request reliability repair

- Investigated empty conflict traces and failed multi-question Benchmarks. Both used a non-streaming Chat Completions call, vulnerable to the provider's documented five-minute idle timeout. Benchmarks also required all selected answers in one response and discarded otherwise useful partial work.
- Switched the isolated Savant adapter to documented Chat Completions SSE streaming. It assembles content deltas, captures final usage, requires `[DONE]`, and rejects a truncated or invisible answer. Official reference: https://docs.subq.ai/endpoints/chat-completions-api/.
- Changed corpus-wide conflict trace to an uncapped, bounded 12-candidate response with explicit non-exhaustiveness and status warnings. This is a potential-conflict scan, not a claim that every legal conflict has been found.
- Split selected Benchmarks into groups of at most five, each with the full corpus, and checkpointed answer groups to `evals/results/ui-batches/`. Preflight now counts every full-corpus request in the cost estimate. The UI displays progress and saved partial answers after a later failure.
- Verified 19 relevant tests and the frontend production build. A tiny live Savant streaming smoke test succeeded with 46 input and 24 output tokens, `finish_reason=stop`. No paid full-corpus rerun was performed pending explicit approval under `AGENTS.md`.
- SubQ's current public model page lists Savant input, cached input and output as free (https://docs.subq.ai/using-the-api/models/); organization-specific console billing remains authoritative. Full-corpus preflight now uses measured current-corpus prompt usage (3,910,092 tokens) rather than the lower character/4 estimate.
- The user approved one full-corpus conflict verification request. It remained open and then failed with a 900-second socket read timeout; no complete answer was cached. A separately approved graph-scoped 249-page request also timed out. Both provider outcomes remain unknown for billing; neither was automatically retried.
- Confirmed a tiny structured-output streaming request succeeds (44 input, 93 output tokens), so structured output itself works. Changed the conflict path to use graph-linked source pages, low reasoning effort and a 300-second timeout. If Savant fails, it returns a clearly labelled local review queue with validated page excerpts, not a fabricated conflict conclusion.
- Interactive Benchmarks now defaults to focused domain pages per five-question group; full corpus remains selectable. A live five-question pilot (R01–R05) completed: 19,995 input tokens, 6,074 output, five answers, 14/16 excerpts verified, two unverifiable. All five answers disclosed partial evidence. Inspection found original Constitution section 214 had been omitted from the focused packet; routing now includes explicitly named section pages and their following page. The pilot result is retained under ignored `evals/results/ui-batches/` and was not silently rewritten or rerun.
- Added persisted batch history/reopen endpoints and a Saved batch results selector in the Benchmarks view. Verified the pilot remains accessible after restarting the backend. The live app is running locally on ports 4173 and 8000. The focused packet fix has tests and a production frontend build, but the five-question pilot predates that fix; no claim is made that its partial answers were corrected.
- An 11-question user batch (R50 through R40, job `ddf2eb03391f4d5aa176ccc086d94215`) remained on its first five-question group with zero saved answers after more than 15 minutes. The running server still owns that request; no restart or duplicate call was made during diagnosis. Future batch code now checkpoints each reasoning question separately, sorts IDs consistently, retains groups of up to five only for binary decisions, and uses a 420-second provider read timeout instead of 1800 seconds. These changes are tested locally but will not affect the already running job until the backend can be safely restarted.
- The 11-question job ultimately timed out on group one with zero answers and `provider_outcome_unknown`; its error record is preserved in ignored `evals/results/ui-batches/`. After it ended, the backend was restarted with the new runner. Preflight for the same selection now reports 11 individual reasoning requests and about 243,420 estimated input tokens total. Saved batch runs now show failed jobs and their errors. No replacement 11-question run was started, because provider billing for the timed-out request is unknown.
- With explicit user approval, ran one live R40 verification through the revised one-question batch path (43 selected pages, about 19,014 estimated input tokens). It remained active for 30 minutes with zero visible answers. At the user's direction the local backend was stopped. The stream then ended before `[DONE]`, and the persisted job records zero answers with provider outcome unknown. Billing cannot be determined from the local error. Added and tested a 600-second total runtime guard for future batch requests, with a 180-second socket read limit; the backend was restarted with that guard. This does not establish that R40 can be answered reliably by Savant.

