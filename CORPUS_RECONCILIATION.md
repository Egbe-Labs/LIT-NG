# Corpus reconstruction findings

Generated 2026-12-16 from `source documents/NASS_Complete_Archive.zip` and the five
supplemental PDFs. The originals were not modified.

- Source candidates: 185 PDFs (180 archive, 5 supplemental).
- Included: 178 unique PDFs and 6,541 pages, matching the reported baseline.
- Excluded: 3 non-Constitution Unclassified PDFs and 4 exact SHA-256 duplicates.
- Extracted text: 13,035,112 characters; chars/4 estimate 3,258,778 tokens.
- The token estimate is about 2.4% below the reported ~3.34M. Page/document counts
  match; the difference is consistent with extraction/whitespace variation and was
  not forced away.
- 339 pages are OCR candidates and 473 pages have heuristic encoding warnings.
- PRA 2014: 62 pages; pages 60–61 are suspicious under the current heuristic. Its
  text must not be treated as repaired/verified until targeted inspection succeeds.
- One page (Trade Union (Amendment) Act 2005, PDF page 4) has a malformed content
  stream and is recorded as requiring OCR.
- Constitutional coverage contains the 1999 Constitution and First/Third Alteration
  Acts. Second, Fourth and Fifth Alteration Acts are absent. The Sixth Alteration
  supplemental document is classified as a proposed Bill, not law.
- The supplemental `Nigeria-Tax-Act-2025.pdf` is byte-identical to the archive's
  Nigeria Tax Administration Act 2025 PDF and is excluded; the misleading filename
  is retained in `reconciliation.csv` for investigation.

Potential content duplicates are fingerprinted after exact-hash removal. No equal
normalized-text fingerprint groups were found in this run; this is not a legal or
semantic finding.

