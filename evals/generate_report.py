"""Generate a submission-ready Markdown report from machine-readable run data."""

from __future__ import annotations

import argparse
from pathlib import Path

from evals.framework import load_json


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    raw = load_json(args.run_dir / "raw_results.json")
    score_path = args.run_dir / "scores.json"
    scores = load_json(score_path) if score_path.exists() else None
    completed = [r for r in raw["records"] if r.get("status") == "completed"]
    errors = [r for r in raw["records"] if r.get("status") == "error"]
    lines = [
        "# LIT NG Savant evaluation report", "",
        f"- Run ID: `{raw['run_id']}`", f"- Suite: {raw['suite']}",
        f"- Experiment: {raw['context_configuration']}", f"- Pilot: {raw['pilot']}",
        f"- Dry run: {raw['dry_run']}", f"- Corpus SHA-256: `{raw['corpus_sha256']}`",
        f"- Completed responses: {len(completed)}/{len(raw['records'])}", f"- Errors: {len(errors)}", "",
        "## Evaluation integrity", "",
        "Ground truth was stored separately and was not included in inference payloads. Formal scores require independently verified statutory evidence and reviewer metadata.", "",
    ]
    if scores:
        lines += [
            "## Results", "", f"- Formal run: {scores['formal']}",
            f"- Eligible denominator: {scores['eligible_items']}/{scores['requested_items']}",
            f"- Score: {scores['score']}/{scores['maximum_score']}",
            f"- Percentage: {scores['percentage']}", f"- Citation validity: {scores['citation_validity']}",
            f"- Prompt tokens: {scores['prompt_tokens']}", f"- Completion tokens: {scores['completion_tokens']}",
            f"- Recorded API cost (USD): {scores['api_cost_usd']}", "",
        ]
    lines += [
        "## Limitations", "",
        "- Confidence values are model self-reports, not proof of correctness.",
        "- Missing documents are corpus-coverage gaps, not necessarily legislative gaps.",
        "- The binary sequence is retrieval-heavy and may be predictable; E04 tests seeded order sensitivity.",
        "- This benchmark does not by itself prove that all ten product features are implemented.", "",
    ]
    (args.run_dir / "evaluation_report.md").write_text("\n".join(lines), encoding="utf-8")
    print(args.run_dir / "evaluation_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

