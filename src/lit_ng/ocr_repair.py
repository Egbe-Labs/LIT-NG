"""Targeted OCR repair for immutable source PDFs with page provenance."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from lit_ng.corpus import quality_metrics

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PDF = ROOT / "source documents/PRA_2014.pdf"
DEFAULT_OUTPUT = ROOT / "data/corpus/repairs/pra_2014/ocr_pages.jsonl"
DOCUMENT_ID = "ng-act-2014-pension-reform-act-2014-66c9195304"


def find_executable(name: str, fallbacks: list[Path]) -> Path:
    found = shutil.which(name)
    if found:
        return Path(found)
    for path in fallbacks:
        if path.exists():
            return path
    raise FileNotFoundError(f"Required executable not found: {name}")


def garble_score(text: str) -> float:
    if not text:
        return 1.0
    suspicious = sum(char in "\\^_`[]{}" or ord(char) == 0xfffd for char in text)
    return round(suspicious / len(text), 6)


def ocr_image(tesseract: Path, image: Path, page: int) -> dict:
    process = subprocess.run(
        [str(tesseract), str(image), "stdout", "-l", "eng", "--psm", "6"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    text = process.stdout.replace("\x0c", "").strip()
    return {
        "schema_version": "1.0", "document_id": DOCUMENT_ID, "title": "Pension Reform Act 2014",
        "page": page, "page_id": f"{DOCUMENT_ID}:p{page}", "citation_id": f"{DOCUMENT_ID}:p{page}",
        "text": text, "extraction_method": "tesseract_5_5_3_eng_psm6_250dpi",
        "ocr_exit_code": process.returncode, "ocr_stderr": process.stderr.strip()[-1000:],
        "garble_score": garble_score(text), "quality": quality_metrics(text, 595 * 842),
        "verification_status": "ocr_unverified",
    }


def repair(pdf: Path, output: Path, pages: list[int] | None = None, workers: int = 2) -> dict:
    pdftoppm = find_executable("pdftoppm", [Path(r"C:\Users\HP\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\poppler\Library\bin\pdftoppm.exe")])
    tesseract = find_executable("tesseract", [Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"), Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe")])
    requested = pages or list(range(1, 63))
    with tempfile.TemporaryDirectory(prefix="lit-ng-pra-ocr-") as temp_name:
        temp = Path(temp_name)
        jobs = []
        for page in requested:
            image = temp / f"page-{page:03d}.png"
            subprocess.run(
                [str(pdftoppm), "-f", str(page), "-l", str(page), "-r", "250", "-png", "-singlefile", str(pdf), str(image.with_suffix(""))],
                capture_output=True, check=True,
            )
            jobs.append((image, page))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            records = list(pool.map(lambda job: ocr_image(tesseract, job[0], job[1]), jobs))
    records.sort(key=lambda record: record["page"])
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    summary = {
        "document_id": DOCUMENT_ID, "source_pdf": str(pdf), "source_pdf_modified": False,
        "pages_requested": len(requested), "pages_ocr_success": sum(r["ocr_exit_code"] == 0 and bool(r["text"]) for r in records),
        "characters": sum(len(r["text"]) for r in records), "mean_garble_score": round(sum(r["garble_score"] for r in records) / len(records), 6),
        "verification_status": "ocr_unverified", "output": str(output),
    }
    output.with_name("ocr_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", type=Path, default=DEFAULT_PDF)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--pages", help="Comma-separated PDF page numbers; default all 62")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    pages = [int(value) for value in args.pages.split(",")] if args.pages else None
    print(json.dumps(repair(args.pdf, args.output, pages, args.workers), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

