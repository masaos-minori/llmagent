## Goal

- Satisfy REQ-008: rewrite
  `tests/integration/test_rag_llm_integration.py::test_c05_llm_empty_stream_returns_empty_content`
  (`:135-175`) with the `[DONE]` sentinel and the `message["content"]` assertion, and
  drop the `# noqa: BLE001` with the removed `except Exception` (`AC-6`, `AC-7`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Without a `[DONE]` sentinel, `stream()` terminates via `PREMATURE_EOF` (the Plan's
  probe raised `LLMTransportError kind=PREMATURE_EOF`); with `b"data: [DONE]\n\n"`
  appended, it returns `content: ''`.
- The swallowed `PREMATURE_EOF` path stays pinned where it already is:
  `tests/shared/test_llm_sse_stream.py:263-281`.
- The `# noqa: BLE001` sits on the `except` line at `:171` and is inert once the except
  is removed: `tools/check_suppression_justification.py` already allowlists this file
  (entry at `:68`), so dropping the noqa cannot trip the suppression gate.

## Design decisions

- Append `b"data: [DONE]\n\n"` to `sse_body` so `stream()` terminates normally.
- Remove the `try`/`except Exception` swallow and its noqa comment.
- Assert `resp.message["content"] == ""` and `resp.finish_reason is None` instead of
  `resp.text`: the def tests the empty-content contract at
  `scripts/shared/llm_sse_helpers.py:43-49`, not the transport's text rendering.

## Alternatives considered

- Keep the swallow and widen the assertion — rejected: the def would stay vacuous.
- Assert `resp.text == ""` — rejected: the Plan's corrected assertion names the
  message contract; `resp.text` rendering is not the contract under test.

## Implementation

### Target file
`tests/integration/test_rag_llm_integration.py` (Modify)

### Procedure

1. Append `b"data: [DONE]\n\n"` to the `sse_body` literal.
2. Remove the `try:`/`except Exception:` wrapper and the `# noqa: BLE001` comment; keep
   the `resp = await llm.stream(...)` call at the def's indentation.
3. Replace the assertion with `assert resp.message["content"] == ""` and
   `assert resp.finish_reason is None`.

### Method

Test-side only; the respx fixture body and the `LLMClient` construction stay unchanged.

### Details

The def keeps its name, its `httpx`/`respx`/`LLMClient` local imports, and its
`respx.mock(base_url=llm_url, assert_all_called=False)` shape. The empty-content SSE
body (`message_start` with `"content":[]`, then `message_stop`) stays as-is; only the
terminator is added.

## Compatibility considerations

- The def's name is unchanged; no other file references it.
- The file's allowlist entry in `tools/check_suppression_justification.py:68` covers
  the module regardless of the removed noqa; no allowlist edit is needed.

## Security considerations

N/A: the change is test-only; no production module, config, or deploy file is touched.

## Rollback considerations

`git checkout -- tests/integration/test_rag_llm_integration.py` restores the def. The
repair lands in the Phase 3 commit (`AC-13`).

## Validation plan

- `uv run pytest tests/integration/test_rag_llm_integration.py -q` → 9 defs pass
  (9 collected at the plan-time HEAD); the repaired def asserts an empty
  `message["content"]`.
- Mutation (`AC-7`, scratch copy inside the same directory): remove the `[DONE]`
  sentinel → the def fails (the stream raises instead of returning empty content);
  unlink the scratch copy.
- `uv run ruff check tests/integration/test_rag_llm_integration.py` and
  `uv run ruff format --check tests/integration/test_rag_llm_integration.py` → clean.

## Completion criteria

- `AC-6`: no pass-only handler or noqa-bearing swallow remains in the def.
- `AC-7`: the def fails under its named mutation.
- The module passes in full (9 defs).

## Out of Scope

- No other def in the module is touched.
- The `PREMATURE_EOF` transport pin in `tests/shared/test_llm_sse_stream.py` is not
  edited.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-150447 | 20261225-150503 | Files: tests/integration/test_rag_llm_integration.py REQ-008 rewrite: [DONE] sentinel added, swallow + noqa dropped; ruff check + format clean |
| 2 | Add or update tests per Validation plan | Completed | 20261225-150503 | 20261225-150503 | Module: 9 collected/9 passed; AC-7 scratch mutation (sentinel removed) failed the def, scratch unlinked; PREMATURE_EOF pin 28 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-153519 | 20261225-153519 | end-of-batch filtered full suite: 20474 passed, 10 failed (all pre-existing baseline: 7 tests/deploy/, 3 tests/agent/test_tool_runner.py database_unavailable), 1 skipped, 299.96s; gates Pass except check_test_taxonomy (3 pre-existing upstream findings, taxyrule001; changed files clean) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-008
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `tests/integration/test_rag_llm_integration.py`
