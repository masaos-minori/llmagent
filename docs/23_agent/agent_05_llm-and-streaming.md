---
title: "Agent LLM and Streaming"
area: agent
tags:
  - agent
  - llm
  - streaming
related:
  - agent_00_document-guide.md
  - agent_03_01_turn-processing-flow-overview.md
---
# Agent LLM and Streaming

Turn flow → [agent_03_01_turn-processing-flow-overview.md](agent_03_01_turn-processing-flow-overview.md)

## Purpose

Documenting the responsibilities of `LLMClient` and `RobustSSEParser`, the SSE streaming protocol, reconnection behavior, usage collection, partial completion processing, and runtime parameter generation.

## Design Intent

### LLMClient Objectives

`LLMClient` handles all HTTP communication with LLM endpoints. It is constructed within `AgentREPL.run()` and stored in `ctx.services.llm`.

### Hot-Reloadable Settings

`apply_config(**kwargs)` updates the following parameters without regenerating the instance: `temperature`, `max_tokens`, `retry_base_delay`, `sse_heartbeat_timeout`, `sse_malformed_retry`, `sse_reconnect_max`, `stream_retry_on_heartbeat_timeout`, and `stream_retry_on_malformed_chunk`. Fields passed as `None` remain unchanged. These are what `/reload` can change. Compression uses `llm_compress_temperature` and `llm_compress_max_tokens` of `LLMConfig`, which are passed in at `factory.py` and are not hot-reloadable.

### Request Payload

The streaming request dictionary (`messages`, `tools`, `temperature`, `max_tokens`, and `stream`) is built inside `LlmSseStreamHandler`. Tool definitions come from `RuntimeToolRegistry.llm_tool_definitions()`.

### Streaming Design Intent

`LLMClient.stream()` delegates to `LlmReconnectHandler.stream()`, which calls `LlmSseStreamHandler.stream_once()` once per connection attempt. Each attempt POSTs with `stream=True`, bounds every read by `sse_heartbeat_timeout`, feeds bytes to `RobustSSEParser`, forwards text deltas to `on_token()`, accumulates function-call deltas, reports usage through `on_usage()`, and ends on the `[DONE]` marker. SSE chunk parsing is decoupled into `LlmSseHelpers` (`shared/llm_sse_helpers.py`); the parser is in `shared/sse_parser.py`.

## Responsibility Boundary

### Reconnect Behavior (`LlmReconnectHandler.stream`, `shared/llm_reconnect.py`)

Retries `stream_once()` up to `sse_reconnect_max` times. Reconnection decision:

| Kind | Decision |
|---|---|
| `HEARTBEAT_TIMEOUT` | Follows `llm_stream_retry_on_heartbeat_timeout` flag |
| `MALFORMED_SSE_FRAME` | Follows `llm_stream_retry_on_malformed_chunk` flag |
| Others | Follows `LLMTransportError.retryable` |

**Boundary Condition:** `stream_once()` marks every error it raises with the output received so far: the content as `partial_text`, and `has_partial_tool_calls` for tool-call deltas. If either is set, a reconnection is NOT attempted; instead, an exception is immediately thrown. This prevents retrying a new request as a continuation of a partially generated assistant response.

When the stream completes with content, `on_token("\n")` is called once at the end, whether or not a reconnection occurred.

### RobustSSEParser (`shared/sse_parser.py`)

A parser per connection (one instance per connection attempt).

Parser behavior:
- Blank lines and SSE comments are skipped (keepalive).
- Malformed JSON increments `stat_parse_errors`. Exceeding `sse_malformed_retry` raises `MALFORMED_SSE_FRAME`.
- `[DONE]` sets `is_done=True`.

### Transport error translation

`stream_once()` translates every `httpx.RequestError` into `LLMTransportError`. `ConnectError`, `ConnectTimeout`, and `PoolTimeout` become a retryable `CONNECT_ERROR`, `ReadTimeout` a retryable `READ_TIMEOUT`, and any other request error a non-retryable `UNKNOWN_STREAM_ERROR`.

## Key Constraints

### Partial Completion Isolation

Partially completed responses are not added to the conversation history; they are saved only to `session_diagnostics` (case/action mapping: transport error handling in `scripts/agent/llm_turn_runner.py`).

### Retryable vs Fatal Semantics

HTTP status 429/503 are classified as `retryable=True` (`HTTP_STATUS_RETRYABLE`), while all other statuses are `retryable=False` (`HTTP_STATUS_FATAL`).

### Usage Statistical Limits

If the LLM endpoint returns a chunk containing a `usage` field, data is extracted from `prompt_tokens` and `completion_tokens` fields, and the `on_usage(prompt_tokens, completion_tokens)` callback is invoked. If no `usage` is returned, statistics remain `None`. `/context` displays the accumulated input token count when usage was reported, and otherwise the category-aware estimate from `shared/token_estimation.py`.

## Operational Notes

- `LLMTransportError` distinguishes pre-stream from in-stream failures (`phase`) and carries `retryable` and `partial_text`, which drive the reconnect decision. The full set of kinds is `LLMErrorKind` in `scripts/shared/llm_exceptions.py`.
- `PREMATURE_EOF` is raised if the SSE stream is exhausted with neither `[DONE]` nor a `finish_reason`. JSON decode failures raise `MALFORMED_SSE_FRAME`. `UTF8_PARTIAL_DECODE_ERROR` is defined in `LLMErrorKind` but nothing raises it.

## Keywords

- agent
- llm
- streaming
- response
- reconnect
- transport-error
- llm-client
