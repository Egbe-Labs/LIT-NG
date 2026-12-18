from evals.audit_questions import audit


def test_audit_preserves_all_frozen_questions_and_records_proposals_separately():
    data = audit()
    assert len(data["items"]) == 100
    assert data["frozen_wording_preserved"] is True
    assert [item["id"] for item in data["items"][:2]] == ["R01", "R02"]
    assert [item["id"] for item in data["items"][-2:]] == ["D49", "D50"]


def test_unsupported_sixth_bill_year_is_rephrased_only_in_proposal():
    item = next(item for item in audit()["items"] if item["id"] == "R01")
    assert "2026" in item["original_question"]
    assert "2026" not in item["proposed_question"]
