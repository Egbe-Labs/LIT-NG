"""Run pilot or full Savant evaluation without exposing ground truth."""

from __future__ import annotations

import argparse
import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

from lit_ng.savant import SavantClient, build_payload
from evals.framework import (
    BINARY_PROMPT, CORPUS, REASONING_PROMPT, RESULTS, RunCost,
    assert_no_ground_truth_leak, citation_metrics, context_text, corpus_hash,
    load_json, load_pages, parse_binary, select_context,
)

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def arguments() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--suite", choices=["reasoning", "decision"], required=True)
    p.add_argument("--context", choices=["E01", "E02", "E03", "E04"], required=True)
    p.add_argument("--pilot", action="store_true", help="Run only the first two questions")
    p.add_argument("--dry-run", action="store_true", help="Validate and write request metadata without an API call")
    p.add_argument("--seed", type=int, default=214)
    p.add_argument("--reasoning-effort", choices=["low", "high", "max"], default="high")
    p.add_argument("--max-tokens", type=int)
    return p.parse_args()


def main() -> int:
    args = arguments()
    dataset_path = ROOT / f"evals/{'reasoning_questions' if args.suite == 'reasoning' else 'decision_questions'}.json"
    gt_path = ROOT / "evals/ground_truth.json"
    questions = load_json(dataset_path)["questions"]
    if args.pilot:
        questions = questions[:2]
    pages = load_pages()
    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"
    run_dir = RESULTS / run_id
    run_dir.mkdir(parents=True)
    records = []
    client = SavantClient()
    system = REASONING_PROMPT if args.suite == "reasoning" else BINARY_PROMPT
    cost = RunCost(float(os.getenv("SUBQ_INPUT_USD_PER_M", "0")), float(os.getenv("SUBQ_OUTPUT_USD_PER_M", "0")))
    for question in questions:
        selected = select_context(pages, question["question"], args.context, args.seed)
        context = context_text(selected)
        prompt = f"{question['id']}: {question['question']}"
        payload = build_payload(system=system, context=context, question=prompt, reasoning_effort=args.reasoning_effort, max_tokens=args.max_tokens, prompt_cache_key=f"lit-ng-{run_id}")
        payload_text = json.dumps(payload)
        assert_no_ground_truth_leak(payload_text, gt_path)
        base = {
            "question_id": question["id"], "question": question["question"],
            "context_configuration": args.context, "context_document_count": len({p['document_id'] for p in selected}),
            "context_page_count": len(selected), "context_characters": len(context),
            "context_documents": [{"document_id": p["document_id"], "title": p["title"]} for p in selected if p["page"] == 1],
            "context_limited": args.context == "E01" and any(term in question["question"].lower() for term in ("compare", "collectively", "relationship", "across", "both")),
        }
        if args.dry_run:
            records.append({**base, "status": "dry_run", "response": None})
            continue
        started = time.perf_counter()
        try:
            result = client.complete(payload)
            latency = time.perf_counter() - started
            usage = result.usage
            metrics = citation_metrics(result.answer, selected)
            if args.suite == "decision":
                _, format_errors = parse_binary(result.answer, [question["id"]])
            else:
                format_errors = []
            records.append({
                **base, "status": "completed", "response": result.answer,
                "model": result.model, "response_id": result.response_id,
                "finish_reason": result.finish_reason, "latency_seconds": latency,
                "time_to_first_token_seconds": None, "usage": usage,
                "api_cost_usd": cost.calculate(usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)),
                "citation_metrics": metrics, "format_errors": format_errors,
            })
        except Exception as exc:
            records.append({**base, "status": "error", "error": f"{type(exc).__name__}: {exc}"})
    output = {
        "schema_version": "1.0", "run_id": run_id, "created_at": datetime.now(timezone.utc).isoformat(),
        "pilot": args.pilot, "dry_run": args.dry_run, "suite": args.suite,
        "context_configuration": args.context, "seed": args.seed,
        "corpus_sha256": corpus_hash(CORPUS), "question_dataset": dataset_path.name,
        "ground_truth_in_prompt": False, "records": records,
    }
    (run_dir / "raw_results.json").write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(run_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

