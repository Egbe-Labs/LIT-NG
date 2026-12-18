"""Build a conservative law-to-law graph from explicit corpus evidence."""
from __future__ import annotations
import argparse, json, re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data/corpus/corpus_repaired.jsonl"
OUTPUT = ROOT / "data/corpus/knowledge_graph.json"
RELATION_PATTERNS = (
    ("repeals", re.compile(r"\brepeal(?:s|ed|ing)?\b", re.I)),
    ("amends", re.compile(r"\b(?:amend|alter)(?:s|ed|ing|ation)?\b", re.I)),
    ("replaces", re.compile(r"\b(?:replace|substitut)(?:s|ed|ing|ion)?\b", re.I)),
    ("implements", re.compile(r"\b(?:implement|give effect to)(?:s|ed|ing|ation)?\b", re.I)),
    ("operates_under", re.compile(r"\b(?:pursuant to|in accordance with|subject to|under)\b", re.I)),
)
GENERIC_TITLES = {"act", "constitution", "laws of the federation of nigeria"}

def normalized(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()

def title_aliases(title: str) -> set[str]:
    base = normalized(title)
    aliases = {base, re.sub(r"^the\s+", "", base)}
    aliases |= {re.sub(r"\s+(?:19|20)\d{2}$", "", alias).strip() for alias in tuple(aliases)}
    return {a for a in aliases if a not in GENERIC_TITLES and len(a) >= 12 and len(a.split()) >= 2}

def relationship_type(context: str) -> str:
    for label, pattern in RELATION_PATTERNS:
        if pattern.search(context): return label
    return "references"

def amendment_parent(source: dict, documents: dict[str, dict]) -> tuple[str, str] | None:
    title = normalized(source["label"])
    if " amendment " not in f" {title} " and " alteration " not in f" {title} ": return None
    stem = re.sub(r"\b(?:amendment|alteration|no|act|bill|constitution|19\d{2}|20\d{2}|\d+)\b", " ", title)
    tokens = {t for t in stem.split() if len(t) > 2}
    if not tokens: return None
    candidates = []
    for target_id, target in documents.items():
        if target_id == source["id"]: continue
        overlap = len(tokens & set(normalized(target["label"]).split())) / len(tokens)
        if overlap >= .8 and str(target.get("year") or "9999") <= str(source.get("year") or "9999"):
            candidates.append((overlap, str(target.get("year") or ""), target_id))
    if not candidates: return None
    candidates.sort(reverse=True)
    return candidates[0][2], "amends"

def build(corpus: Path = CORPUS) -> dict:
    documents, pages_by_document = {}, defaultdict(list)
    with corpus.open(encoding="utf-8") as handle:
        for line in handle:
            page = json.loads(line)
            documents.setdefault(page["document_id"], {"id":page["document_id"],"type":"law","label":page["title"],"category":page["category"],"legal_status":page["legal_status"],"year":page["legislative_year"]})
            pages_by_document[page["document_id"]].append(page)
    alias_targets = defaultdict(set)
    for document_id, document in documents.items():
        for alias in title_aliases(document["label"]): alias_targets[alias].add(document_id)
    edges, unresolved = {}, set()
    for source_id, pages in pages_by_document.items():
        for page in pages:
            text = normalized(page["text"])
            for alias, targets in alias_targets.items():
                if alias not in text: continue
                if len(targets) != 1: unresolved.add(alias); continue
                target_id = next(iter(targets))
                if target_id == source_id: continue
                start = text.find(alias); context = text[max(0,start-140):start+len(alias)+140]
                relation = relationship_type(context); key = (source_id,target_id,relation)
                edge = edges.setdefault(key,{"source":source_id,"target":target_id,"type":relation,"confidence":"explicit_title_reference","citations":[],"evidence":[]})
                if page["citation_id"] not in edge["citations"]: edge["citations"].append(page["citation_id"])
                if len(edge["evidence"]) < 2: edge["evidence"].append(context)
    for source in documents.values():
        resolved = amendment_parent(source, documents)
        if resolved:
            target_id, relation = resolved; key=(source["id"],target_id,relation)
            edges.setdefault(key,{"source":source["id"],"target":target_id,"type":relation,"confidence":"title_derived_requires_review","citations":[],"evidence":["Relationship inferred from the amending law's title; verify against commencement and amendment provisions."]})
    law_edges=sorted(edges.values(),key=lambda e:(e["type"],e["source"],e["target"])); counts=defaultdict(int)
    for edge in law_edges: counts[edge["type"]]+=1
    connected={e["source"] for e in law_edges}|{e["target"] for e in law_edges}
    return {"schema_version":"2.0","method":"deterministic_law_links_v2","limitations":["Only relationships between corpus documents are shown.","Explicit title references are classified from nearby statutory language; they are not judicial conclusions.","Title-derived amendment links require review and are visibly labelled.","Missing laws remain corpus coverage gaps and are not fabricated as nodes."],"stats":{"nodes":len(documents),"documents":len(documents),"connected_laws":len(connected),"edges":len(law_edges),"relationship_counts":dict(sorted(counts.items())),"unresolved_title_aliases":len(unresolved)},"nodes":sorted(documents.values(),key=lambda n:(str(n.get("year") or ""),n["label"])),"edges":law_edges}

def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--output",type=Path,default=OUTPUT); args=parser.parse_args(); graph=build(); args.output.write_text(json.dumps(graph,indent=2,ensure_ascii=False)+"\n",encoding="utf-8"); print(json.dumps(graph["stats"])); return 0
if __name__ == "__main__": raise SystemExit(main())
