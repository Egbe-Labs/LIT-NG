import pytest
import http.client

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

