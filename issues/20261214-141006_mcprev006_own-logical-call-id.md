# Put the logical call id in one owner

## Priority
Low

## Summary
Two private functions named `_logical_call_id` exist in `scripts/agent/`: a zero-argument uuid7 generator in `tool_preparation.py`, and a one-argument accessor in `tool_call_identity.py` that reads the id out of a prepared call's execution context. `tool_runner.py` imports the accessor while `tests/agent/test_tool_preparation.py` imports the generator, and `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` names a third home (`tool_runner._logical_call_id`) that no longer exists. Give the concept one owner module and one name per operation.

## Background
- Generator: `scripts/agent/tool_preparation.py:152-169`
  ```
  def _logical_call_id() -> str:
      """Return the opaque UUIDv7 logical call id for one prepared call.

      ``uuid.uuid7()`` covers both project venvs (3.14); the fallback composes the
      same RFC 9562 layout (48-bit ms timestamp, version 7, 74 random bits) on the
      3.13 floor declared by ``requires-python``, which CI runs.
      """
      uuid7 = getattr(uuid, "uuid7", None)
      if callable(uuid7):
          return str(uuid7())
      value = (...)
      return str(uuid.UUID(int=value))
  ```
  Used at `tool_preparation.py:146` (no replay directive matched), `:185` (`call_id=call_id or _logical_call_id()` inside `new_execution_context()`), and by `tests/agent/test_tool_preparation.py:462-465` (`from agent.tool_preparation import _logical_call_id` then `value = _logical_call_id()`, asserting `parsed.version == 7` and `parsed.variant == uuid.RFC_4122` under a monkeypatched absent `uuid.uuid7`).
- Accessor: `scripts/agent/tool_call_identity.py:17-25`
  ```
  def _logical_call_id(pc: PreparedToolCall) -> str:
      """The call's logical call id from the preparation-phase execution context.

      Sole key for the tool_call_state row and the audit idempotency_key field
      (mcpdl001 REQ-003): the same uuid7 the transport sends as
      X-Idempotency-Key. Nothing is derived - the old key derivations collided.
      """
      return pc.context.call_id if pc.context else ""
  ```
  `tool_call_identity.py`'s module docstring states the module's purpose: "The decisions that name a call and classify it live here so tool_runner keeps execution orchestration only (ADR-018 draft, python-refactoring Path C)."
