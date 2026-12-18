import json

from lit_ng.graph import build


def test_graph_links_laws_not_word_entities(tmp_path):
    corpus = tmp_path / "corpus.jsonl"
    rows = [
        {"document_id":"d1","citation_id":"d1:p1","title":"Demo Principal Act 2010","category":"Act","legal_status":"enacted_status_unverified","legislative_year":"2010","text":"An Act to establish a principal framework."},
        {"document_id":"d2","citation_id":"d2:p1","title":"Demo Principal Amendment Act 2020","category":"Act","legal_status":"enacted_status_unverified","legislative_year":"2020","text":"This Act amends the Demo Principal Act 2010."},
    ]
    corpus.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    graph = build(corpus)
    assert all(node["type"] == "law" for node in graph["nodes"])
    assert any(edge["source"] == "d2" and edge["target"] == "d1" and edge["type"] == "amends" for edge in graph["edges"])
    assert all(edge["confidence"] in {"explicit_title_reference", "title_derived_requires_review"} for edge in graph["edges"])
