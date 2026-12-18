"""Materialise the 100 frozen evaluation questions from EVAL.md.

EVAL.md remains the canonical human-authored source. This script fails closed if
the expected IDs or counts change, preventing accidental benchmark drift.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "EVAL.md"
REASONING = ROOT / "evals/reasoning_questions.json"
DECISIONS = ROOT / "evals/decision_questions.json"
GROUND_TRUTH = ROOT / "evals/ground_truth.json"

QUESTION_RE = re.compile(r"^- ([RD]\d{2}): (.+)$", re.MULTILINE)


def extract_questions(text: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    rows = [{"id": match.group(1), "question": match.group(2)} for match in QUESTION_RE.finditer(text)]
    reasoning = [row for row in rows if row["id"].startswith("R")]
    decisions = [row for row in rows if row["id"].startswith("D")]
    expected_r = [f"R{i:02d}" for i in range(1, 51)]
    expected_d = [f"D{i:02d}" for i in range(1, 51)]
    if [row["id"] for row in reasoning] != expected_r:
        raise ValueError("Reasoning question IDs must be exactly R01–R50 in order")
    if [row["id"] for row in decisions] != expected_d:
        raise ValueError("Decision question IDs must be exactly D01–D50 in order")
    return reasoning, decisions


def empty_ground_truth(reasoning: list[dict[str, str]], decisions: list[dict[str, str]]) -> dict:
    return {
        "schema_version": "1.0",
        "status": "UNVERIFIED_NOT_A_GOLD_STANDARD",
        "instructions": "Complete only by independent review of local statutory sources. Never include this file in model input.",
        "items": [
            {
                "id": row["id"],
                "expected_answer": None,
                "reasoning_rubric": None,
                "statutory_version": None,
                "source_ids": [],
                "sections": [],
                "pages": [],
                "evidence": [],
                "verification_status": "unverified",
                "reviewer": None,
                "reviewed_at": None,
                "notes": "",
            }
            for row in reasoning + decisions
        ],
    }


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    reasoning, decisions = extract_questions(SPEC.read_text(encoding="utf-8"))
    write_json(REASONING, {"schema_version": "1.0", "count": 50, "questions": reasoning})
    write_json(DECISIONS, {"schema_version": "1.0", "count": 50, "questions": decisions})
    if not GROUND_TRUTH.exists():
        write_json(GROUND_TRUTH, empty_ground_truth(reasoning, decisions))
    print("Materialised 50 reasoning and 50 decision questions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

