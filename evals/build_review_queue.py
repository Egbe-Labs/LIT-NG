"""Build evidence candidates for independent human ground-truth review.

Candidate retrieval is not an answer key and is never sent to Savant.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

from evals.framework import ROOT, load_json

SECTIONS = ROOT / "data/corpus/sections.jsonl"
OUTPUT = ROOT / "evals/ground_truth_review_queue.json"
STOP = {"does", "what", "which", "under", "with", "from", "into", "that", "this", "have", "every", "explain", "analyse", "compare", "identify", "original", "proposed"}


def terms(value: str) -> list[str]:
    return [word for word in re.findall(r"[a-z0-9]+", value.lower()) if len(word) > 3 and word not in STOP]


def load_sections() -> list[dict]:
    with SECTIONS.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]


def rank(question: str, sections: list[dict], limit: int = 8) -> list[dict]:
    query = terms(question)
    scored = []
    for section in sections:
        title = section["title"].lower()
        heading = section["heading"].lower()
        body = section["text"].lower()
        score = sum(8 for term in query if term in title) + sum(4 for term in query if term in heading) + sum(1 for term in query if term in body)
        if re.search(r"section\s+(\d+[a-z]?)", question, re.I):
            wanted = re.search(r"section\s+(\d+[a-z]?)", question, re.I).group(1).lower()
            if section["section"].lower() == wanted:
                score += 30
        if score:
            scored.append((score, section))
    scored.sort(key=lambda item: (-item[0], item[1]["document_id"], item[1]["page"]))
    return [{
        "score": score, "section_id": section["section_id"], "citation_id": section["citation_id"],
        "title": section["title"], "section": section["section"], "heading": section["heading"],
        "page": section["page"], "excerpt": section["text"][:1200],
    } for score, section in scored[:limit]]


def main() -> int:
    sections = load_sections()
    questions = load_json(ROOT / "evals/reasoning_questions.json")["questions"] + load_json(ROOT / "evals/decision_questions.json")["questions"]
    queue = {
        "schema_version": "1.0", "status": "CANDIDATE_EVIDENCE_NOT_GROUND_TRUTH",
        "instructions": "A human reviewer must inspect the original PDF and record verified answers separately. Candidate ranking must not be treated as an answer.",
        "items": [{"id": q["id"], "question": q["question"], "candidates": rank(q["question"], sections), "review_status": "pending_human_review"} for q in questions],
    }
    OUTPUT.write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"questions": len(queue["items"]), "sections": len(sections), "items_with_candidates": sum(bool(item["candidates"]) for item in queue["items"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

