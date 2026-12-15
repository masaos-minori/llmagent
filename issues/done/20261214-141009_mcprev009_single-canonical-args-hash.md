# Canonicalize the args hash once for the agent side

## Priority
High

## Summary
The contract field `args_hash` is produced by three different canonicalization rules in this repository. Two of them are on the agent side and disagree whenever the tool arguments contain non-ASCII text: `agent.tool_preparation._canonical_args_hash()` escapes non-ASCII (`json.dumps` default `ensure_ascii=True`), while `agent.tool_audit.build_event()` hashes `shared.json_utils.dumps()` output, which emits raw UTF-8. The same call therefore stores two different `args_hash` values in `tool_call_state` and in `audit_events`, which breaks the documented join between them. Reproduced below.

## Background
The three rules:
1. `scripts/agent/tool_preparation.py:105-112`
   ```
   def _canonical_args_hash(args: dict[str, Any]) -> str:
       """Hex sha256 over canonical-JSON args (sorted keys, compact separators).

       Same computation as the approval grant's hash, so the gateway can compare
       the grant and the context at the authorization boundary.
       """
       canonical = json.dumps(args, sort_keys=True, separators=(",", ":"))
       return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
   ```
   Used for the execution context (`tool_preparation.py:187` `args_hash=_canonical_args_hash(args)`), the approval grant (`tool_approval.py:335` `args_hash=_canonical_args_hash(pc.args)`), and the replay match (`tool_preparation.py:_resolve_replay_call_id`, lines 115-150).
2. `scripts/agent/tool_audit.py:200-203` (inside `build_event()`, defined at `tool_audit.py:162-176`):
   ```
   args_hash=(
       hashlib.sha256(_json_dumps(args).encode("utf-8")).hexdigest()
       if args is not None
       else ""
   ),
   ```
   `_json_dumps` is `shared.json_utils.dumps` (`tool_audit.py:21-22` `from shared.json_utils import dumps as _json_dumps`), whose signature is `def dumps(obj: object, option: int | None = orjson.OPT_SORT_KEYS) -> str` (`scripts/shared/json_utils.py:23-38`) - orjson output: compact separators, sorted keys, and raw non-ASCII bytes.
3. `scripts/mcp_servers/dispatch.py:108-112`
   ```
   def _normalize_args_hash(args: ToolArgs) -> str:
       """Deterministic hash of arguments so logically identical arguments match
       regardless of insertion order."""
       serialized = json.dumps(args, sort_keys=True, default=str)
       return sha256(serialized.encode("utf-8")).hexdigest()
   ```
   No `separators` argument, so `json.dumps` inserts `", "` and `": "`, and `default=str` coerces non-JSON-serializable values instead of raising. Used at `dispatch.py:633-634` and stored in the dedup ledger row (`shared/mcp_dedup_rows.py:54` `args_hash: str`; `shared/mcp_dedup_claim.py:135`).

The two agent-side rules reach two different stores for the same call:
- `scripts/agent/tool_runner.py:115` `record_tool_intent(ctx, pc.name, pc.args, _logical_call_id(pc))` - passes the raw args, so the audit record's `args_hash` comes from rule 2. `tool_runner.py:409` and `:418` do the same for the completion record.
- `scripts/agent/tool_runner.py:230-250` `key = _logical_call_id(pc)` ... passes `context.args_hash` - the rule 1 value - into the state-row write, which lands in `tool_call_state.args_hash` (`scripts/agent/workflow/tool_call_state_ops.py:75-97`, whose comment reads "`args_hash` is the canonical argument hash computed at preparation"; `workflow/state_store.py:147-157`).
- `scripts/agent/context.py:299-302` states the contract: "`args_hash` is the hex sha256 over canonical-JSON args - the same value `agent.tool_preparation._canonical_args_hash` produces at preparation - and is the field replay-directive reconstruction matches a reissued call against."

