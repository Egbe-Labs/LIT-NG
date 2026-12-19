# LIT NG — Legislative Intelligence Trace

Don't just search the law. Trace it.

LIT NG is a legislative intelligence tool for tracing amendments, dependencies,
and potential conflicts across laws, with claims tied to source pages. It uses
Subquadratic Savant for long-context legislative reasoning. In a successful live
trace on the Nigerian demonstration corpus, Savant processed 4,156,407 input
tokens across 178 PDFs and 6,541 pages. The tool is designed for use with
legislative collections from any jurisdiction.

## Corpus reconstruction

Original source PDFs remain unchanged under `source documents/`. Rebuild the
processed corpus deterministically with:

```powershell
python -m pip install -e ".[dev]"
lit-ng-corpus
pytest
```

Outputs are written to `data/corpus/`: `manifest.csv`, `reconciliation.csv`,
`text_quality.csv`, `corpus.jsonl`, `summary.json`, and byte-identical staged PDFs.
The directory is generated and intentionally ignored by Git.

Legal status is deliberately conservative: Bills are marked proposed, while archive
placement under Acts does not by itself establish current legal force. OCR candidates
and suspicious encoding are flags for review, not automatically repaired evidence.

## Evaluation

The frozen 50-question reasoning suite and 50-question binary suite are under
`evals/`. See [evals/README.md](evals/README.md) for the integrity workflow. Ground
truth remains separate from inference and formal scoring fails closed until statutory
evidence has been independently reviewed.

## Interactive traces and Benchmarks

The frontend runs at `http://127.0.0.1:4173` and the API at
`http://127.0.0.1:8000` in the local development setup. Savant requests use the
documented streaming Chat Completions API. Long responses are accepted only after
the provider's completion marker; interrupted streams are not silently treated as
finished answers.

The Find conflicts action shows a source-linked review queue while Savant analyzes
selected evidence from the legislative graph. It compares 249 pages from 75 linked
laws in the current corpus. If Savant times out, the queue remains available with
verified page excerpts and an explicit warning that no conflict has been confirmed.
The earlier full-corpus and graph-scoped live conflict attempts both timed out; do
not present this review queue as an exhaustive conflict audit.

Benchmarks defaults to focused pages from relevant laws. Reasoning questions run
one per request; up to five binary decisions share a request. The Full corpus mode remains available for formal context
experiments, with its much larger token estimate shown before submission. Each
completed group is saved under ignored `evals/results/ui-batches/`, and the
Benchmarks page can reopen saved results after an API restart. The first live
five-question pilot completed; its answers predate a subsequent section-page
selection fix and should be treated as preliminary.
