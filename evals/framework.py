"""Shared evaluation data, context assembly, validation and metrics."""

from __future__ import annotations

import hashlib
import json
import random
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data/corpus/corpus_repaired.jsonl"
MANIFEST = ROOT / "data/corpus/manifest.csv"
RESULTS = ROOT / "evals/results"
CONFIGS = {"E01", "E02", "E03", "E04"}
DOCUMENT_ROUTES = [
    (re.compile(r"(?i)(?:original\s+)?1999 constitution"), "1999 constitution of nigeria"),
    (re.compile(r"(?i)original section 214"), "1999 constitution of nigeria"),
    (re.compile(r"(?i)sixth (?:constitutional )?alteration"), "sixth alteration"),
    (re.compile(r"(?i)pension reform act 2004"), "pension reform act 2004"),
    (re.compile(r"(?i)pension reform act 2014"), "pension reform act 2014"),
    (re.compile(r"(?i)petroleum industry act 2021"), "petroleum industry act 2021"),
    (re.compile(r"(?i)nigeria tax administration act 2025"), "nigeria tax administration act, 2025"),
    (re.compile(r"(?i)2025 tax legislation"), "nigeria tax administration act, 2025"),
    (re.compile(r"(?i)nigeria tax act 2025"), "nigeria tax act, 2025"),
    (re.compile(r"(?i)freedom of information act 2011"), "freedom of information act, 2011"),
    (re.compile(r"(?i)evidence act 2011"), "evidence act, 2011"),
    (re.compile(r"(?i)anti-torture act 2017"), "anti torture act, 2017"),
    (re.compile(r"(?i)electoral legislation from the electoral act 2001"), "electoral act, 2001"),
]
BINARY_RE = re.compile(r"^(D\d{2}): (YES|NO)$")
CITATION_RE = re.compile(r"\b(ng-[a-z0-9-]+:p\d+)\b", re.I)

REASONING_PROMPT = """You are the legislative intelligence reasoning engine for LIT NG. Analyse only the supplied corpus. For each question provide its ID, executive conclusion, applicable legislation, sections and subsections, supporting statutory extracts, cross-legislation relationships, reasoned analysis, conflicts/exceptions/uncertainties, document and page references, and confidence (0–100). Distinguish Acts from Bills, historical from verified operative provisions, and principal laws from amendments. Explain temporal relationships. Do not invent citations, dates or relationships. Missing documents are not proof of legal gaps. Identify insufficient evidence. Answer independently and consistently."""
BINARY_PROMPT = """Answer each decision question using only YES or NO, based on the specified document and version. Consider definitions, exceptions, amendments, repeals and transitional provisions. Do not substitute general knowledge for statutory evidence or confuse Bills with Acts. Return exactly one line per requested ID in the format `D01: YES` or `D01: NO`, without commentary or citations. These examples illustrate syntax, not expected answers."""


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def corpus_hash(path: Path = CORPUS) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_pages(path: Path = CORPUS) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def context_text(pages: Iterable[dict]) -> str:
    return "\n\n".join(
        f"<<<SOURCE {p['citation_id']} | {p['title']} | {p['category']} | status={p['legal_status']}>>>\n{p['text']}"
        for p in pages
    )


def question_terms(question: str) -> set[str]:
    stop = {"the", "and", "under", "does", "with", "from", "into", "what", "which", "would", "could", "identify", "explain", "analyse", "compare"}
    return {w for w in re.findall(r"[a-z0-9]+", question.lower()) if len(w) > 3 and w not in stop}


def select_context(pages: list[dict], question: str, config: str, seed: int) -> list[dict]:
    if config not in CONFIGS:
        raise ValueError(f"Unknown context configuration: {config}")
    if config in {"E03", "E04"}:
        selected = list(pages)
        if config == "E04":
            docs: dict[str, list[dict]] = {}
            for page in selected:
                docs.setdefault(page["document_id"], []).append(page)
            ids = sorted(docs)
            random.Random(seed).shuffle(ids)
            selected = [page for doc_id in ids for page in docs[doc_id]]
        return selected
    routed_titles = [title for pattern, title in DOCUMENT_ROUTES if pattern.search(question)]
    if routed_titles:
        routed_docs = []
        for page in pages:
            if any(title in page["title"].lower() for title in routed_titles) and page["document_id"] not in routed_docs:
                routed_docs.append(page["document_id"])
        if config == "E01" and routed_docs:
            chosen = {routed_docs[0]}
            return [page for page in pages if page["document_id"] in chosen]
    terms = question_terms(question)
    scores: dict[str, int] = {}
    for page in pages:
        haystack = f"{page['title']} {page['text'][:2500]}".lower()
        title_score = sum(term in page["title"].lower() for term in terms)
        content_score = sum(term in haystack for term in terms)
        scores[page["document_id"]] = max(scores.get(page["document_id"], 0), title_score * 10 + content_score)
    ranked = [doc for doc, score in sorted(scores.items(), key=lambda x: (-x[1], x[0])) if score > 0]
    limit = 1 if config == "E01" else 8
    chosen = set((routed_docs + ranked)[:limit] if routed_titles else ranked[:limit])
    return [page for page in pages if page["document_id"] in chosen]


def parse_binary(text: str, requested_ids: list[str]) -> tuple[dict[str, str], list[str]]:
    answers: dict[str, str] = {}
    errors: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        match = BINARY_RE.fullmatch(line)
        if not match:
            errors.append(f"invalid line: {line}")
            continue
        item_id, answer = match.groups()
        if item_id in answers:
            errors.append(f"duplicate answer: {item_id}")
        answers[item_id] = answer
    for item_id in requested_ids:
        if item_id not in answers:
            errors.append(f"missing answer: {item_id}")
    for item_id in answers:
        if item_id not in requested_ids:
            errors.append(f"unexpected answer: {item_id}")
    return answers, errors


def valid_citation_ids(pages: list[dict]) -> set[str]:
    return {page["citation_id"] for page in pages}


def citation_metrics(response: str, pages: list[dict]) -> dict[str, int | float]:
    cited = CITATION_RE.findall(response)
    valid = valid_citation_ids(pages)
    verified = sum(citation in valid for citation in cited)
    return {
        "citation_count": len(cited),
        "valid_citation_count": verified,
        "invalid_citation_count": len(cited) - verified,
        "citation_validity": verified / len(cited) if cited else 0.0,
    }


def assert_no_ground_truth_leak(payload_text: str, ground_truth_path: Path) -> None:
    if str(ground_truth_path).lower() in payload_text.lower() or "verification_status" in payload_text:
        raise ValueError("Ground-truth leakage detected in inference payload")


@dataclass
class RunCost:
    input_per_million: float = 0.0
    output_per_million: float = 0.0

    def calculate(self, prompt_tokens: int, completion_tokens: int) -> float:
        return (prompt_tokens * self.input_per_million + completion_tokens * self.output_per_million) / 1_000_000