Reproduction (run from the repository root, ASCII case first to show why the existing tests pass):
```
$ PYTHONPATH=scripts uv run python - <<'PY'
import hashlib
from shared.json_utils import dumps as _json_dumps
from agent.tool_preparation import _canonical_args_hash
args = {"argv": ["git", "commit", "-m", "日本語のメッセージ"], "cwd": "/srv/プロジェクト"}
print(_canonical_args_hash(args)[:24],
      hashlib.sha256(_json_dumps(args).encode("utf-8")).hexdigest()[:24])
ascii_args = {"argv": ["git", "log"], "cwd": "/srv/project/src"}
print(_canonical_args_hash(ascii_args) ==
      hashlib.sha256(_json_dumps(ascii_args).encode()).hexdigest())
PY
dc63143faecd95e0f3438617 c056dd8ffd45bda63e4d5ab3   # differ for non-ASCII args
True                                                # agree for ASCII args
```
The intermediate JSON strings differ the same way: `json.dumps` emits `"\u65e5\u672c\u8a9e"` where orjson emits `日本語`.

What the suite already pins:
- `tests/integration/test_shell_audit_correlation.py:317-343` `test_args_hash_is_not_a_shared_join_key_across_the_three_stores` asserts `agent_hash != dispatcher_hash` (rules 1 and 3) with the docstring "the two stores that do carry it use two canonicalization rules. Asserted as observed behavior so the gap stays visible until the owner decides which rule is the join rule." Its `ARGS` is ASCII-only (`:49` `ARGS: dict[str, Any] = {"argv": ["git", "log"], "cwd": "/srv/project/src"}`), so the ASCII agreement between rules 1 and 2 is what that test's `assert agent_row["args_hash"] == agent_hash` rests on.
- `tests/agent/test_dedup_audit_correlation.py:382` `assert intent["args_hash"] == completion["args_hash"] == args_hash` - both records from rule 2, so consistent.
- `tests/agent/workflow/test_workflow_state_store.py:1216,1257` `assert row.args_hash == _canonical_args_hash(args)` - rule 1 in the state row.
- `tests/agent/test_tool_runner.py:2557` `assert recorded[6] == _canonical_args_hash(args)` - the state-row value.
- No production comparison of an audit record's `args_hash` with a state row's or dedup row's `args_hash`: `rg -n "args_hash" scripts/audit_store scripts/agent/commands` shows only the column in DDL, insert, and integrity field lists (`audit_store/ddl.py:45`, `audit_store/store.py:106`, `audit_store/integrity.py:56,64`). The agent never sends its `args_hash` to a server (`rg -n "args_hash" scripts/shared/http_transport.py scripts/shared/tool_executor.py` returns no match; the headers are `X-Idempotency-Key`, `X-Execution-Mode`, `X-Session-Id`, `shared/http_transport.py:303-308`).
A fourth hash site exists in the same path and is a different field: `scripts/shared/tool_executor_helpers.py:38-50` `tool_hash_key()` computes an MD5 over `f"{name}:{_json_dumps(args)}"` for failed-call tracking, and its own docstring states "NOT for cache keys ... The real duplicate-call cache lives server-side in `mcp_servers/dispatch.py` and is keyed by the caller's idempotency key". It is not an `args_hash` producer and the shared helper this issue introduces must not absorb it.
(Explicit in code plus the reproduction above, Confidence: High for the divergence; Confidence: High that no production code compares the two agent-side values today.)

## Problem
The failure mode is silent and language-dependent. For a call whose arguments are ASCII, the state row and the audit records agree. For a call whose arguments contain Japanese text - which is the normal case in this project's file, shell, and RAG-facing tools - `tool_call_state.args_hash` and `audit_events.args_hash` are different digests of the same arguments. Nothing reports it: the two writes use different helpers, both of which "look canonical", and the existing correlation tests only exercise ASCII arguments.

