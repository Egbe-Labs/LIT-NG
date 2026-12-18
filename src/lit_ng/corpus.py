"""Reproducible corpus preparation from immutable source material.

The pipeline never edits source PDFs. It stages byte-identical copies, records all
decisions, and treats NASS metadata and filenames as provisional evidence rather
than proof of current legal force.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import shutil
import sys
import unicodedata
import zipfile
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import Iterable

from pypdf import PdfReader

SCHEMA_VERSION = "1.0"
YEAR_RE = re.compile(r"(?<!\d)(19\d{2}|20\d{2})(?!\d)")
BAD_CHAR_RE = re.compile(r"[\ufffd\x00-\x08\x0b\x0c\x0e-\x1f]")
WORD_RE = re.compile(r"[A-Za-z]{2,}")
SECTION_RE = re.compile(r"(?im)^\s*(?:section\s+)?(\d+[A-Za-z]?)\s*[.\-–—)]\s+")
SUPPLEMENTAL_METADATA = {
    "Constitution 6th Allteration.pdf": ("Constitution of the Federal Republic of Nigeria (Sixth Alteration) Bill", "Bill", "proposed"),
    "Nigeria_PensionReformAct2004.pdf": ("Pension Reform Act 2004", "Act", "enacted_status_unverified"),
    "PRA_2014.pdf": ("Pension Reform Act 2014", "Act", "enacted_status_unverified"),
    "Petroleum-Industry-Act-2021-pdf-searchable.pdf": ("Petroleum Industry Act 2021", "Act", "enacted_status_unverified"),
    "Nigeria-Tax-Act-2025.pdf": ("Nigeria Tax Act 2025", "Act", "enacted_status_unverified"),
}


@dataclass
class Candidate:
    source_kind: str
    source_path: str
    archive_path: str
    filename: str
    title: str
    category: str
    legal_status: str
    year: str
    classification_basis: str
    source_url: str = ""
    sha256: str = ""
    size_bytes: int = 0
    included: bool = True
    decision: str = "included"
    duplicate_of: str = ""
    document_id: str = ""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def slug(value: str, limit: int = 60) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return value[:limit].rstrip("-") or "document"


def title_from_filename(name: str) -> str:
    stem = Path(name).stem
    stem = re.sub(r"^\d+_", "", stem)
    stem = stem.replace("_br_", "").replace("_", " ")
    return re.sub(r"\s+", " ", stem).strip()


def clean_title(value: str) -> str:
    value = re.sub(r"(?i)<br\s*/?>", "", value)
    return re.sub(r"\s+", " ", value).strip()


def classify(title: str, archive_path: str, metadata: dict[str, str] | None = None) -> tuple[str, str, str, str]:
    """Return category, legal status, legislative year, and evidence basis."""
    metadata = metadata or {}
    lower = title.lower()
    path_lower = archive_path.lower()
    is_bill = "bill" in lower or "/bills/" in f"/{path_lower}"
    is_constitution = "constitution" in lower
    if is_bill:
        category, status = "Bill", "proposed"
    elif is_constitution and "alteration" not in lower:
        category, status = "Constitution", "enacted_status_unverified"
    else:
        category = "Act" if (" act" in f" {lower}" or "/acts/" in f"/{path_lower}") else "Legislation"
        status = "enacted_status_unverified" if category in {"Act", "Constitution"} else "status_unverified"
    years = YEAR_RE.findall(title)
    if years:
        return category, status, years[-1], "title_year"
    metadata_year = (metadata.get("document_year") or "").strip()
    if YEAR_RE.fullmatch(metadata_year):
        return category, status, metadata_year, "nass_document_year"
    return category, status, "", "year_unresolved"


def _read_archive_metadata(zf: zipfile.ZipFile) -> dict[str, dict[str, str]]:
    try:
        raw = zf.read("metadata.csv").decode("utf-8-sig", "replace")
    except KeyError:
        return {}
    return {row.get("archive_path", ""): row for row in csv.DictReader(io.StringIO(raw))}


def inventory(archive: Path, supplemental_dir: Path) -> tuple[list[Candidate], dict[str, bytes]]:
    candidates: list[Candidate] = []
    payloads: dict[str, bytes] = {}
    with zipfile.ZipFile(archive) as zf:
        metadata = _read_archive_metadata(zf)
        for info in sorted(zf.infolist(), key=lambda x: x.filename.casefold()):
            if info.is_dir() or not info.filename.lower().endswith(".pdf"):
                continue
            path = PurePosixPath(info.filename)
            title = clean_title(metadata.get(info.filename, {}).get("title") or title_from_filename(path.name))
            category, status, year, basis = classify(title, info.filename, metadata.get(info.filename))
            keep = not info.filename.startswith("Unclassified/") or "constitution" in title.lower()
            key = f"archive:{info.filename}"
            data = zf.read(info)
            payloads[key] = data
            candidates.append(Candidate(
                "nass_archive", str(archive), info.filename, path.name, title, category,
                status, year, basis, metadata.get(info.filename, {}).get("download_url", ""),
                sha256_bytes(data), len(data), keep,
                "included" if keep else "excluded_unclassified_non_constitution",
            ))
    for pdf in sorted(supplemental_dir.glob("*.pdf"), key=lambda x: x.name.casefold()):
        data = pdf.read_bytes()
        override = SUPPLEMENTAL_METADATA.get(pdf.name)
        title = override[0] if override else title_from_filename(pdf.name)
        category, status, year, basis = classify(title, pdf.as_posix())
        if override:
            category, status = override[1], override[2]
            basis = "curated_supplemental_metadata+" + basis
        key = f"supplemental:{pdf.name}"
        payloads[key] = data
        candidates.append(Candidate(
            "supplemental", str(pdf), pdf.name, pdf.name, title, category, status,
            year, basis, "", sha256_bytes(data), len(data), True, "included",
        ))
    return candidates, payloads


def deduplicate(candidates: list[Candidate]) -> None:
    seen: dict[str, Candidate] = {}
    for item in candidates:
        if not item.included:
            continue
        prior = seen.get(item.sha256)
        if prior:
            item.included = False
            item.decision = "excluded_exact_duplicate"
            item.duplicate_of = prior.archive_path
        else:
            seen[item.sha256] = item


def stable_ids(candidates: list[Candidate]) -> None:
    for item in candidates:
        if item.included:
            kind = {"Act": "act", "Bill": "bill", "Constitution": "constitution"}.get(item.category, "law")
            item.document_id = f"ng-{kind}-{item.year or 'undated'}-{slug(item.title)}-{item.sha256[:10]}"


def quality_metrics(text: str, page_area: float) -> dict[str, object]:
    chars = len(text.strip())
    bad = len(BAD_CHAR_RE.findall(text))
    alpha = sum(c.isalpha() for c in text)
    printable = sum(c.isprintable() or c in "\n\r\t" for c in text)
    words = WORD_RE.findall(text)
    alpha_ratio = alpha / max(chars, 1)
    printable_ratio = printable / max(len(text), 1)
    suspicious_encoding = bad > 0 or (chars >= 100 and (alpha_ratio < 0.45 or printable_ratio < 0.97))
    needs_ocr = chars < 40 or (chars < 120 and page_area > 100_000)
    return {
        "character_count": chars,
        "word_count": len(words),
        "estimated_tokens": round(chars / 4),
        "bad_character_count": bad,
        "alpha_ratio": round(alpha_ratio, 4),
        "printable_ratio": round(printable_ratio, 4),
        "suspicious_encoding": suspicious_encoding,
        "requires_ocr": needs_ocr,
    }


def normalized_text_fingerprint(text: str) -> str:
    words = re.findall(r"[a-z0-9]+", text.lower())
    normalized = " ".join(words[:4000])
    return hashlib.sha256(normalized.encode()).hexdigest() if normalized else ""


def write_csv(path: Path, rows: Iterable[dict[str, object]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def build(archive: Path, supplemental_dir: Path, output: Path) -> dict[str, object]:
    output.mkdir(parents=True, exist_ok=True)
    documents_dir = output / "documents"
    documents_dir.mkdir(exist_ok=True)
    candidates, payloads = inventory(archive, supplemental_dir)
    deduplicate(candidates)
    stable_ids(candidates)

    manifest_rows: list[dict[str, object]] = []
    quality_rows: list[dict[str, object]] = []
    near_groups: dict[str, list[str]] = {}
    total_pages = total_chars = 0
    jsonl_path = output / "corpus.jsonl"
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as jsonl:
        for item in candidates:
            if not item.included:
                continue
            key = f"archive:{item.archive_path}" if item.source_kind == "nass_archive" else f"supplemental:{item.filename}"
            data = payloads[key]
            staged = documents_dir / f"{item.document_id}.pdf"
            if not staged.exists() or sha256_bytes(staged.read_bytes()) != item.sha256:
                staged.write_bytes(data)
            doc = PdfReader(io.BytesIO(data), strict=False)
            doc_chars = doc_tokens = ocr_pages = encoding_pages = 0
            preview: list[str] = []
            for index, page in enumerate(doc.pages):
                extraction_error = ""
                try:
                    text = page.extract_text() or ""
                except Exception as plain_error:
                    try:
                        text = page.extract_text(extraction_mode="layout") or ""
                    except Exception as layout_error:
                        text = ""
                        extraction_error = f"{type(layout_error).__name__}: {layout_error}"
                box = page.mediabox
                metrics = quality_metrics(text, float(box.width) * float(box.height))
                if extraction_error:
                    metrics["requires_ocr"] = True
                page_no = index + 1
                page_id = f"{item.document_id}:p{page_no}"
                sections = sorted(set(SECTION_RE.findall(text)))
                record = {
                    "schema_version": SCHEMA_VERSION, "document_id": item.document_id,
                    "title": item.title, "legislative_year": item.year or None,
                    "category": item.category, "legal_status": item.legal_status,
                    "page": page_no, "page_id": page_id, "citation_id": page_id,
                    "section_ids": [f"{item.document_id}:s{s.lower()}" for s in sections],
                    "text": text, "extraction_method": "pypdf_text_v2_plain",
                    "quality": {**metrics, "extraction_error": extraction_error},
                }
                jsonl.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
                quality_rows.append({
                    "document_id": item.document_id, "title": item.title, "page": page_no,
                    "page_id": page_id, **metrics, "extraction_error": extraction_error,
                })
                doc_chars += int(metrics["character_count"])
                doc_tokens += int(metrics["estimated_tokens"])
                ocr_pages += int(bool(metrics["requires_ocr"]))
                encoding_pages += int(bool(metrics["suspicious_encoding"]))
                if len(" ".join(preview)) < 20_000:
                    preview.append(text)
            fingerprint = normalized_text_fingerprint(" ".join(preview))
            if fingerprint:
                near_groups.setdefault(fingerprint, []).append(item.document_id)
            manifest_rows.append({
                **asdict(item), "page_count": len(doc.pages), "character_count": doc_chars,
                "estimated_tokens": doc_tokens, "ocr_candidate_pages": ocr_pages,
                "encoding_warning_pages": encoding_pages,
                "staged_path": staged.relative_to(output).as_posix(),
                "content_fingerprint": fingerprint,
            })
            total_pages += len(doc.pages)
            total_chars += doc_chars

    potential_dupes = {doc_id: group for group in near_groups.values() if len(group) > 1 for doc_id in group}
    for row in manifest_rows:
        row["potential_content_duplicate_of"] = ";".join(x for x in potential_dupes.get(str(row["document_id"]), []) if x != row["document_id"])

    manifest_fields = list(manifest_rows[0].keys()) if manifest_rows else []
    write_csv(output / "manifest.csv", manifest_rows, manifest_fields)
    reconciliation = [asdict(item) for item in candidates]
    write_csv(output / "reconciliation.csv", reconciliation, list(reconciliation[0].keys()))
    quality_fields = list(quality_rows[0].keys()) if quality_rows else []
    write_csv(output / "text_quality.csv", quality_rows, quality_fields)
    summary = {
        "schema_version": SCHEMA_VERSION, "documents_included": len(manifest_rows),
        "pages": total_pages, "characters": total_chars,
        "estimated_tokens_characters_div_4": round(total_chars / 4),
        "source_candidates": len(candidates),
        "excluded": dict(Counter(x.decision for x in candidates if not x.included)),
        "potential_content_duplicate_groups": sum(1 for g in near_groups.values() if len(g) > 1),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, default=Path("source documents/NASS_Complete_Archive.zip"))
    p.add_argument("--supplemental-dir", type=Path, default=Path("source documents"))
    p.add_argument("--output", type=Path, default=Path("data/corpus"))
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    missing = [str(p) for p in (args.archive, args.supplemental_dir) if not p.exists()]
    if missing:
        print(f"Missing input: {', '.join(missing)}", file=sys.stderr)
        return 2
    print(json.dumps(build(args.archive, args.supplemental_dir, args.output), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

