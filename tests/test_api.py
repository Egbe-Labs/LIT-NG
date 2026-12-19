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
    monkeypatch.setattr(api, "input_token_estimate", lambda context: len(context) // 4)
    monkeypatch.setattr(api, "corpus_pages", lambda: [
        {"document_id": "a"}, {"document_id": "a"}, {"document_id": "b"},
    ])
    preflight = api.benchmark_batch_preflight(["R01", "R01", "D01"], "full")
    assert preflight["question_ids"] == ["R01", "D01"]
    assert preflight["question_count"] == 2
    assert preflight["context_configuration"] == "full_corpus"
    assert preflight["requests"] == 2


def test_large_benchmark_batch_preflight_counts_all_full_corpus_requests(monkeypatch):
    import lit_ng.api as api
    monkeypatch.setattr(api, "corpus_context", lambda: "x" * 400)
    monkeypatch.setattr(api, "input_token_estimate", lambda context: len(context) // 4)
    monkeypatch.setattr(api, "corpus_pages", lambda: [{"document_id": "a"}])
    preflight = api.benchmark_batch_preflight([f"R{i:02d}" for i in range(1, 11)], "full")
    assert preflight["requests"] == 10
    assert preflight["estimated_input_tokens"] == 1000


def test_conflict_packet_is_scoped_and_retains_real_source_headers():
    import lit_ng.api as api
    context, pages, documents = api.conflict_evidence_context()
    assert 0 < pages < len(api.corpus_pages())
    assert 0 < documents < len({p["document_id"] for p in api.corpus_pages()})
    assert "<<<SOURCE ng-" in context
    assert "GRAPH-DERIVED LAW PAIRS" in context


def test_domain_benchmark_preflight_is_smaller_than_full_corpus():
    import lit_ng.api as api
    ids = ["R01", "R02"]
    domain = api.benchmark_batch_preflight(ids, "domain")
    full = api.benchmark_batch_preflight(ids, "full")
    assert domain["context_configuration"] == "domain_scoped"
    assert domain["estimated_input_tokens"] < full["estimated_input_tokens"]


def test_domain_context_includes_explicit_section_214_pages():
    import lit_ng.api as api
    index = api.benchmark_question_index()
    group = [{"id": "R01", "question": index["R01"]["question"]}]
    _, pages = api.benchmark_group_context(group, "domain")
    constitution_pages = {page["page"] for page in pages if page["title"] == "1999 CONSTITUTION OF NIGERIA"}
    assert {76, 77} <= constitution_pages


def test_local_conflict_fallback_returns_review_leads_without_claiming_conflicts():
    import lit_ng.api as api
    result = api.local_conflict_review("provider timeout", 300)
    assert result.answer
    assert "not confirmed conflicts" in result.answer
    assert result.provider["model"] == "local_graph_review"
    assert result.validation["verified_citations"] > 0
    assert result.context["mode"] == "graph_scoped_local_fallback"
    pending = api.local_conflict_review("", 0, pending=True)
    assert pending.provider["finish_reason"] == "pending"
    assert "Savant is analyzing" in pending.answer


def test_failed_conflict_provider_call_returns_local_review(monkeypatch):
    import lit_ng.api as api
    from lit_ng.savant import SavantError

    class FailedClient:
        def __init__(self, **kwargs): pass
        def complete(self, payload):
            assert payload["reasoning_effort"] == "low"
            raise SavantError("Savant request failed: timed out")

    monkeypatch.setattr(api, "SavantClient", FailedClient)
    result = api.trace(api.TraceRequest(question="Identify potential conflicts across the full corpus"))
    assert result.provider["finish_reason"] == "provider_failed"
    assert result.validation["verified_citations"] > 0


def test_saved_batch_can_be_reopened_after_process_job_memory_is_empty(tmp_path, monkeypatch):
    import json
    import lit_ng.api as api
    monkeypatch.setattr(api, "ROOT", tmp_path)
    monkeypatch.setattr(api, "BATCH_JOBS", {})
    monkeypatch.setattr(api, "corpus_sha256", lambda: "current")
    job_id = "a" * 32
    folder = tmp_path / "evals/results/ui-batches"
    folder.mkdir(parents=True)
    (folder / f"{job_id}.json").write_text(json.dumps({"batch_id":job_id,"status":"completed","question_ids":["R01"],"answers":[{"question_id":"R01"}],"context":{"corpus_sha256":"current"}}), encoding="utf-8")
    assert api.get_benchmark_batch(job_id)["completed_questions"] == 1
    assert api.benchmark_batch_history()["runs"][0]["job_id"] == job_id


def test_benchmark_batch_keeps_completed_group_when_next_group_fails(tmp_path, monkeypatch):
    import json
    import lit_ng.api as api
    from lit_ng.savant import SavantResult, SavantError

    monkeypatch.setattr(api, "ROOT", tmp_path)
    monkeypatch.setattr(api, "corpus_context", lambda: "source text")
    monkeypatch.setattr(api, "input_token_estimate", lambda context: len(context) // 4)
    monkeypatch.setattr(api, "corpus_pages", lambda: [{"document_id": "a"}])
    monkeypatch.setattr(api, "corpus_sha256", lambda: "hash")
    monkeypatch.setattr(api, "page_index", lambda: {})
    monkeypatch.setattr(api, "BATCH_JOBS", {"job": {"created_at": "now", "job_id": "job"}})
    calls = []
    class FakeClient:
        def __init__(self, **kwargs): pass
        def complete(self, payload):
            calls.append(payload)
            if len(calls) == 2:
                raise SavantError("Savant stream ended before [DONE]; provider outcome unknown")
            ids = [q["id"] for q in json.loads(payload["messages"][1]["content"][1]["text"].split("QUESTIONS:\n", 1)[1])]
            return SavantResult(json.dumps({"answers": [{"question_id": q, "answer": "Mock", "executive_conclusion": "Mock", "confidence": 50, "uncertainty": [], "citations": []} for q in ids]}), "subq-savant-1.4", "stop", {"prompt_tokens": 100}, "mock")
    monkeypatch.setattr(api, "SavantClient", FakeClient)
    api._run_benchmark_batch("job", api.BenchmarkBatchRequest(question_ids=[f"R{i:02d}" for i in range(1, 7)], context_mode="full"))
    job = api.BATCH_JOBS["job"]
    assert job["status"] == "partial"
    assert job["completed_questions"] == 1
    assert len(job["result"]["answers"]) == 1
    assert (tmp_path / "evals/results/ui-batches/job.json").exists()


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
