"""Audit all frozen evaluation questions without changing their wording."""

from __future__ import annotations

import csv
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from evals.framework import ROOT, load_json, load_pages, select_context

MANIFEST = ROOT / "data/corpus/manifest.csv"
OUTPUT = ROOT / "evals/question_audit.json"
REPORT = ROOT / "evals/QUESTION_AUDIT.md"

REFERENCE_PATTERNS = [
    (r"original 1999 Constitution|original Section 214", "1999 CONSTITUTION OF NIGERIA"),
    (r"Sixth (?:Constitutional )?Alteration", "Constitution of the Federal Republic of Nigeria (Sixth Alteration) Bill"),
    (r"First .*Constitutional Alteration", "CONSTITUTION OF THE FEDERAL REPUBLIC OF NIGERIA (FIRST ALTERATION) ACT, 2010"),
    (r"Third .*Constitutional Alteration", "CONSTITUTION OF THE FEDERAL REPUBLIC OF NIGERIA (THIRD ALTERATION) ACT, 2010"),
    (r"Police Service Commission Act 2001", "POLICE SERVICE COMMISSION ACT"),
    (r"Pension Reform Act 2004", "Pension Reform Act 2004"),
    (r"2011 amendment|Pension Reform \(Amendment\) Act", "PENSION REFORM (AMENDMENT) ACT, 2011"),
    (r"Pension Reform Act 2014", "Pension Reform Act 2014"),
    (r"National Minimum Wage Amendment Act 2011", "NATIONAL MINIMUM WAGE (AMENDMENT) ACT, 2011"),
    (r"Industrial Training Fund Amendment Act 2011", "INDUSTRIAL TRAINING FUND (AMENDMENT) ACT, 2011"),
    (r"Petroleum Industry Act 2021", "Petroleum Industry Act 2021"),
    (r"National Oil Spill Detection and Response Agency Act 2006", "NATIONAL OIL SPILL DETECTION AND RESPONSE AGENCY ACT, 2006"),
    (r"Niger Delta Development Commission.*2000 Act", "NIGER DELTA DEVELOPMENT COMMISSION (ESTABLISHMENT ETC) ACT, 2000"),
    (r"Nigerian Minerals and Mining Act 2007", "NIGERIAN MINERALS AND MINING ACT, 2007"),
    (r"Coastal and Inland Shipping \(Cabotage\) Act 2003", "COASTAL AND INLAND SHIPPING (CABOTAGE) ACT, 2003"),
    (r"Nigerian Oil and Gas Industry Content Development Bill 2010", "NIGERIAN OIL AND GAS INDUSTRY CONTENT DEVELOPMENT BILL"),
    (r"Nigeria Tax Act 2025", "NIGERIA TAX ACT, 2025"),
    (r"Nigeria Tax Administration Act 2025|2025 tax legislation", "NIGERIA TAX ADMINISTRATION ACT, 2025"),
    (r"Nigeria Revenue Service \(Establishment\) Act 2025", "NIGERIA REVENUE SERVICE (ESTABLISHMENT) ACT, 2025"),
    (r"Personal Income Tax Amendment Act 2011", "PERSONAL INCOME TAX (AMENDMENT) ACT, 2011"),
    (r"Companies Income Tax Amendment Act 2007", "COMPANIES INCOME TAX (AMENDMENT) ACT, 2007"),
    (r"Joint Revenue Board.*2025 Bill|Joint Revenue Board document", "JOINT REVENUE BOARD OF NIGERIA (ESTABLISHMENT) BILL, 2025"),
    (r"Electoral Act 2001", "ELECTORAL ACT, 2001"),
    (r"Electoral Act 2006", "ELECTORAL ACT, 2006"),
    (r"Electoral Act 2010", "ELECTORAL ACT, 2010"),
    (r"Electoral Act 2026", "ELECTORAL ACT, 2026"),
    (r"Freedom of Information Act 2011", "FREEDOM OF INFORMATION ACT, 2011"),
    (r"Economic and Financial Crimes Commission.*2002", "ECONOMIC AND FINANCIAL CRIMES COMMISSION (ESTABLISHMENT) ACT, 2002"),
    (r"Economic and Financial Crimes Commission.*2004|Economic and Financial Crimes Commission Establishment Act 2004", "ECONOMIC AND FINANCIAL CRIMES COMMISSION (ESTABLISHMENT) ACT, 2004"),
    (r"Evidence Act 2011", "EVIDENCE ACT, 2011"),
    (r"Advance Fee Fraud and Other Fraud Related Offences Act 2006", "ADVANCE FEE FRAUD AND OTHER FRAUD RELATED OFFENCES ACT, 2006"),
    (r"Fiscal Responsibility Act 2007", "FISCAL RESPONSIBILITY ACT, 2007"),
    (r"Financial Reporting Council of Nigeria Act 2011", "FINANCIAL REPORTING COUNCIL OF NIGERIA ACT, 2011"),
    (r"Debt Management Office Act 2003", "DEBT MANAGEMENT OFFICE (ESTABLISHMENT ETC) ACT, 2003"),
    (r"Anti-Torture Act 2017", "ANTI TORTURE ACT, 2017"),
    (r"National Human Rights Commission Amendment Act 2010", "NATIONAL HUMAN RIGHTS COMMISSION (AMENDMENT) ACT, 2010"),
    (r"Child's Rights Act 2003", "CHILD'S RIGHTS ACT, 2003"),
    (r"Compulsory, Free Universal Basic Education Act 2004", "COMPULSORY, FREE UNIVERSAL BASIC EDUCATION ACT, 2004"),
    (r"Nigerian Communications Act 2003", "NIGERIAN COMMUNICATIONS ACT, 2003"),
    (r"National Information Technology Development Agency.*2007 Act", "NATIONAL INFORMATION TECHNOLOGY DEVELOPMENT AGENCY ACT, 2007"),
]


def norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def best_manifest_match(expected: str, manifest: list[dict]) -> tuple[dict | None, float]:
    target = norm(expected)
    ranked = sorted(((SequenceMatcher(None, target, norm(row["title"])).ratio(), row) for row in manifest), reverse=True, key=lambda x: x[0])
    return (ranked[0][1], ranked[0][0]) if ranked else (None, 0)


def proposed_wording(item_id: str, question: str) -> tuple[str, list[str]]:
    proposed = question
    notes: list[str] = []
    if "Sixth Constitutional Alteration Bill 2026" in proposed:
        proposed = proposed.replace("Sixth Constitutional Alteration Bill 2026", "Sixth Alteration Bill in the corpus")
        notes.append("Removed unsupported 2026 date; the PDF text is undated and its filename is not legal-status evidence.")
    if "current consolidated Nigerian Constitution" in proposed:
        notes.append("Keep as a coverage question; do not infer current consolidation from incomplete alteration Acts.")
    if item_id == "D06":
        notes.append("Retain corpus-status wording: this tests document classification, not enactment in the wider legal system.")
    if item_id == "D38":
        notes.append("Retain corpus-status wording: the document is classified as a Bill.")
    return proposed, notes


def audit() -> dict:
    manifest = list(csv.DictReader(MANIFEST.open(encoding="utf-8-sig")))
    pages = load_pages()
    question_sets = [
        ("reasoning", load_json(ROOT / "evals/reasoning_questions.json")["questions"]),
        ("decision", load_json(ROOT / "evals/decision_questions.json")["questions"]),
    ]
    items = []
    for suite, questions in question_sets:
        for row in questions:
            refs = []
            issues = []
            for pattern, expected in REFERENCE_PATTERNS:
                if re.search(pattern, row["question"], re.I):
                    match, similarity = best_manifest_match(expected, manifest)
                    present = bool(match and similarity >= .70)
                    refs.append({"expected_title": expected, "present": present, "similarity": round(similarity, 3), "matched_document_id": match["document_id"] if present else None, "matched_title": match["title"] if present else None})
                    if not present:
                        issues.append(f"Referenced source not confidently matched: {expected}")
            selected = select_context(pages, row["question"], "E01", 214)
            selected_docs = list(dict.fromkeys((page["document_id"], page["title"]) for page in selected))
            intended_ids = {ref["matched_document_id"] for ref in refs if ref["present"]}
            routed_ids = {doc_id for doc_id, _ in selected_docs}
            if intended_ids and not (intended_ids & routed_ids):
                issues.append("E01 selected document does not match any confidently identified referenced source.")
            multi = any(term in row["question"].lower() for term in ("compare", "collectively", "relationship", "across", "evolution", "both", "corpus-wide")) or len(refs) > 1
            if multi:
                issues.append("E01 is inherently context-limited; use E02–E04 for substantive scoring.")
            proposed, wording_notes = proposed_wording(row["id"], row["question"])
            items.append({
                "id": row["id"], "suite": suite, "original_question": row["question"],
                "proposed_question": proposed, "wording_changed": proposed != row["question"],
                "wording_notes": wording_notes, "references": refs,
                "e01_documents": [{"document_id": doc_id, "title": title} for doc_id, title in selected_docs],
                "multi_document": multi, "issues": issues,
                "review_status": "needs_review" if issues or wording_notes else "ready_for_pilot",
            })
    return {"schema_version": "1.0", "canonical_source": "EVAL.md", "frozen_wording_preserved": True, "items": items}


def main() -> int:
    data = audit()
    OUTPUT.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    counts = {status: sum(item["review_status"] == status for item in data["items"]) for status in {item["review_status"] for item in data["items"]}}
    missing = sum(not ref["present"] for item in data["items"] for ref in item["references"])
    changed = sum(item["wording_changed"] for item in data["items"])
    lines = ["# Evaluation question audit", "", "Canonical wording in `EVAL.md` and the frozen datasets was not changed.", "", f"- Questions audited: {len(data['items'])}", f"- Proposed wording changes: {changed}", f"- Unmatched referenced-source occurrences: {missing}", "", "## Items requiring review", ""]
    for item in data["items"]:
        if item["review_status"] == "needs_review":
            lines += [f"### {item['id']}", "", f"Original: {item['original_question']}", "", f"Proposed: {item['proposed_question']}", ""] + [f"- {issue}" for issue in item["wording_notes"] + item["issues"]] + [""]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"questions": len(data["items"]), "counts": counts, "missing_reference_occurrences": missing, "wording_changes": changed}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

