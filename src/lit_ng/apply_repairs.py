"""Apply page-text repairs into a separate corpus overlay, never the base corpus."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "data/corpus/corpus.jsonl"
PRA_REPAIR = ROOT / "data/corpus/repairs/pra_2014/ocr_pages.jsonl"
OUTPUT = ROOT / "data/corpus/corpus_repaired.jsonl"


def load_by_page(path: Path) -> dict[str, dict]:
    with path.open(encoding="utf-8") as handle:
        return {record["page_id"]: record for line in handle if (record := json.loads(line))}


def apply(base: Path = BASE, repair_paths: list[Path] | None = None, output: Path = OUTPUT) -> dict:
    repair_paths = repair_paths or [PRA_REPAIR]
    repairs: dict[str, dict] = {}
    for path in repair_paths:
        repairs.update(load_by_page(path))
    pages = repaired = 0
    with base.open(encoding="utf-8") as source, output.open("w", encoding="utf-8", newline="\n") as target:
        for line in source:
            page = json.loads(line)
            repair = repairs.get(page["page_id"])
            if repair:
                original_text = page["text"]
                page["text"] = repair["text"]
                page["extraction_method"] = repair["extraction_method"]
                page["quality"] = repair["quality"]
                page["repair"] = {
                    "status": repair["verification_status"],
                    "original_text_sha256": hashlib.sha256(original_text.encode("utf-8")).hexdigest(),
                    "repair_source": str(next(path for path in repair_paths if path.name == "ocr_pages.jsonl")),
                    "ocr_exit_code": repair["ocr_exit_code"],
                    "garble_score": repair["garble_score"],
                }
                repaired += 1
            target.write(json.dumps(page, ensure_ascii=False, sort_keys=True) + "\n")
            pages += 1
    unused = sorted(set(repairs) - {json.loads(line)["page_id"] for line in base.open(encoding="utf-8")})
    summary = {"base_corpus": str(base), "output": str(output), "pages": pages, "repaired_pages": repaired, "unused_repairs": unused, "base_modified": False}
    output.with_name("repair_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--repair", type=Path, action="append")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    print(json.dumps(apply(args.base, args.repair, args.output), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

