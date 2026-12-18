# Savant integration contract

Verified against official SubQ documentation on 2026-12-16:

- Base URL: `https://api.subq.ai/v1`.
- Authentication: `Authorization: Bearer $SUBQ_API_KEY`.
- Versioned model: `subq-savant-1.4` (preview); alias `subq-savant-latest`.
- Context window: 4M tokens shared by input and output.
- Supported generation endpoints: Chat Completions and Responses.
- Chat Completions endpoint: `POST /v1/chat/completions`, with required `model`
  and `messages`; visible answer at `choices[0].message.content`.
- `reasoning_effort`: `low`, `high` (default), or `max`; it cannot be disabled.
- Temperature is fixed at 1; omit it or send 1. Use `max_tokens`, not
  `max_completion_tokens`; reasoning and the visible answer share that allowance.
- Prompt cache affinity can use `prompt_cache_key` or `x-session-id`.

Official references:

- https://docs.subq.ai/using-the-api/generate-text/
- https://docs.subq.ai/endpoints/chat-completions-api/
- https://docs.subq.ai/using-the-api/models/

The isolated adapter uses Chat Completions and has mocked contract tests. No live API
test has been run because no credential was supplied, and no paid/full-corpus call is
authorized. Before a live integration test: list available models for the key, send a
small smoke request, measure actual token usage, validate structured output/citations,
then request approval for any paid large-context run. Never log the API key.
