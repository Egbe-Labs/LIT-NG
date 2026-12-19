import pytest
import http.client
import io
import json

from lit_ng.savant import SavantError, build_payload, parse_response


def test_payload_matches_verified_chat_completions_shape():
    payload = build_payload(system="cite sources", context="[doc:p1] text", question="What changed?", reasoning_effort="max")
    assert payload["model"] == "subq-savant-1.4"
    assert payload["messages"][1]["content"][0] == {"type": "text", "text": "[doc:p1] text"}
    assert "temperature" not in payload


def test_rejects_unverified_reasoning_value():
    with pytest.raises(ValueError):
        build_payload(system="x", context="y", question="z", reasoning_effort="none")


def test_mocked_response_parsing_is_explicitly_not_a_live_test():
    result = parse_response({
        "id": "mock", "model": "subq-savant-1.4",
        "choices": [{"message": {"content": "Mock answer"}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5},
    })
    assert result.answer == "Mock answer"


def test_empty_visible_answer_is_not_silently_accepted():
    with pytest.raises(SavantError):
        parse_response({"choices": [{"message": {"content": None}, "finish_reason": "length"}]})


def test_transport_disconnect_becomes_controlled_provider_error():
    from lit_ng.savant import SavantClient

    def disconnected(*args, **kwargs):
        raise http.client.RemoteDisconnected("closed")

    with pytest.raises(SavantError, match="request failed"):
        SavantClient(api_key="test", opener=disconnected).complete({"model": "test"})


def test_streamed_chat_completion_assembles_answer_and_requires_done():
    from lit_ng.savant import SavantClient

    class Stream(io.BytesIO):
        headers = {"Content-Type": "text/event-stream"}
        def __enter__(self): return self
        def __exit__(self, *args): self.close()

    chunks = [
        {"id":"r1","model":"subq-savant-1.4","choices":[{"delta":{"content":"{\"answer\":"},"finish_reason":None}]},
        {"choices":[{"delta":{"content":"\"yes\"}"},"finish_reason":"stop"}]},
        {"choices":[],"usage":{"prompt_tokens":100,"completion_tokens":12}},
    ]
    body = b"".join(f"data: {json.dumps(x)}\n\n".encode() for x in chunks) + b"data: [DONE]\n\n"
    seen = []
    def opener(request, timeout):
        seen.append(json.loads(request.data))
        return Stream(body)
    result = SavantClient(api_key="test", opener=opener).complete({"model":"subq-savant-1.4"})
    assert seen[0]["stream"] is True
    assert result.answer == '{"answer":"yes"}'
    assert result.usage["prompt_tokens"] == 100
    with pytest.raises(SavantError, match="before \\[DONE\\]"):
        SavantClient(api_key="test", opener=lambda *a, **k: Stream(body.split(b"data: [DONE]")[0])).complete({"model":"subq-savant-1.4"})


def test_stream_has_total_runtime_guard(monkeypatch):
    from lit_ng.savant import SavantClient
    class Stream(io.BytesIO):
        headers = {"Content-Type": "text/event-stream"}
        def __enter__(self): return self
        def __exit__(self, *args): self.close()
    ticks = iter([0.0, 11.0])
    monkeypatch.setattr("lit_ng.savant.time.monotonic", lambda: next(ticks))
    with pytest.raises(SavantError, match="total runtime limit"):
        SavantClient(api_key="test", max_elapsed=10, opener=lambda *a, **k: Stream(b"data: {}\n\n")).complete({"model":"test"})

