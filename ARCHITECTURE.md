# Proposed architecture
Next.js/TypeScript frontend with Tailwind and shadcn/ui; Python FastAPI backend, Pydantic schemas, SQLite metadata, NetworkX graph, PyMuPDF extraction and targeted Tesseract OCR; pytest and frontend tests. These are proposed implementation choices, not fixed user requirements.

Pipeline: immutable PDFs -> validated manifest -> page text and quality checks -> repaired text -> section parsing with page provenance -> explicit/inferred relationship graph -> Savant full-context reasoning -> citation validation -> UI/report.

Expose document browsing, question answering, comparison, conflict review, graph exploration, compliance and policy reports. Suggested response schema: answer, claims, citations (document ID, page, section if verified, supporting excerpt), uncertainty, legal status, coverage warnings. Validate citations against source text and allow opening source pages. Separate model-generated assertions from verified evidence. Use full corpus where measured limits permit; clearly disclose any scoped fallback. Keep provider adapter isolated from business logic.
