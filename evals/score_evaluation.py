"""Score an evaluation run against independently verified ground truth."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from evals.framework import ROOT, load_json, parse_binary
from evals.verify_ground_truth import verify
from evals.framework import load_pages

DIMENSIONS = {
    "statutory_accuracy": 0.25,
    "cross_document_reasoning": 0.20,
    "citation_accuracy": 0.20,
    "completeness": 0.10,
    "amendment_temporal_reasoning": 0.10,
    "uncertainty_recognition": 0.10,
    "instruction_adherence": 0.05,
}


def weighted_reasoning_score(scores: dict[str, float | None]) -> float:
    applicable = {key: value for key, value in scores.items() if key in DIMENSIONS and value is not None}
    if not applicable:
        raise ValueError("No applicable reasoning dimensions")
    for key, value in applicable.items():
        if not 0 <= float(value) <= 5:
            raise ValueError(f"{key} must be between 0 and 5")
    denominator = sum(DIMENSIONS[key] for key in applicable)
    return sum(float(value) * DIMENSIONS[key] for key, value in applicable.items()) / denominator


def arguments() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("run_dir", type=Path)
    p.add_argument("--reviews", type=Path, help="Independent per-item reasoning dimension scores")
    p.add_argument("--allow-partial", action="store_true", help="Score only verified eligible items")
    return p.parse_args()


def main() -> int:
    args = arguments()
    raw = load_json(args.run_dir / "raw_results.json")
    ground_truth = load_json(ROOT / "evals/ground_truth.json")
    validation, gt_errors = verify(ground_truth, load_pages())
    if gt_errors:
        raise SystemExit("Ground truth validation failed; formal scoring prohibited")
    verified = {item["id"]: item for item in ground_truth["items"] if item["verification_status"] == "verified"}
    if not args.allow_partial and len(verified) != 100:
        raise SystemExit(f"Formal scoring prohibited: only {len(verified)}/100 ground-truth items verified")
    reviews = load_json(args.reviews) if args.reviews else {"items": {}}
    scored = []
    for record in raw["records"]:
        item_id = record["question_id"]
        gt = verified.get(item_id)
        if not gt:
            scored.append({"id": item_id, "eligible": False, "reason": "ground_truth_unverified"})
            continue
        if item_id.startswith("D"):
            answers, errors = parse_binary(record.get("response") or "", [item_id])
            correct = not errors and answers.get(item_id) == gt["expected_answer"]
            scored.append({"id": item_id, "eligible": True, "correct": correct, "score": int(correct), "format_errors": errors})
        else:
            dimensions = reviews.get("items", {}).get(item_id, {}).get("dimensions")
            if not dimensions:
                scored.append({"id": item_id, "eligible": False, "reason": "independent_reasoning_review_missing"})
                continue
            score = weighted_reasoning_score(dimensions)
            scored.append({"id": item_id, "eligible": True, "score": score, "dimensions": dimensions})
    eligible = [item for item in scored if item.get("eligible")]
    total = sum(item["score"] for item in eligible)
    maximum = len(eligible) if raw["suite"] == "decision" else 5 * len(eligible)
    citation_totals = [record.get("citation_metrics", {}) for record in raw["records"]]
    citations = sum(item.get("citation_count", 0) for item in citation_totals)
    valid_citations = sum(item.get("valid_citation_count", 0) for item in citation_totals)
    completed = [record for record in raw["records"] if record.get("status") == "completed"]
    output = {
        "schema_version": "1.0", "run_id": raw["run_id"], "scored_at": datetime.now(timezone.utc).isoformat(),
        "formal": len(verified) == 100, "verified_ground_truth_items": len(verified),
        "eligible_items": len(eligible), "requested_items": len(raw["records"]),
        "score": total, "maximum_score": maximum,
        "percentage": (100 * total / maximum) if maximum else None,
        "citation_validity": (valid_citations / citations) if citations else None,
        "citation_count": citations, "valid_citation_count": valid_citations,
        "mean_latency_seconds": sum(r.get("latency_seconds", 0) for r in completed) / len(completed) if completed else None,
        "prompt_tokens": sum(r.get("usage", {}).get("prompt_tokens", 0) for r in completed),
        "completion_tokens": sum(r.get("usage", {}).get("completion_tokens", 0) for r in completed),
        "api_cost_usd": sum(r.get("api_cost_usd", 0) for r in completed),
        "items": scored,
    }
    (args.run_dir / "scores.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

