"""FastAPI vertical slice for full-context legislative intelligence."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import time
import threading
import uuid
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from lit_ng.savant import SavantClient, SavantError, build_payload
from evals.framework import question_terms, select_context

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
CORPUS_PATH = ROOT / "data/corpus/corpus_repaired.jsonl"
MANIFEST_PATH = ROOT / "data/corpus/manifest.csv"
VERTICAL_SLICE_RESULT = ROOT / "evals/results/full-context-vertical-slice.json"
CACHE_DIR = ROOT / "data/runtime/trace_cache"
GRAPH_PATH = ROOT / "data/corpus/knowledge_graph.json"
REASONING_QUESTIONS_PATH = ROOT / "evals/reasoning_questions.json"
DECISION_QUESTIONS_PATH = ROOT / "evals/decision_questions.json"
JOBS: dict[str, dict[str, Any]] = {}
BATCH_JOBS: dict[str, dict[str, Any]] = {}
JOBS_LOCK = threading.Lock()


def active_provider_job() -> dict[str, Any] | None:
    """Return the one local job currently allowed to consume provider context."""
    for kind, jobs in (("trace", JOBS), ("benchmark_batch", BATCH_JOBS)):
        for job in jobs.values():
            if job.get("status") in {"queued", "running"}:
                return {"kind": kind, "job_id": job.get("job_id"), "status": job.get("status"), "phase": job.get("phase")}
    return None


class TraceRequest(BaseModel):
    question: str = Field(min_length=8, max_length=2000)
    context_mode: Literal["full"] = "full"
    reasoning_effort: Literal["low", "high", "max"] = "high"


class TraceJobRequest(TraceRequest):
    confirm_large_context: bool = False


class BenchmarkBatchRequest(BaseModel):
    question_ids: list[str] = Field(min_length=1, max_length=50)
    context_mode: Literal["domain", "full"] = "domain"
    reasoning_effort: Literal["low", "high", "max"] = "low"
    confirm_large_context: bool = False


class Citation(BaseModel):
    citation_id: str
    document_id: str
    title: str
    page: int
    section: str | None = None
    supporting_excerpt: str
    validation_status: Literal["verified", "invalid", "unverifiable"]


class Claim(BaseModel):
    claim: str
    citation_ids: list[str]
    confidence: int = Field(ge=0, le=100)
    status: Literal["supported", "partially_supported", "unsupported"]


class TraceResponse(BaseModel):
    answer: str
    executive_conclusion: str
    claims: list[Claim]
    citations: list[Citation]
    legal_status: str
    uncertainty: list[str]
    coverage_warnings: list[str]
    context: dict[str, Any]
    provider: dict[str, Any]
    validation: dict[str, Any]


SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "lit_ng_trace",
        "strict": True,
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["answer", "executive_conclusion", "claims", "citations", "legal_status", "uncertainty", "coverage_warnings"],
            "properties": {
                "answer": {"type": "string"},
                "executive_conclusion": {"type": "string"},
                "legal_status": {"type": "string"},
                "uncertainty": {"type": "array", "items": {"type": "string"}},
                "coverage_warnings": {"type": "array", "items": {"type": "string"}},
                "claims": {"type": "array", "minItems": 1, "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["claim", "citation_ids", "confidence"],
                    "properties": {
                        "claim": {"type": "string"},
                        "citation_ids": {"type": "array", "items": {"type": "string"}},
                        "confidence": {"type": "integer", "minimum": 0, "maximum": 100}
                    }
                }},
                "citations": {"type": "array", "minItems": 1, "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["citation_id", "section", "supporting_excerpt"],
                    "properties": {
                        "citation_id": {"type": "string", "pattern": "^ng-[a-z0-9-]+:p[1-9][0-9]*$"},
                        "section": {"type": ["string", "null"]},
                        "supporting_excerpt": {"type": "string"}
                    }
                }}
            }
        }
    }
}

SYSTEM_PROMPT = """You are LIT NG, a Nigerian legislative intelligence engine. Use every supplied corpus page as the available evidence universe. Return only JSON matching the schema. Every material statutory claim must cite one or more exact citation_id values from SOURCE headers and provide a short verbatim supporting excerpt. Never invent sections, pages, dates, legal status, or relationships. Distinguish proposed Bills from Acts and historical legislation from verified current law. Archive placement is not proof of current legal force. Describe conflicts only as potential conflicts, not judicial conclusions. Missing sources are corpus coverage gaps, not proof of legal gaps. If evidence is defective or absent, say so explicitly."""


@lru_cache(maxsize=1)
def corpus_pages() -> list[dict[str, Any]]:
    if not CORPUS_PATH.exists():
        raise RuntimeError("Processed corpus is missing")
    with CORPUS_PATH.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


@lru_cache(maxsize=1)
def corpus_sha256() -> str:
    digest = hashlib.sha256()
    with CORPUS_PATH.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


@lru_cache(maxsize=1)
def corpus_context() -> str:
    return "\n\n".join(
        f"<<<SOURCE {page['citation_id']} | {page['title']} | category={page['category']} | status={page['legal_status']}>>>\n{re.sub(r'\s+', ' ', page['text']).strip()}"
        for page in corpus_pages()
    )


def conflict_evidence_context() -> tuple[str, int, int]:
    """Bounded, graph-seeded evidence packet for potential conflict review."""
    graph_data = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    edges = graph_data.get("edges", [])
    linked_ids = {node for edge in edges for node in (edge["source"], edge["target"])}
    ids = {citation for edge in edges for citation in edge.get("citations", [])}
    by_doc: dict[str, list[dict[str, Any]]] = {}
    for page in corpus_pages():
        if page["document_id"] in linked_ids:
            by_doc.setdefault(page["document_id"], []).append(page)
    for doc_id, pages in by_doc.items():
        for page in pages[:1]:
            ids.add(page["citation_id"])
        relational = next((page for page in pages if re.search(r"\b(?:amend|repeal|notwithstanding|subject to|shall not)\b", page["text"], re.I)), None)
        if relational:
            ids.add(relational["citation_id"])
    selected = [page for page in corpus_pages() if page["citation_id"] in ids]
    links = "\n".join(f"{edge['source']} -> {edge['target']} [{edge['type']}; {edge['confidence']}]" for edge in edges)
    context = "GRAPH-DERIVED LAW PAIRS FOR COMPARISON (relationships are leads, not findings):\n" + links + "\n\n" + "\n\n".join(
        f"<<<SOURCE {page['citation_id']} | {page['title']} | category={page['category']} | status={page['legal_status']}>>>\n{re.sub(r'\s+', ' ', page['text']).strip()}"
        for page in selected
    )
    return context, len(selected), len({page["document_id"] for page in selected})


@lru_cache(maxsize=1)
def page_index() -> dict[str, dict[str, Any]]:
    return {page["citation_id"]: page for page in corpus_pages()}


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()


def excerpt_is_present(excerpt: str, text: str) -> bool:
    needle, haystack = normalize(excerpt), normalize(text)
    return bool(needle) and needle in haystack


def validate_model_output(model: dict[str, Any]) -> tuple[list[Claim], list[Citation], dict[str, Any]]:
    index = page_index()
    pages_by_document: dict[str, list[dict[str, Any]]] = {}
    for local_page in index.values():
        pages_by_document.setdefault(local_page["document_id"], []).append(local_page)
    citations: list[Citation] = []
    valid_ids: set[str] = set()
    resolved_aliases: dict[str, set[str]] = {}
    for raw in model.get("citations", []):
        citation_id = raw.get("citation_id", "")
        page = index.get(citation_id)
        excerpt = raw.get("supporting_excerpt", "")
        if not page and citation_id in pages_by_document:
            matches = [candidate for candidate in pages_by_document[citation_id] if excerpt_is_present(excerpt, candidate["text"])]
            if len(matches) == 1:
                page = matches[0]
                resolved_aliases.setdefault(citation_id, set()).add(page["citation_id"])
                citation_id = page["citation_id"]
        if not page and raw.get("citation_id", "") in pages_by_document:
            document_pages = pages_by_document[raw["citation_id"]]
            citations.append(Citation(
                citation_id=raw["citation_id"], document_id=raw["citation_id"],
                title=document_pages[0]["title"], page=0, section=raw.get("section"),
                supporting_excerpt=excerpt, validation_status="unverifiable",
            ))
            continue
        if not page:
            citations.append(Citation(
                citation_id=citation_id, document_id="", title="Unknown source", page=0,
                section=raw.get("section"), supporting_excerpt=raw.get("supporting_excerpt", ""),
                validation_status="invalid",
            ))
            continue
        status = "verified" if excerpt_is_present(excerpt, page["text"]) else "unverifiable"
        if status == "verified":
            valid_ids.add(citation_id)
            valid_ids.add(page["document_id"])
        citations.append(Citation(
            citation_id=citation_id, document_id=page["document_id"], title=page["title"],
            page=page["page"], section=raw.get("section"), supporting_excerpt=excerpt,
            validation_status=status,
        ))
    claims: list[Claim] = []
    for raw in model.get("claims", []):
        ids = raw.get("citation_ids", [])
        verified = sum(citation_id in valid_ids for citation_id in ids)
        status = "supported" if ids and verified == len(ids) else "partially_supported" if verified else "unsupported"
        claims.append(Claim(
            claim=raw.get("claim", ""), citation_ids=ids,
            confidence=max(0, min(100, int(raw.get("confidence", 0)))), status=status,
        ))
    verified_count = sum(c.validation_status == "verified" for c in citations)
    return claims, citations, {
        "citation_count": len(citations), "verified_citations": verified_count,
        "invalid_or_unverifiable_citations": len(citations) - verified_count,
        "citation_validity": verified_count / len(citations) if citations else 0.0,
        "supported_claims": sum(c.status == "supported" for c in claims),
        "unsupported_claims": sum(c.status == "unsupported" for c in claims),
    }


def local_conflict_review(error: str, latency: float, pending: bool = False) -> TraceResponse:
    """Return source-backed review leads when a provider conflict scan fails."""
    graph_data = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
    nodes = {node["id"]: node for node in graph_data["nodes"]}
    evidence: list[dict[str, Any]] = []
    for edge in graph_data["edges"]:
        for citation_id in edge.get("citations", []):
            page = page_index().get(citation_id)
            if page and page.get("text", "").strip():
                evidence.append({"edge": edge, "page": page})
                break
    evidence.sort(key=lambda item: ({"repeals": 0, "replaces": 1, "amends": 2, "operates_under": 3, "references": 4}.get(item["edge"]["type"], 5), item["edge"]["source"]))
    chosen = evidence[:12]
    citations = [{"citation_id": item["page"]["citation_id"], "section": None, "supporting_excerpt": re.sub(r"\s+", " ", item["page"]["text"]).strip()[:180]} for item in chosen]
    claims = []
    lines = []
    for number, item in enumerate(chosen, 1):
        edge = item["edge"]
        source = nodes.get(edge["source"], {}).get("label", edge["source"])
        target = nodes.get(edge["target"], {}).get("label", edge["target"])
        description = f"{source} ↔ {target}: graph link marked {edge['type']} ({edge['confidence']}); compare operative provisions and temporal status."
        lines.append(f"{number}. {description} [{item['page']['citation_id']}]")
        claims.append({"claim": description, "citation_ids": [item["page"]["citation_id"]], "confidence": 0})
    checked_claims, checked_citations, validation = validate_model_output({"claims": claims, "citations": citations})
    return TraceResponse(
        answer=("Savant is analyzing this conflict scan. " if pending else "Savant did not complete this conflict scan. ") + "These source-linked law pairs are a review queue, not confirmed conflicts:\n\n" + "\n".join(lines),
        executive_conclusion="Source-linked comparisons are ready while Savant analyzes" if pending else "Provider scan unavailable; source-linked comparisons are ready for review",
        claims=checked_claims, citations=checked_citations, legal_status="legal force and conflicts unverified",
        uncertainty=["No legal conflict has been established by this local review."] + ([] if pending else [error]),
        coverage_warnings=["This list is based on graph links with cited source pages. It does not cover all provisions or all possible conflicts."],
        context={"mode":"graph_scoped_local_fallback","documents":len({item['page']['document_id'] for item in chosen}),"pages":len(chosen),"characters":0,"truncated":True,"corpus_sha256":corpus_sha256()},
        provider={"model":"local_graph_review","finish_reason":"pending" if pending else "provider_failed","latency_seconds":round(latency,3),"usage":{},"error":"" if pending else error},
        validation=validation,
    )


def local_coverage_warnings(question: str) -> list[str]:
    lower = question.casefold()
    warnings: list[str] = []
    known_gaps = {
        "police act": "Police Act 2020 is not present in the validated corpus.",
        "second alteration": "The Second Constitutional Alteration Act is absent from the corpus.",
        "fourth alteration": "The Fourth Constitutional Alteration Act is absent from the corpus.",
        "fifth alteration": "The Fifth Constitutional Alteration Act is absent from the corpus.",
    }
    for term, warning in known_gaps.items():
        if term in lower:
            warnings.append(warning)
    if "pension" in lower:
        warnings.append("Pension Reform Act 2014 contains flagged text-quality pages; verify quotations against the PDF.")
    return warnings


def question_key(question: str) -> str:
    return hashlib.sha256(normalize(question).encode()).hexdigest()[:20]


def cached_result_path(question: str) -> Path:
    return CACHE_DIR / f"{question_key(question)}.json"


def read_cached_result(question: str) -> dict[str, Any] | None:
    path = cached_result_path(question)
    if path.exists():
        cached = json.loads(path.read_text(encoding="utf-8-sig"))
        if cached.get("context", {}).get("corpus_sha256") == corpus_sha256():
            return cached
    if VERTICAL_SLICE_RESULT.exists():
        cached = json.loads(VERTICAL_SLICE_RESULT.read_text(encoding="utf-8-sig"))
        if cached.get("question") == question and cached.get("context", {}).get("corpus_sha256") == corpus_sha256():
            return cached
    return None


def successful_trace_history() -> list[dict[str, Any]]:
    """Return corpus-compatible, successful trace records newest first."""
    if not CACHE_DIR.exists():
        return []
    records: list[dict[str, Any]] = []
    required = {"question", "answer", "executive_conclusion", "context", "provider", "validation"}
    for path in CACHE_DIR.glob("*.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            continue
        if not required.issubset(record) or not record.get("answer"):
            continue
        if record.get("context", {}).get("corpus_sha256") != corpus_sha256():
            continue
        record.setdefault("question_key", path.stem)
        records.append(record)
    return sorted(records, key=lambda item: item.get("created_at", ""), reverse=True)


def benchmark_questions() -> dict[str, Any]:
    """Load public benchmark prompts without loading or exposing ground truth."""
    groups = []
    for kind, path in (("reasoning", REASONING_QUESTIONS_PATH), ("decision", DECISION_QUESTIONS_PATH)):
        payload = json.loads(path.read_text(encoding="utf-8"))
        groups.append({
            "type": kind,
            "count": payload["count"],
            "questions": payload["questions"],
        })
    return {
        "count": sum(group["count"] for group in groups),
        "groups": groups,
        "context_configurations": ["targeted", "domain", "broad", "full_corpus"],
        "ground_truth_exposed": False,
    }


def benchmark_question_index() -> dict[str, dict[str, str]]:
    index: dict[str, dict[str, str]] = {}
    for group in benchmark_questions()["groups"]:
        for question in group["questions"]:
            index[question["id"]] = {**question, "type": group["type"]}
    return index


def benchmark_group_context(group: list[dict[str, str]], mode: str) -> tuple[str, list[dict[str, Any]]]:
    if mode == "full":
        return corpus_context(), corpus_pages()
    question_text = " ".join(item["question"] for item in group)
    domain_pages = select_context(corpus_pages(), question_text, "E02", seed=0)
    terms = question_terms(question_text)
    by_document: dict[str, list[dict[str, Any]]] = {}
    for page in domain_pages:
        by_document.setdefault(page["document_id"], []).append(page)
    chosen_ids: set[str] = set()
    requested_sections = set(re.findall(r"\bsection\s+(\d{1,4})\b", question_text, re.I))
    for pages in by_document.values():
        ranked = sorted(pages, key=lambda page: (-sum(term in page["text"].casefold() for term in terms), page["page"]))
        chosen_ids.update(page["citation_id"] for page in [pages[0]] + ranked[:5])
        for section_number in requested_sections:
            matches = [page for page in pages if re.search(rf"\b{section_number}\s*\.", page["text"])]
            for page in matches[:3]:
                chosen_ids.add(page["citation_id"])
                next_page = next((candidate for candidate in pages if candidate["page"] == page["page"] + 1), None)
                if next_page:
                    chosen_ids.add(next_page["citation_id"])
    selected = [page for page in domain_pages if page["citation_id"] in chosen_ids]
    context = "\n\n".join(
        f"<<<SOURCE {page['citation_id']} | {page['title']} | category={page['category']} | status={page['legal_status']}>>>\n{re.sub(r'\s+', ' ', page['text']).strip()}"
        for page in selected
    )
    return context, selected


def benchmark_groups(questions: list[dict[str, str]]) -> list[list[dict[str, str]]]:
    """Checkpoint each reasoning answer; pack only short binary decisions."""
    ordered = sorted(questions, key=lambda item: item["id"])
    groups: list[list[dict[str, str]]] = []
    decisions: list[dict[str, str]] = []
    for item in ordered:
        if item["type"] == "reasoning":
            if decisions:
                groups.extend(decisions[i:i+5] for i in range(0, len(decisions), 5))
                decisions = []
            groups.append([item])
        else:
            decisions.append(item)
    groups.extend(decisions[i:i+5] for i in range(0, len(decisions), 5))
    return groups


def benchmark_batch_preflight(question_ids: list[str], context_mode: str = "domain") -> dict[str, Any]:
    ids = list(dict.fromkeys(question_ids))
    index = benchmark_question_index()
    unknown = [item_id for item_id in ids if item_id not in index]
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unknown benchmark IDs: {', '.join(unknown)}")
    questions = [{"id":item_id,"question":index[item_id]["question"],"type":index[item_id]["type"]} for item_id in ids]
    groups = benchmark_groups(questions)
    contexts = [benchmark_group_context(group, context_mode) for group in groups]
    estimate = sum(input_token_estimate(context) for context, _ in contexts)
    input_rate = float(os.getenv("SUBQ_INPUT_USD_PER_M", "0"))
    output_rate = float(os.getenv("SUBQ_OUTPUT_USD_PER_M", "0"))
    group_count = len(groups)
    estimated_output = group_count * 20_000
    return {
        "question_ids": ids, "question_count": len(ids), "documents": len({p["document_id"] for p in corpus_pages()}) if context_mode == "full" else max((len({p["document_id"] for p in pages}) for _, pages in contexts), default=0),
        "pages": len(corpus_pages()) if context_mode == "full" else max((len(pages) for _, pages in contexts), default=0), "estimated_input_tokens": estimate,
        "estimated_output_tokens": estimated_output,
        "estimated_max_cost_usd": round(estimate / 1_000_000 * input_rate + estimated_output / 1_000_000 * output_rate, 6),
        "requests": group_count, "questions_per_request": "1 reasoning or up to 5 binary",
        "pricing_configured": bool(input_rate or output_rate), "context_configuration": "full_corpus" if context_mode == "full" else "domain_scoped",
        "risk": "Reasoning questions run one at a time; up to five binary decisions share a request. Each response is saved immediately. Failed requests are not retried automatically.",
    }


def trace_preflight(question: str) -> dict[str, Any]:
    conflict = is_corpus_conflict_scan(question)
    context, selected_pages, selected_docs = conflict_evidence_context() if conflict else (corpus_context(), len(corpus_pages()), len({p["document_id"] for p in corpus_pages()}))
    estimate = input_token_estimate(context)
    input_rate = float(os.getenv("SUBQ_INPUT_USD_PER_M", "0"))
    output_rate = float(os.getenv("SUBQ_OUTPUT_USD_PER_M", "0"))
    max_output = None if is_corpus_conflict_scan(question) else 20_000
    return {
        "question_key": question_key(question), "cached": read_cached_result(question) is not None, "corpus_sha256": corpus_sha256(),
        "documents": selected_docs, "pages": selected_pages, "context_mode": "graph_scoped" if conflict else "full",
        "characters": len(context), "estimated_input_tokens": estimate, "max_output_tokens": max_output,
        "estimated_max_cost_usd": round(estimate / 1_000_000 * input_rate + (max_output or 40_000) / 1_000_000 * output_rate, 6),
        "pricing_configured": bool(input_rate or output_rate),
    }


def is_corpus_conflict_scan(question: str) -> bool:
    lower = question.casefold()
    return "conflict" in lower and ("full corpus" in lower or "all" in lower or "across the corpus" in lower)


def input_token_estimate(context: str) -> int:
    """Prefer measured current-corpus Savant usage to characters/4."""
    if len(context) < 1_000_000:
        return int(len(context) / 3.5)
    measured = [record.get("provider", {}).get("usage", {}).get("prompt_tokens", 0)
                for record in successful_trace_history()]
    return max(len(context) // 4, max(measured, default=0))


app = FastAPI(title="LIT NG API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:4173", "http://localhost:4173"], allow_methods=["GET", "POST"], allow_headers=["*"])


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "documents": len({p['document_id'] for p in corpus_pages()}), "pages": len(corpus_pages()), "provider_configured": bool(os.getenv("SUBQ_API_KEY"))}


@app.post("/api/trace/preflight")
def preflight(request: TraceRequest) -> dict[str, Any]:
    return trace_preflight(request.question)


@app.get("/api/graph")
def graph() -> dict[str, Any]:
    if not GRAPH_PATH.exists():
        raise HTTPException(status_code=503, detail="Knowledge graph has not been built")
    return json.loads(GRAPH_PATH.read_text(encoding="utf-8"))


@app.get("/api/history")
def history() -> dict[str, Any]:
    records = successful_trace_history()
    return {"count": len(records), "runs": records}


@app.get("/api/benchmarks")
def benchmarks() -> dict[str, Any]:
    return benchmark_questions()


@app.post("/api/benchmarks/batches/preflight")
def benchmark_batch_preflight_endpoint(request: BenchmarkBatchRequest) -> dict[str, Any]:
    return benchmark_batch_preflight(request.question_ids, request.context_mode)


def _benchmark_batch_schema(question_count: int) -> dict[str, Any]:
    return {"type":"json_schema","json_schema":{"name":"lit_ng_benchmark_batch","strict":True,"schema":{
        "type":"object","additionalProperties":False,"required":["answers"],"properties":{"answers":{
            "type":"array","minItems":question_count,"maxItems":question_count,"items":{
                "type":"object","additionalProperties":False,
                "required":["question_id","answer","executive_conclusion","citations","confidence","uncertainty"],
                "properties":{
                    "question_id":{"type":"string"},"answer":{"type":"string"},"executive_conclusion":{"type":"string"},
                    "confidence":{"type":"integer","minimum":0,"maximum":100},
                    "uncertainty":{"type":"array","items":{"type":"string"}},
                    "citations":{"type":"array","items":{"type":"object","additionalProperties":False,
                        "required":["citation_id","supporting_excerpt"],"properties":{
                            "citation_id":{"type":"string","pattern":"^ng-[a-z0-9-]+:p[1-9][0-9]*$"},
                            "supporting_excerpt":{"type":"string"}}}}
                }}}}}}}


def _run_benchmark_batch(job_id: str, request: BenchmarkBatchRequest) -> None:
    with JOBS_LOCK:
        BATCH_JOBS[job_id].update({"status":"running","phase":"full_context_multi_question_request","started_at":datetime.now(timezone.utc).isoformat()})
    preflight = benchmark_batch_preflight(request.question_ids, request.context_mode)
    index = benchmark_question_index()
    questions = [{"id":item_id,"question":index[item_id]["question"],"type":index[item_id]["type"]} for item_id in preflight["question_ids"]]
    groups = benchmark_groups(questions)
    output_dir = ROOT / "evals/results/ui-batches"; output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{job_id}.json"
    completed = {
        "batch_id":job_id,"status":"running","created_at":BATCH_JOBS[job_id]["created_at"],
        "question_ids":preflight["question_ids"],"context":{"configuration":preflight["context_configuration"],"documents":preflight["documents"],"pages":preflight["pages"],"corpus_sha256":corpus_sha256()},
        "provider":{"model":"subq-savant-1.4","requests":[],"usage":{}},"answers":[],"ground_truth_in_prompt":False,
    }
    try:
        for number, group in enumerate(groups, 1):
            with JOBS_LOCK: BATCH_JOBS[job_id].update({"phase":f"group_{number}_of_{len(groups)}","completed_questions":len(completed["answers"]),"result":completed})
            prompt = "Answer each requested benchmark independently and concisely. Return exactly one answer object per ID. Binary decisions must begin YES or NO. Never infer expected answers.\n\nQUESTIONS:\n" + json.dumps(group, ensure_ascii=False)
            system = SYSTEM_PROMPT + " Preserve each question_id. Ground truth is not supplied."
            group_context, group_pages = benchmark_group_context(group, request.context_mode)
            payload = build_payload(system=system, context=group_context, question=prompt, reasoning_effort=request.reasoning_effort, max_tokens=None, prompt_cache_key="lit-ng-corpus-v1" if request.context_mode == "full" else "lit-ng-domain-batch-v1", response_format=_benchmark_batch_schema(len(group)))
            started = time.perf_counter()
            result = SavantClient(api_key=os.getenv("SUBQ_API_KEY"), base_url=os.getenv("SUBQ_BASE_URL", "https://api.subq.ai/v1"), timeout=180, max_elapsed=600).complete(payload)
            parsed = json.loads(result.answer)
            returned = [answer.get("question_id") for answer in parsed.get("answers", [])]
            requested = {item["id"] for item in group}
            if len(returned) != len(set(returned)) or set(returned) != requested:
                raise ValueError(f"Savant group {number} did not return exactly one answer per requested ID")
            for answer in parsed["answers"]:
                for citation in answer.get("citations", []):
                    page = next((p for p in group_pages if p["citation_id"] == citation.get("citation_id")), None)
                    citation["validation_status"] = "verified" if page and excerpt_is_present(citation.get("supporting_excerpt", ""), page["text"]) else "unverifiable" if page else "invalid"
            completed["answers"].extend(parsed["answers"])
            completed["provider"]["requests"].append({"response_id":result.response_id,"finish_reason":result.finish_reason,"latency_seconds":round(time.perf_counter()-started,3),"usage":result.usage,"question_ids":[item["id"] for item in group],"context_documents":sorted({page["document_id"] for page in group_pages}),"context_pages":len(group_pages)})
            usage = completed["provider"]["usage"]
            for key in ("prompt_tokens","completion_tokens","total_tokens"):
                usage[key] = usage.get(key, 0) + result.usage.get(key, 0)
            output_path.write_text(json.dumps(completed,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
            with JOBS_LOCK: BATCH_JOBS[job_id].update({"completed_questions":len(completed["answers"]),"result":completed})
        completed["status"] = "completed"
        completed["completed_at"] = datetime.now(timezone.utc).isoformat()
        output_path.write_text(json.dumps(completed,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        with JOBS_LOCK: BATCH_JOBS[job_id].update({"status":"completed","phase":"complete","result":completed,"completed_at":completed["completed_at"]})
    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"
        completed["status"] = "partial" if completed["answers"] else "error"
        completed["error"] = message
        completed["completed_at"] = datetime.now(timezone.utc).isoformat()
        output_path.write_text(json.dumps(completed,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        with JOBS_LOCK: BATCH_JOBS[job_id].update({"status":completed["status"],"phase":"provider_outcome_unknown" if any(term in message.casefold() for term in ("request failed", "stream ended", "runtime limit")) else "failed","error":message,"automatic_retry":False,"result":completed,"completed_at":completed["completed_at"]})


@app.post("/api/benchmarks/batches")
def create_benchmark_batch(request: BenchmarkBatchRequest) -> dict[str, Any]:
    preflight = benchmark_batch_preflight(request.question_ids, request.context_mode)
    if not request.confirm_large_context:
        raise HTTPException(status_code=409, detail={"message":"Explicit batch confirmation required","preflight":preflight})
    job_id = uuid.uuid4().hex
    with JOBS_LOCK:
        active = active_provider_job()
        if active:
            raise HTTPException(status_code=409, detail={"message":"Another full-context provider request is already active. Wait for it to complete before starting this batch.","active_job":active})
        BATCH_JOBS[job_id] = {"job_id":job_id,"status":"queued","phase":"queued","preflight":preflight,"created_at":datetime.now(timezone.utc).isoformat()}
    threading.Thread(target=_run_benchmark_batch,args=(job_id,request),daemon=True).start()
    return {"job_id":job_id,"status":"queued","preflight":preflight}


@app.get("/api/benchmarks/batches/{job_id}")
def get_benchmark_batch(job_id: str) -> dict[str, Any]:
    with JOBS_LOCK:
        job=BATCH_JOBS.get(job_id)
        if job: return dict(job)
    path = ROOT / "evals/results/ui-batches" / f"{job_id}.json"
    if not re.fullmatch(r"[a-f0-9]{32}", job_id) or not path.exists():
        raise HTTPException(status_code=404,detail="Unknown benchmark batch")
    result = json.loads(path.read_text(encoding="utf-8"))
    if result.get("context", {}).get("corpus_sha256") != corpus_sha256():
        raise HTTPException(status_code=404,detail="Benchmark batch belongs to an older corpus")
    return {"job_id":job_id,"status":result["status"],"phase":"complete" if result["status"] == "completed" else "failed","error":result.get("error"),"result":result,"completed_questions":len(result.get("answers", [])),"preflight":{"question_count":len(result.get("question_ids", []))}}


@app.get("/api/benchmarks/batches")
def benchmark_batch_history() -> dict[str, Any]:
    output_dir = ROOT / "evals/results/ui-batches"
    runs = []
    for path in output_dir.glob("*.json") if output_dir.exists() else []:
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if result.get("context", {}).get("corpus_sha256") != corpus_sha256():
            continue
        runs.append({"job_id":result["batch_id"],"status":result["status"],"created_at":result.get("created_at"),"completed_at":result.get("completed_at"),"question_ids":result.get("question_ids", []),"completed_questions":len(result["answers"]),"context_configuration":result.get("context", {}).get("configuration")})
    return {"runs":sorted(runs,key=lambda item:item.get("completed_at") or "",reverse=True)}


@app.post("/api/trace", response_model=TraceResponse)
def trace(request: TraceRequest) -> TraceResponse:
    cached = read_cached_result(request.question)
    desired_mode = "graph_scoped" if is_corpus_conflict_scan(request.question) else "full"
    if cached and cached.get("context", {}).get("mode") == desired_mode:
        cached.setdefault("provider", {})["cached_response"] = True
        return TraceResponse.model_validate(cached)
    context, selected_pages, selected_docs = conflict_evidence_context() if desired_mode == "graph_scoped" else (corpus_context(), len(corpus_pages()), len({p["document_id"] for p in corpus_pages()}))
    local_warnings = local_coverage_warnings(request.question)
    if is_corpus_conflict_scan(request.question):
        prompt = f"QUESTION:\n{request.question}\n\nReview the graph-linked law pairs and supplied source pages for potential conflicts. Report only independently evidenced candidate conflicts with provisions from both laws and exact page excerpts. Distinguish different scope, chronology, repeal, or a proposed Bill. This packet covers linked laws and selected pages, so state clearly that the scan is incomplete and do not claim every conflict has been found. Return concise JSON with up to 12 candidates. Local coverage warnings: {json.dumps(local_warnings)}"
    else:
        prompt = f"QUESTION:\n{request.question}\n\nReturn a citation-backed analysis. Treat local coverage warnings as constraints, not answers: {json.dumps(local_warnings)}"
    payload = build_payload(
        system=SYSTEM_PROMPT, context=context, question=prompt,
        reasoning_effort="low" if is_corpus_conflict_scan(request.question) else request.reasoning_effort, max_tokens=None if is_corpus_conflict_scan(request.question) else 20_000,
        prompt_cache_key="lit-ng-corpus-v1", response_format=SCHEMA,
    )
    started = time.perf_counter()
    try:
        result = SavantClient(api_key=os.getenv("SUBQ_API_KEY"), base_url=os.getenv("SUBQ_BASE_URL", "https://api.subq.ai/v1"), timeout=300 if desired_mode == "graph_scoped" else 900).complete(payload)
    except SavantError as exc:
        if desired_mode == "graph_scoped":
            return local_conflict_review(str(exc), time.perf_counter() - started)
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    latency = time.perf_counter() - started
    try:
        model = json.loads(result.answer)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=502, detail="Savant returned invalid structured JSON") from exc
    claims, citations, validation = validate_model_output(model)
    scope_warning = ["Conflict scan reviewed graph-linked laws and selected source pages; it does not cover every provision or establish that all potential conflicts have been found."] if desired_mode == "graph_scoped" else []
    coverage = list(dict.fromkeys(scope_warning + local_warnings + model.get("coverage_warnings", [])))
    response = TraceResponse(
        answer=model.get("answer", ""), executive_conclusion=model.get("executive_conclusion", ""),
        claims=claims, citations=citations, legal_status=model.get("legal_status", "status_unverified"),
        uncertainty=model.get("uncertainty", []), coverage_warnings=coverage,
        context={"mode": desired_mode, "documents": selected_docs, "pages": selected_pages, "characters": len(context), "truncated": desired_mode != "full", "corpus_sha256": corpus_sha256()},
        provider={"model": result.model, "response_id": result.response_id, "finish_reason": result.finish_reason, "latency_seconds": round(latency, 3), "usage": result.usage},
        validation=validation,
    )
    saved = response.model_dump()
    saved["question"] = request.question
    saved["provider"]["cached_response"] = False
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    saved["created_at"] = datetime.now(timezone.utc).isoformat()
    saved["question_key"] = question_key(request.question)
    cached_result_path(request.question).write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return response


def _run_trace_job(job_id: str, request: TraceRequest) -> None:
    with JOBS_LOCK:
        JOBS[job_id]["status"] = "running"
        JOBS[job_id]["phase"] = "full_context_savant_request"
        JOBS[job_id]["started_at"] = datetime.now(timezone.utc).isoformat()
    try:
        result = trace(request)
        with JOBS_LOCK:
            JOBS[job_id].update({"status": "completed", "phase": "complete", "result": result.model_dump(), "completed_at": datetime.now(timezone.utc).isoformat()})
    except Exception as exc:
        detail = exc.detail if isinstance(exc, HTTPException) else f"{type(exc).__name__}: {exc}"
        with JOBS_LOCK:
            JOBS[job_id].update({"status": "error", "phase": "failed", "error": str(detail), "completed_at": datetime.now(timezone.utc).isoformat()})


@app.post("/api/trace/jobs")
def create_trace_job(request: TraceJobRequest) -> dict[str, Any]:
    pre = trace_preflight(request.question)
    if not pre["cached"] and not request.confirm_large_context:
        raise HTTPException(status_code=409, detail={"message": "Explicit large-context confirmation required", "preflight": pre})
    job_id = uuid.uuid4().hex
    with JOBS_LOCK:
        if not pre["cached"]:
            active = active_provider_job()
            if active:
                raise HTTPException(status_code=409, detail={"message":"Another full-context provider request is already active. Wait for it to complete before starting this trace.","active_job":active})
        JOBS[job_id] = {"job_id": job_id, "status": "queued", "phase": "queued", "preflight": pre, "created_at": datetime.now(timezone.utc).isoformat()}
        if is_corpus_conflict_scan(request.question):
            JOBS[job_id]["preview"] = local_conflict_review("", 0, pending=True).model_dump()
    worker = threading.Thread(target=_run_trace_job, args=(job_id, TraceRequest(**request.model_dump(exclude={"confirm_large_context"}))), daemon=True)
    worker.start()
    return {"job_id": job_id, "status": "queued", "preflight": pre}


@app.get("/api/trace/jobs/{job_id}")
def get_trace_job(job_id: str) -> dict[str, Any]:
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Unknown trace job")
        return dict(job)