- Consumer: `scripts/agent/tool_runner.py:30-34` imports `_classify_retry_class`, `_logical_call_id`, `_side_effecting` from `agent.tool_call_identity`, and calls `_logical_call_id(pc)` at lines 115 (`record_tool_intent(ctx, pc.name, pc.args, _logical_call_id(pc))`), 230 (`key = _logical_call_id(pc)`), 409, and 418. `tool_runner.py:43` also imports `PreparedToolCall, prepare_tool_calls` from `agent.tool_preparation`, so the same file has both modules in scope and the accessor form is the one it uses.
- The empty-string return is meaningful, not a default: `scripts/shared/http_transport.py:288-302` refuses a call whose `context` is missing or whose `call_id` is empty before any HTTP send (`error_type="routing"`), with the comment "AC-3: sending without a logical id re-creates the identical-args collision the derived key used to cause - refuse at the wire gate."
- Stale document reference: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:43-45` says the logical call id is "generated once at tool-call preparation (`tool_runner._logical_call_id`)" - `rg -n "_logical_call_id" scripts/agent/tool_runner.py` shows no `def` there; the function moved to `tool_call_identity.py` under the ADR-018 split named in that module's docstring.
- No manifest entry names either helper: `rg -n "_logical_call_id|tool_call_identity" registry/manifests/*.yaml` returns no match.
(`tool_call_identity.py` is 1571 B, `tool_preparation.py` 14018 B. Explicit in code, Confidence: High; the docs reference being stale is Explicit in docs, Confidence: High.)

## Problem
One concept, "the logical call id", is implemented in two modules under the same private name with incompatible signatures. The generator is the only place a uuid7 (or its 3.13 fallback) is composed; the accessor is the only place the stored id is read. A reader of `tool_runner.py` cannot tell which module owns the identifier, and a maintainer who wants to change the identifier rule (version, fallback layout, or the empty-id sentinel) has to know that the two halves live in different files - the fallback composition sits in the module whose name suggests "preparation", while the module that documents itself as owning "the decisions that name a call" does not own the naming.

The name collision is also actively misleading in test imports: `tests/agent/test_tool_preparation.py:462` imports `_logical_call_id` from `agent.tool_preparation` and calls it with no arguments. The same import line pasted into a `tool_runner` test would import the accessor and produce a call with the wrong arity. mypy catches that in the type-checked tree, but the test file's import is the place where the collision reads as "this is the same function".

The stale docs reference is the third symptom of the same split: the document that explains end-to-end call tracing points at a module that no longer defines the function, so a maintainer following the docs lands in the wrong file.

## Reason for Change
The batch's other items remove duplication or type holes; this one removes a naming ambiguity in the identifier that the whole MCP-call contract keys on (`X-Idempotency-Key`, the `tool_call_state` row, and the audit `idempotency_key` field). It is cheap - it changes names and a docs sentence, not behavior - and it makes `tool_call_identity.py`, the module the ADR-018 split created to own call naming, actually own it. It is Low priority because nothing is broken today: the correct function is called at each site.

## Implementation Intent
Choose one owner and make the two operations distinguishable:
- Preferred: move the generator into `scripts/agent/tool_call_identity.py` (the module whose stated purpose is naming a call) and rename the two operations so the name pair expresses the operation, for example `_new_logical_call_id()` (generator) and `_logical_call_id(pc)` (accessor). `tool_preparation.py` then imports the generator for `new_execution_context()` and `_resolve_replay_call_id()`.
- Alternative, if the maintainer prefers the generator to stay with preparation because it is what constructs a `ToolExecutionContext`: keep both functions where they are and rename the generator (`_new_logical_call_id()` in `tool_preparation.py`), leaving the accessor's name untouched so `tool_runner.py`'s four call sites do not change.
- Either way, fix `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` to name the module that actually defines the function, and check `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` and `docs/41_db/` for the same stale reference.

## Target Files or Areas
- `scripts/agent/tool_call_identity.py` (`_logical_call_id`, lines 17-25)
- `scripts/agent/tool_preparation.py` (`_logical_call_id`, lines 152-169; uses at 146, 185)
- `scripts/agent/tool_runner.py` (import at lines 30-34; calls at 115, 230, 409, 418)
- `tests/agent/test_tool_preparation.py` (lines 462-469)
- `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` (lines 43-45)

## Required Changes
- One module owns the logical call id concept, with distinct names for "generate a new id" and "read this call's id".
- Keep the uuid7-fallback composition byte-identical (the RFC 9562 bit layout and the `getattr(uuid, "uuid7", None)` seam), and keep `tests/agent/test_tool_preparation.py:457-469`'s version/variant assertions working against the new location.
- Update the stale docs reference to the defining module.

## Constraints
- No behavior change: the generated value must stay a version-7, RFC-4122-variant uuid7 string, and the accessor must keep returning `""` when the prepared call has no execution context - that empty value is the sentinel the transport's AC-3 gate refuses on (`shared/http_transport.py:288-302`). Do not replace the empty string with a generated id or with an exception.
- The `getattr(uuid, "uuid7", None)` fallback must stay: the project runs on the 3.13 floor declared by `requires-python` in CI, where `uuid.uuid7` is absent (`AGENTS.md` Environment), and the test monkeypatches `uuid.uuid7` to `None` to prove the fallback.
- `tool_call_identity.py` imports `agent.tool_preparation` today (`tool_call_identity.py:13` `from agent.tool_preparation import PreparedToolCall`). If the generator moves into `tool_call_identity.py`, that creates a reverse import (`tool_preparation` importing `tool_call_identity`), i.e. a module-level import cycle between the two. Removing the cycle is part of this option: the generator does not need `PreparedToolCall`, so the accessor's import is the one that could move to `TYPE_CHECKING`, and `PYTHONPATH=scripts uv run lint-imports` must stay at 10 kept / 0 broken (no contract covers intra-`agent` direction, so the cycle is a reviewability problem, not a contract violation).
- Renaming the accessor changes four `tool_runner.py` call sites and the audit/state-row key name in test docstrings (`tests/agent/test_audit_log_format.py:551,582`, `tests/agent/test_tool_audit.py:204`, `tests/agent/test_tool_approval_preflight.py:1664` name "logical call id" in prose only); renaming the generator changes `tool_preparation.py` and one test import. Prefer the smaller edit.
- `_logical_call_id` is private and has no manifest entry, so no reference-table regeneration is required, but verify with `uv run python tools/generate_reference_table.py --check`.

## Acceptance Criteria
- `rg -n "def _logical_call_id" scripts` returns at most one match, and the two logical-call-id operations have distinct names.
- `rg -n "_logical_call_id|_new_logical_call_id" scripts tests` shows every call site matching the module that defines it.
- `rg -n "tool_runner._logical_call_id" docs` returns no match.
- `uv run pytest tests/agent/test_tool_preparation.py tests/agent/test_tool_audit.py tests/agent/test_audit_log_format.py` passes, then `uv run pytest tests/agent` passes.
- `uv run mypy scripts/agent` and `uv run ruff check scripts/agent` are clean; `uv run python tools/check_module_size.py` stays ALL OK (`tool_call_identity.py` 1571 B, `tool_preparation.py` 14018 B).

## Testing Expectations
- Run the uuid7 fallback test first (`uv run pytest tests/agent/test_tool_preparation.py -k "uuid7 or fallback"`), then `uv run pytest tests/agent/test_tool_audit.py tests/agent/test_audit_log_format.py` (they pin that the audit record carries the logical call id), then `uv run pytest tests/agent`.
- Cycle proof, if the generator moves: `python -c "import agent.tool_preparation, agent.tool_call_identity"` succeeds and a grep of the two modules' import blocks shows no import cycle between them.
- `uv run mypy scripts/agent`, `uv run ruff check scripts/agent`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
`docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:43-45` must be corrected to name the module that defines the function; this is the only code-claim edit in this issue. Run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for the edited chapter per `rules/tool-gates.md`, and re-check other chapters for the same stale reference with `rg -n "tool_runner\._logical_call_id|_logical_call_id" docs`.

## Out of Scope
- The audit record's `args_hash` computation and its canonicalization rules (`issues/20261214-141009_mcprev009_single-canonical-args-hash.md`).
- `_canonical_args_hash()` and `ToolExecutionContext`'s field set (`tool_preparation.py:105-112`, `shared/transport_dto.py:43`).
- The replay-directive matching that decides whether a prepared call reuses an existing id (`tool_preparation.py:_resolve_replay_call_id`, lines 115-150).
- The transport's AC-3 empty-id refusal itself (`shared/http_transport.py:288-302`).

## Dependencies
- Independent of every other `mcprev` item: no other issue edits `tool_preparation.py`, `tool_call_identity.py`, or `tool_runner.py`.
- `issues/20261214-141009_mcprev009_single-canonical-args-hash.md` touches `_canonical_args_hash()` in the same file (`tool_preparation.py`); if both land, order this issue first so the hash change does not have to move around a rename.
- No dependency on the workflow batch: `flowrev*` items cover `agent/workflow/tool_call_state_ops.py`, which consumes the id but is not edited here.

## Unresolved Questions
- Needs confirmation: whether the ADR-018 split (recorded in `tool_call_identity.py`'s module docstring) intended that module to own id generation as well as id reading, or deliberately left generation in preparation because `new_execution_context()` is the single construction site. The docstring's wording ("The decisions that name a call ... live here") and the code's placement disagree (`不明`).
- Needs confirmation: whether the empty-string return of the accessor is a contract value other code depends on beyond the transport gate - `rg -n "_logical_call_id" scripts/agent` shows four `tool_runner.py` call sites and `tool_runner.py:230` uses it as a dedup key, and whether an empty key there has a defined meaning was not traced in this review (`不明`).

## AI Implementation Instruction
Rename first, move second: prefer the option that does not create an import cycle between `tool_preparation.py` and `tool_call_identity.py`. Keep the uuid7 fallback byte-identical, keep the empty-id sentinel, and fix the stale docs reference in the same change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-141006
- **Related target files**: `scripts/agent/tool_call_identity.py`, `scripts/agent/tool_preparation.py`, `scripts/agent/tool_runner.py`, `tests/agent/test_tool_preparation.py`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
