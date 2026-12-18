# LIT NG — Legislative Intelligence Trace

Don't just search the law. Trace it.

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
