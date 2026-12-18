import json
from pathlib import Path

import pytest

from evals.build_datasets import extract_questions
from evals.framework import assert_no_ground_truth_leak, parse_binary, select_context
from evals.score_evaluation import weighted_reasoning_score


ROOT = Path(__file__).resolve().parents[1]


def test_spec_preserves_all_100_ids():
    reasoning, decisions = extract_questions((ROOT / "EVAL.md").read_text(encoding="utf-8"))
    assert len(reasoning) == len(decisions) == 50
    assert reasoning[0]["id"] == "R01" and reasoning[-1]["id"] == "R50"
    assert decisions[0]["id"] == "D01" and decisions[-1]["id"] == "D50"


def test_binary_parser_detects_missing_duplicate_and_invalid_answers():
    answers, errors = parse_binary("D01: YES\nD01: NO\nD02: MAYBE", ["D01", "D02"])
    assert answers["D01"] == "NO"
    assert any("duplicate" in error for error in errors)
    assert any("invalid" in error for error in errors)
    assert any("missing answer: D02" in error for error in errors)


def test_weighted_score_renormalises_non_applicable_dimensions():
    result = weighted_reasoning_score({"statutory_accuracy": 5, "citation_accuracy": 3, "completeness": None})
    assert result == pytest.approx((5 * .25 + 3 * .20) / .45)


def test_ground_truth_leakage_guard():
    with pytest.raises(ValueError):
        assert_no_ground_truth_leak("verification_status expected", ROOT / "evals/ground_truth.json")


def test_all_context_configurations_are_supported():
    pages = [
        {"document_id": "a", "title": "Police Act", "text": "police service", "citation_id": "a:p1"},
        {"document_id": "b", "title": "Tax Act", "text": "revenue", "citation_id": "b:p1"},
    ]
    assert len(select_context(pages, "police", "E01", 1)) == 1
    assert len(select_context(pages, "police revenue", "E02", 1)) == 2
    assert len(select_context(pages, "x", "E03", 1)) == 2
    assert {p["document_id"] for p in select_context(pages, "x", "E04", 1)} == {"a", "b"}


def test_original_constitution_route_beats_keyword_noise():
    pages = [
        {"document_id":"training","title":"NIGERIA POLICE FORCE TRAINING INSTITUTIONS ACT, 2025","text":"police force","citation_id":"training:p1"},
        {"document_id":"constitution","title":"1999 CONSTITUTION OF NIGERIA","text":"section 214","citation_id":"constitution:p1"},
    ]
    selected = select_context(pages, "Does Section 214 of the original 1999 Constitution establish the Nigeria Police Force?", "E01", 214)
    assert {page["document_id"] for page in selected} == {"constitution"}

