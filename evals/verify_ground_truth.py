"""Validate independently reviewed ground truth against the local corpus.

This script verifies source/page existence and exact evidence containment. It does
not author expected answers and cannot replace independent statutory review.
"""

from __future__ import annotations

import json
from pathlib import Path

from evals.framework import ROOT, load_json, load_pages


def verify(data: dict, pages: list[dict]) -> tuple[dict, list[str]]:
    by_citation = {page["citation_id"]: page for page in pages}
    errors: list[str] = []
    verified = 0
    for item in data["items"]:
        if item["verification_status"] != "verified":
            continue
        if not item.get("reviewer") or not item.get("reviewed_at"):
            errors.append(f"{item['id']}: verified item lacks reviewer/reviewed_at")
        if item["id"].startswith("D") and item.get("expected_answer") not in {"YES", "NO"}:
            errors.append(f"{item['id']}: binary expected_answer must be YES or NO")
        citations = item.get("source_ids", [])
        evidence = item.get("evidence", [])
        if not citations or not evidence:
            errors.append(f"{item['id']}: verified item requires source_ids and evidence")
            continue
        for citation in citations:
            if citation not in by_citation:
                errors.append(f"{item['id']}: missing corpus citation {citation}")
        for quote in evidence:
            if not any(quote in by_citation[c]["text"] for c in citations if c in by_citation):
                errors.append(f"{item['id']}: evidence quote not found verbatim on cited pages")
        verified += 1
    summary = {"verified_items": verified, "total_items": len(data["items"]), "errors": len(errors)}
    return summary, errors


def main() -> int:
    path = ROOT / "evals/ground_truth.json"
    summary, errors = verify(load_json(path), load_pages())
    report = {"summary": summary, "errors": errors}
    (ROOT / "evals/ground_truth_validation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

