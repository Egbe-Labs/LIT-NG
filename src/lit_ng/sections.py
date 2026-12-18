"""Parse stable section/subsection anchors while preserving page provenance."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/corpus/corpus_repaired.jsonl"
OUTPUT = ROOT / "data/corpus/sections.jsonl"
KNOWN_DEFECTIVE_TITLES = {"Pension Reform Act 2014"}

SECTION_START = re.compile(
    r"(?m)^(?P<indent>\s*)(?:(?:section|s\.)\s*)?(?P<number>\d{1,4}[A-Za-z]?)\s*(?:[.\-–—)]|\s{2,})(?P<title>[^\n]{0,180})$",
    re.IGNORECASE,
)
SUBSECTION = re.compile(r"(?m)^\s*\((?P<number>\d{1,3}|[a-z]|[ivxlcdm]+)\)\s+", re.IGNORECASE)


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def looks_garbled(value: str) -> bool:
    if not value:
        return False
    if sum(value.count(char) for char in "\\^_`[]") >= 2:
        return True
    unusual = sum(not (char.isalnum() or char.isspace() or char in ",.;:'’&()/-") for char in value)
    return unusual / len(value) > 0.12


def parse_page(page: dict) -> list[dict]:
    if page.get("title") in KNOWN_DEFECTIVE_TITLES and not page.get("extraction_method", "").startswith("tesseract_"):
        return []
    text = page["text"]
    if page.get("extraction_method", "").startswith("tesseract_"):
        text = re.sub(r"(?m)^(\s*)[-–—.]\s*(\d{1,4}[A-Za-z]?\s*[.])", r"\1\2", text)
        text = re.sub(r"(?m)^(\s*)(\d{1,4}[A-Za-z]?)\s*,", r"\1\2.", text)
    matches = list(SECTION_START.finditer(text))
    records = []
    for index, match in enumerate(matches):
        number = match.group("number").lower()
        # Avoid page furniture and years being mistaken for sections.
        numeric = int(re.match(r"\d+", number).group())
        if numeric == 0 or numeric >= 1900:
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.start():end].strip()
        heading = clean(match.group("title"))
        if len(body) < 12 or looks_garbled(heading) or (heading and not any(char.isalnum() for char in heading)):
            continue
        subsection_numbers = [sub.group("number").lower() for sub in SUBSECTION.finditer(body)]
        records.append({
            "schema_version": "1.0", "section_id": f"{page['document_id']}:s{number}",
            "document_id": page["document_id"], "title": page["title"],
            "section": match.group("number"), "heading": heading,
            "page": page["page"], "page_id": page["page_id"], "citation_id": page["citation_id"],
            "subsection_ids": [f"{page['document_id']}:s{number}:sub{sub}" for sub in subsection_numbers],
            "text": body, "parser": "rule_based_section_v1", "verification_status": "unverified",
        })
    return records


def build(corpus: Path = CORPUS, output: Path = OUTPUT) -> dict:
    candidates: dict[str, list[dict]] = {}
    with corpus.open(encoding="utf-8") as source:
        for line in source:
            page = json.loads(line)
            for record in parse_page(page):
                candidates.setdefault(record["section_id"], []).append(record)
    selected = []
    duplicates = 0
    for section_id, options in candidates.items():
        duplicates += len(options) - 1
        if options[0]["title"] == "Pension Reform Act 2014":
            principal = [record for record in options if 7 <= record["page"] <= 57]
            best = min(principal or options, key=lambda record: (record["page"], -len(record["subsection_ids"]), -len(record["text"])))
            selection_basis = "pra2014_principal_text_pages_then_earliest"
        else:
            best = max(options, key=lambda record: (len(record["subsection_ids"]), len(record["text"]), record["page"]))
            selection_basis = "most_subsections_then_longest_text"
        best["candidate_pages"] = sorted({record["page"] for record in options})
        best["selection_basis"] = selection_basis
        selected.append(best)
    selected.sort(key=lambda record: (record["document_id"], int(re.match(r"\d+", record["section"]).group()), record["section"]))
    documents: set[str] = set()
    with output.open("w", encoding="utf-8", newline="\n") as target:
        for record in selected:
                target.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
                documents.add(record["document_id"])
    return {"sections": len(selected), "documents": len(documents), "discarded_duplicate_candidates": duplicates, "excluded_known_defective_titles": sorted(KNOWN_DEFECTIVE_TITLES), "output": str(output)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", type=Path, default=CORPUS)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    print(json.dumps(build(args.corpus, args.output)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

