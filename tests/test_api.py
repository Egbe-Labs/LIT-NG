from lit_ng.api import excerpt_is_present, local_coverage_warnings, validate_model_output


def test_excerpt_validation_normalizes_whitespace():
    assert excerpt_is_present("one police force", "There is one   police\nforce for Nigeria")


def test_local_warnings_do_not_call_corpus_absence_a_legal_gap():
    warnings = local_coverage_warnings("How does the Police Act affect the Fifth Alteration?")
    assert any("not present" in warning for warning in warnings)
    assert any("absent from the corpus" in warning for warning in warnings)


def test_validator_rejects_invented_citation(monkeypatch):
    monkeypatch.setattr("lit_ng.api.page_index", lambda: {})
    claims, citations, metrics = validate_model_output({
        "citations": [{"citation_id": "invented:p99", "section": "1", "supporting_excerpt": "fake"}],
        "claims": [{"claim": "fake", "citation_ids": ["invented:p99"], "confidence": 99}],
    })
    assert citations[0].validation_status == "invalid"
    assert claims[0].status == "unsupported"
    assert metrics["citation_validity"] == 0


def test_validator_resolves_document_id_only_with_unique_verbatim_page(monkeypatch):
    page = {"citation_id": "ng-act-demo:p2", "document_id": "ng-act-demo", "title": "Demo Act", "page": 2, "text": "The exact statutory words."}
    monkeypatch.setattr("lit_ng.api.page_index", lambda: {page["citation_id"]: page})
    claims, citations, metrics = validate_model_output({
        "citations": [{"citation_id": "ng-act-demo", "section": "1", "supporting_excerpt": "exact statutory words"}],
        "claims": [{"claim": "supported", "citation_ids": ["ng-act-demo"], "confidence": 90}],
    })
    assert citations[0].citation_id == "ng-act-demo:p2"
    assert citations[0].validation_status == "verified"
    assert claims[0].status == "supported"
    assert metrics["citation_validity"] == 1


def test_question_cache_is_bound_to_corpus_hash(tmp_path, monkeypatch):
    import json
    import lit_ng.api as api

    monkeypatch.setattr(api, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(api, "VERTICAL_SLICE_RESULT", tmp_path / "missing.json")
    monkeypatch.setattr(api, "corpus_sha256", lambda: "new-hash")
    path = api.cached_result_path("question")
    path.write_text(json.dumps({"context":{"corpus_sha256":"old-hash"}}), encoding="utf-8")
    assert api.read_cached_result("question") is None


def test_full_context_compacts_whitespace_without_losing_page_boundaries(monkeypatch):
    import lit_ng.api as api

    api.corpus_context.cache_clear()
    monkeypatch.setattr(api, "corpus_pages", lambda: [{"citation_id":"doc:p1","title":"Act","category":"Act","legal_status":"unverified","text":"Section 1.\n\n  Words   here."}])
    context = api.corpus_context()
    assert "<<<SOURCE doc:p1" in context
    assert "Section 1. Words here." in context
    api.corpus_context.cache_clear()


def test_history_only_returns_successful_current_corpus_runs(tmp_path, monkeypatch):
    import json
    import lit_ng.api as api

    monkeypatch.setattr(api, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(api, "corpus_sha256", lambda: "current")
    valid = {
        "question": "A valid completed trace?", "answer": "Returned output",
        "executive_conclusion": "Conclusion", "created_at": "2026-12-18T10:00:00Z",
        "context": {"corpus_sha256": "current"}, "provider": {}, "validation": {},
    }
    (tmp_path / "valid.json").write_text(json.dumps(valid), encoding="utf-8")
    (tmp_path / "failed.json").write_text(json.dumps({"question": "failed", "error": "boom"}), encoding="utf-8")
    (tmp_path / "stale.json").write_text(json.dumps({**valid, "context": {"corpus_sha256": "old"}}), encoding="utf-8")

    records = api.successful_trace_history()
    assert len(records) == 1
    assert records[0]["answer"] == "Returned output"
    assert records[0]["question_key"] == "valid"


def test_benchmark_api_never_exposes_ground_truth():
    import lit_ng.api as api

    payload = api.benchmark_questions()
    assert payload["count"] == 100
    assert payload["ground_truth_exposed"] is False
    assert {group["type"] for group in payload["groups"]} == {"reasoning", "decision"}
    assert "answer" not in payload["groups"][0]["questions"][0]


def test_benchmark_batch_preflight_deduplicates_and_uses_full_context(monkeypatch):
    import lit_ng.api as api

    monkeypatch.setattr(api, "corpus_context", lambda: "x" * 400)
    monkeypatch.setattr(api, "corpus_pages", lambda: [
        {"document_id": "a"}, {"document_id": "a"}, {"document_id": "b"},
    ])
    preflight = api.benchmark_batch_preflight(["R01", "R01", "D01"])
    assert preflight["question_ids"] == ["R01", "D01"]
    assert preflight["question_count"] == 2
    assert preflight["context_configuration"] == "full_corpus"


def test_benchmark_batch_schema_requires_exact_answer_count():
    import lit_ng.api as api

    answers = api._benchmark_batch_schema(20)["json_schema"]["schema"]["properties"]["answers"]
    assert answers["minItems"] == 20
    assert answers["maxItems"] == 20


def test_single_flight_guard_detects_trace_and_batch_jobs(monkeypatch):
    import lit_ng.api as api

    monkeypatch.setattr(api, "JOBS", {"t1": {"job_id": "t1", "status": "running", "phase": "provider"}})
    monkeypatch.setattr(api, "BATCH_JOBS", {})
    assert api.active_provider_job() == {"kind": "trace", "job_id": "t1", "status": "running", "phase": "provider"}

    monkeypatch.setattr(api, "JOBS", {"done": {"job_id": "done", "status": "completed"}})
    monkeypatch.setattr(api, "BATCH_JOBS", {"b1": {"job_id": "b1", "status": "queued", "phase": "queued"}})
    assert api.active_provider_job()["kind"] == "benchmark_batch"