That directly contradicts the contract statements the code and docs make about this field:
- `agent/context.py:299-302` calls the value "the same value `agent.tool_preparation._canonical_args_hash` produces at preparation", while the audit record that carries the same `idempotency_key` produced it through a different helper.
- `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:48` and `agent/tool_result_audit.py:54` describe joining records of one operation on the logical call id and `args_hash`; that join holds for the call id in every case and for `args_hash` only when the arguments happen to be ASCII.
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:63` describes the same correlation, and `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:78` describes the ledger's "normalized hash of the arguments" using the same term for rule 3.

The divergence is also a one-line-change hazard: rule 2 depends on `shared.json_utils.dumps`'s default `option` parameter (`json_utils.py:23`). If a caller ever passes a different option, or the default changes, the audit-side digest moves without any change at the audit site, and the ASCII coincidence the tests rely on can disappear for reasons no reviewer would connect to `args_hash`.

Finally, the two agent-side rules differ in error behavior, not only in bytes: rule 1 raises on a non-JSON-serializable argument, while rule 3 (`default=str`) coerces it. A single shared rule must pick one behavior deliberately, because the fail-closed behavior of the dedup and approval paths depends on whether a malformed argument is rejected or stringified.

## Reason for Change
This is the only item in the batch with a demonstrated incorrect output today, and the batch is otherwise about typing and duplication hygiene. The other MCP-call items make the same data flow auditable (`mcprev002` types the tool entries, `mcprev006` consolidates the logical call id); the logical call id is the field that already correlates these stores reliably (`test_shell_audit_correlation.py:303-315` shows the join is rebuilt from the id rather than from stored hashes), which is the argument for canonicalizing the second join field to the same standard instead of leaving three rules in place.

## Implementation Intent
Make the agent side compute `args_hash` once, then decide the cross-side question:
- Add one canonical helper - candidate home `scripts/shared/json_utils.py` (next to `dumps()`, so both agent call sites reach it) or `scripts/shared/tool_metadata.py` - for example `canonical_args_hash(args: Mapping[str, object]) -> str`, with the rule stated in its docstring: sorted keys, compact separators, `ensure_ascii` choice fixed, and the non-serializable behavior fixed (raise, or a documented `default=str`).
- Point `tool_preparation._canonical_args_hash()` and `tool_audit.build_event()`'s `args_hash` field at that helper, so `tool_call_state.args_hash` and `audit_events.args_hash` become the same digest for the same arguments.
- Decide which rule is the canonical one and record it. The ASCII-visible difference today is `ensure_ascii` (rule 1 escapes, rule 2 does not); the substantive choices are (a) non-ASCII escaping - raw UTF-8 is preferable if the goal is a readable, storage-stable digest, and (b) `default=str` - rule 3's coercion is the behavior that hides malformed arguments.
- Then treat rule 3 (`dispatch._normalize_args_hash`) either as the same shared helper (removing the divergence the `test_shell_audit_correlation.py` test currently pins as an open owner decision) or as an intentionally side-local value whose docstring and docs say so explicitly. Do not leave it in the ambiguous middle.
- Update `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `mcp_03_01_dispatch-and-routing.md`, and `mcp_06_06_end-to-end-tool-call-tracing.md` to state which rule each store uses and which field is safe to join on.

