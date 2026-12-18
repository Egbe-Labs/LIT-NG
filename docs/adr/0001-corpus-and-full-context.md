# ADR 0001: Immutable corpus and full-context-first reasoning

Status: accepted, 2026-12-16

LIT NG stages byte-identical PDFs from immutable local sources, extracts page text
with provenance, and gives every document/page/section a deterministic identifier.
Extraction defects remain visible and are never promoted to verified evidence.

The primary reasoning path will send the measured corpus (or an explicitly disclosed
scope when the payload cannot fit) to Savant in full context. Retrieval may support
navigation and diagnostics, but will not silently replace full-context analysis.
All generated claims must pass citation validation against the local page records.

Bills and enacted legislation remain separate types. Archive placement is not proof
of current legal force; temporal/currency claims require independent verification.

