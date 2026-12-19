"""Isolated SubQ Savant adapter using the verified Chat Completions contract.

No request is made merely by importing this module. Live use requires an explicit
SUBQ_API_KEY and caller action; tests use mocked transport only.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
import http.client
import time
from dataclasses import dataclass
from typing import Any, Callable

DEFAULT_BASE_URL = "https://api.subq.ai/v1"
DEFAULT_MODEL = "subq-savant-1.4"


class SavantError(RuntimeError):
    pass


@dataclass(frozen=True)
class SavantResult:
    answer: str
    model: str
    finish_reason: str
    usage: dict[str, Any]
    response_id: str


def build_payload(
    *, system: str, context: str, question: str, model: str = DEFAULT_MODEL,
    reasoning_effort: str = "high", max_tokens: int | None = None,
    prompt_cache_key: str | None = None,
    response_format: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if reasoning_effort not in {"low", "high", "max"}:
        raise ValueError("reasoning_effort must be low, high, or max")
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": [
                {"type": "text", "text": context},
                {"type": "text", "text": question},
            ]},
        ],
        "reasoning_effort": reasoning_effort,
    }
    if max_tokens is not None:
        if max_tokens < 1:
            raise ValueError("max_tokens must be positive")
        payload["max_tokens"] = max_tokens
    if prompt_cache_key:
        payload["prompt_cache_key"] = prompt_cache_key
    if response_format:
        payload["response_format"] = response_format
    return payload


def parse_response(data: dict[str, Any]) -> SavantResult:
    try:
        choice = data["choices"][0]
        content = choice["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise SavantError("Malformed Savant response") from exc
    if not content:
        raise SavantError(f"Savant returned no visible answer (finish_reason={choice.get('finish_reason')})")
    return SavantResult(
        answer=content, model=data.get("model", ""),
        finish_reason=choice.get("finish_reason", ""), usage=data.get("usage", {}),
        response_id=data.get("id", ""),
    )


class SavantClient:
    def __init__(
        self, api_key: str | None = None, base_url: str = DEFAULT_BASE_URL,
        timeout: float = 180.0,
        max_elapsed: float | None = None,
        opener: Callable[..., Any] = urllib.request.urlopen,
    ) -> None:
        self.api_key = api_key or os.getenv("SUBQ_API_KEY", "")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_elapsed = max_elapsed
        self.opener = opener

    def complete(self, payload: dict[str, Any]) -> SavantResult:
        if not self.api_key:
            raise SavantError("SUBQ_API_KEY is not configured")
        payload = {**payload, "stream": True}
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"), method="POST",
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        try:
            started = time.monotonic()
            with self.opener(request, timeout=self.timeout) as response:
                content_type = response.headers.get("Content-Type", "") if hasattr(response, "headers") else ""
                if "text/event-stream" not in content_type:
                    return parse_response(json.loads(response.read()))
                parts: list[str] = []
                model = response_id = finish_reason = ""
                usage: dict[str, Any] = {}
                done = False
                for raw_line in response:
                    if self.max_elapsed is not None and time.monotonic() - started > self.max_elapsed:
                        raise SavantError(f"Savant exceeded the {self.max_elapsed:g}s total runtime limit; provider outcome unknown")
                    line = raw_line.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"):
                        continue
                    data_line = line[5:].strip()
                    if data_line == "[DONE]":
                        done = True
                        break
                    chunk = json.loads(data_line)
                    model = chunk.get("model", model)
                    response_id = chunk.get("id", response_id)
                    usage = chunk.get("usage") or usage
                    for choice in chunk.get("choices", []):
                        delta = choice.get("delta") or {}
                        content = delta.get("content")
                        if content:
                            parts.append(content)
                        finish_reason = choice.get("finish_reason") or finish_reason
                if not done:
                    raise SavantError("Savant stream ended before [DONE]; provider outcome unknown")
                if not parts:
                    raise SavantError(f"Savant returned no visible answer (finish_reason={finish_reason}, usage={usage})")
                if finish_reason == "length":
                    raise SavantError(f"Savant answer was truncated (finish_reason=length, usage={usage})")
                return SavantResult("".join(parts), model, finish_reason, usage, response_id)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:2000]
            raise SavantError(f"Savant HTTP {exc.code}: {body}") from exc
        except (urllib.error.URLError, TimeoutError, http.client.RemoteDisconnected, ConnectionError) as exc:
            raise SavantError(f"Savant request failed: {exc}") from exc
        return parse_response(data)