## Target Files or Areas
- `scripts/agent/tool_preparation.py` (`_canonical_args_hash`, lines 105-112)
- `scripts/agent/tool_audit.py` (`build_event`'s `args_hash` field, lines 200-203)
- `scripts/shared/json_utils.py` (candidate home of the shared helper)
- `scripts/mcp_servers/dispatch.py` (`_normalize_args_hash`, lines 108-112)
- `scripts/agent/tool_approval.py` (line 335, grant hash - verification only)
- `scripts/agent/workflow/tool_call_state_ops.py` and `workflow/state_store.py` (verification only: they pass the value through)
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `mcp_03_01_dispatch-and-routing.md`, `mcp_06_06_end-to-end-tool-call-tracing.md`
- `tests/agent/test_dedup_audit_correlation.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/test_tool_runner.py`, `tests/integration/test_shell_audit_correlation.py`, `tests/agent/test_tool_preparation.py`

## Required Changes
- One agent-side implementation of the `args_hash` computation, used by both the preparation/approval path and the audit builder.
- A test that covers a non-ASCII argument case and asserts the state-row value equals the audit-record value (the case no test covers today).
- A recorded owner decision about the MCP-server-side rule, with the docs updated to match.

## Constraints
- Digest values change. Every stored `args_hash` produced by the changed side becomes inconsistent with rows written before the change: `tool_call_state` rows and `audit_events` rows already in `/opt/llm/` databases keep their old digests. Confirm what must keep matching across the change boundary - the concrete risk is an existing replay directive or approval grant whose stored hash is compared with a newly computed one (`tool_preparation.py:_resolve_replay_call_id`, `tool_approval.py:335`). If a stored hash must stay valid, the change requires a version marker or an accepted migration window; that decision belongs to the owner, not to the implementer.
- Do not change the approval-grant comparison semantics in the same step: `tool_preparation.py:108-109` states the grant hash and the context hash must be computed identically so the gateway can compare them at the authorization boundary. If the rule changes, both sides of that comparison change together.
- Do not weaken fail-closed behavior: rule 1 raises on non-serializable args; if the shared helper adopts `default=str`, that is a behavior change at the authorization boundary and must be justified in the issue's resolution, not slipped in.
- `shared/` is a leaf package (`.importlinter:19-28` contract `shared must not import from agent, mcp_servers, rag, or db`): a shared helper may be used by `agent` and by `mcp_servers`, and must not import from either. `PYTHONPATH=scripts uv run lint-imports` must stay at 10 kept / 0 broken.
- `shared/json_utils.py` is orjson-based (`json_utils.py:23-38`); do not add a second JSON serializer into it without stating which function is canonical for hashing and which is for display.
- `tests/integration/test_shell_audit_correlation.py:317-343` is the current record of the cross-side gap and is explicitly marked "Asserted as observed behavior so the gap stays visible until the owner decides which rule is the join rule." It may only be updated after that decision is recorded.
- The `args_hash` column stays `TEXT NOT NULL` (`audit_store/ddl.py:45`) with the empty-string default (`audit_store/events.py:227`): the MCP-side builder carrying no `args_hash` (`mcp_02_03:63`, `test_shell_audit_correlation.py:337`) is intentional and is not fixed by this issue.
- Do not fold `shared/tool_executor_helpers.py::tool_hash_key()` (MD5, `:38-50`) into the shared helper: it keys failed-call tracking, not the `args_hash` contract field, and changing it would move a fourth value nobody joins on.

## Acceptance Criteria
- `rg -n "def _canonical_args_hash|def _normalize_args_hash|def canonical_args_hash" scripts` reports the expected number of hash implementations (one agent-side helper plus, if the owner keeps it side-local, the documented server rule) and no inline `sha256(_json_dumps(args)` in `scripts/agent/tool_audit.py`.
- `rg -n "hashlib.sha256(_json_dumps" scripts` returns no match.
- A test exists whose arguments contain non-ASCII text and which asserts `tool_call_state.args_hash == audit_events.args_hash` for the same call.
- The existing ASCII assertions still pass: `uv run pytest tests/agent/test_dedup_audit_correlation.py tests/agent/workflow/test_workflow_state_store.py tests/agent/test_tool_runner.py` and, with the owner decision recorded, `uv run pytest tests/integration/test_shell_audit_correlation.py -m integration`.
- `uv run mypy scripts` and `uv run ruff check scripts` are clean with no new suppression; `uv run python tools/check_module_size.py` stays ALL OK.

## Testing Expectations
- Add the failing case first, at the helper level: non-ASCII args, assert both production call sites produce the same digest. Confirm it fails before the change and passes after.
- Run `uv run pytest tests/agent/test_tool_preparation.py tests/agent/test_tool_approval_preflight.py` (grant/context comparison), then `uv run pytest tests/agent`, then `uv run pytest tests/integration/test_shell_audit_correlation.py -m integration`.
- Replay proof: `uv run pytest tests/integration/test_replay_directive_across_restart.py` and `tests/integration/test_call_state_matrix_across_processes.py`, which assert `row.args_hash` equals a stored constant (`:196`, `:209`, `:546`) - these are the tests that show whether stored digests must survive the change.
- `uv run mypy scripts`, `uv run ruff check scripts`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
Three documents make claims about `args_hash` that the code does not currently support, and all three must be reconciled with the chosen rule: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:63`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:78`, and `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:48`. `scripts/agent/context.py:299-302`'s docstring claim must also become true for non-ASCII arguments. Run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, `check_docs_consistency.py --domain agent`, and `check_docstrings.py` per `rules/tool-gates.md` for each edited document. `args_hash` appears in the audit contract; check `registry/manifests/` for an entry that names the hashing rule and regenerate with `uv run python tools/generate_reference_table.py --manifests --type agent` then `--check` if a manifest docstring changes.

## Out of Scope
- Adding `args_hash` to the MCP-side audit builder so `mcp_tool_exec` rows carry it (`mcp_02_03:63` records this as deliberate: "`build_event()` on the MCP side takes no `args_hash` value").
- The logical call id's ownership (`issues/20261214-141006_mcprev006_own-logical-call-id.md`).
- The dedup ledger's schema, states, and retention (`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `shared/mcp_dedup_*`).
- `args_preview_hash` and the audit preview truncation (`tool_audit.py:130-145`).
- Correlation via `idempotency_key_hash`, which already works and is the join the existing integration test rebuilds (`test_shell_audit_correlation.py:303-315`).

## Dependencies
- Owner decision first: the cross-side rule choice (shared rule vs documented side-local rule) gates how far this change goes. Until it is answered, only the agent-side consolidation is safe to implement.
- Sequence after `issues/20261214-141006_mcprev006_own-logical-call-id.md` if both land: both touch `scripts/agent/tool_preparation.py`.
- No dependency on `issues/20261214-141002_mcprev002_type-validated-tool-entries.md` (different files), though both concern the schema/contract of tool arguments.
- Adjacent to `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`'s dedup contract; if the ledger's hash rule changes, that document and `shared/mcp_dedup_*` tests move with it.

## Unresolved Questions
- Needs confirmation: which rule is the intended canonical rule - rule 1 (sorted, compact, ASCII-escaped), rule 2 (sorted, compact, raw UTF-8), or a third explicit choice. No document states the intended `ensure_ascii` behavior (`不明`).
- Needs confirmation: whether stored `args_hash` values from before the change must remain comparable, i.e. whether an existing replay directive, approval grant, or dedup row can be matched against a call prepared after the change. The integration tests above pin stored constants, which suggests hashes must be stable across a process restart but not necessarily across a code change (`不明`).
- Needs confirmation: whether the MCP-server rule should also become the shared helper. The repository currently asserts the two rules differ on purpose (`test_shell_audit_correlation.py:317-343`), and the "owner decides which rule is the join rule" note is an open item with no recorded decision (`不明`).
- Needs confirmation: whether `default=str` is acceptable at the authorization boundary, since rule 1's raising behavior and rule 3's coercing behavior are different fail-closed choices (`不明`).

## AI Implementation Instruction
Consolidate the agent side into one helper and prove it with a non-ASCII test. Do not touch the MCP-server rule or the stored-hash compatibility question until the owner answers which rule is canonical; if the answer is not available, stop after the agent-side consolidation and report that the cross-side gap and its test remain as they are.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-141009
- **Related target files**: `scripts/agent/tool_preparation.py`, `scripts/agent/tool_audit.py`, `scripts/shared/json_utils.py`, `scripts/mcp_servers/dispatch.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
