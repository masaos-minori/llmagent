## Goal
Compute the audit record's `args_hash` with `_canonical_args_hash` instead of the inline orjson rule (`REQ-001`) so it equals `tool_call_state.args_hash` for every argument shape (`REQ-002`), with the failing tests added first (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the `args_hash=` expression in `build_event`, one import, and the two companion test files. Not in scope: `idempotency_key_hash`, `_json_dumps` uses at `:137,149`, other `build_event` callers' arguments.

## Assumptions
- `agent.tool_preparation` imports only `agent.tool_arg_validator` at runtime, so importing it from `tool_audit.py` creates no cycle; `tool_approval.py` and `repository_gateway.py` already import the same private name.
- Divergent shapes (Plan Step 2, reproduced): non-ASCII text, `{"f": 1e-07}`, U+2028, `NaN` (rule 2 emits `null`), and `2 ** 70` (orjson raises `TypeError: Integer exceeds 64-bit range`).
- `tests/agent/test_dedup_audit_correlation.py:372` computes the expected digest with the audit-side rule; it passes today only because its arguments are ASCII, so it must use `_canonical_args_hash`.
- Overlap with the logical call id ownership Plan on `scripts/agent/tool_preparation.py` and `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` was judged compatible: disjoint hunks (generator and call-id pointer there; `_canonical_args_hash` and the `args_hash` join paragraph here); that Plan lands first.

## Design decisions
- Keep `args is not None` guard and the empty-string result for `None`.
- `hashlib` stays imported for `idempotency_key_hash`; `_json_dumps` stays imported for its other uses.

## Alternatives considered
Moving the rule into `shared/json_utils.py` was rejected: it is orjson-based and a second serializer there would blur which function is canonical; the existing function is already the documented definition.

## Implementation
### Target file
`scripts/agent/tool_audit.py`

### Procedure
1. Companion tests first: add the five-shape `build_event` tests and the non-ASCII correlation case, fix the expected-digest computation at `:372`; run and confirm the new cases fail on current code. 2. In `build_event` replace the inline expression with `_canonical_args_hash(args) if args is not None else ""`. 3. Add `from agent.tool_preparation import _canonical_args_hash`. 4. Re-run.

### Method
`_canonical_args_hash` takes a `Mapping[str, Any]` after the previous document; pass `args` unchanged. Do not catch serialization errors: the audit failure policy is unchanged.

### Details
`rg -n "hashlib.sha256\(_json_dumps" scripts` must return no match afterwards. `build_event` has ten call sites that all pass raw argument mappings, so one change reaches every agent audit record.

### Companion test files
- `tests/agent/test_tool_audit.py`
  - Procedure: Add parametrized `build_event` tests for non-ASCII, `{"f": 1e-07}`, U+2028, `NaN`, and `2 ** 70` argument shapes asserting `args_hash == _canonical_args_hash(args)`.
  - Validation: The new tests fail before the source change and pass after.
- `tests/agent/test_dedup_audit_correlation.py`
  - Procedure: Compute the expected digest at `:372` with `_canonical_args_hash` and add a non-ASCII variant of the intent/completion correlation test.
  - Validation: `uv run pytest tests/agent/test_dedup_audit_correlation.py` passes.

## Compatibility considerations
Audit digests for non-ASCII, tiny-float, `NaN`, and U+2028 arguments change for new rows only; nothing compares them (`rg args_hash scripts/audit_store scripts/agent/commands`) and `audit_store/integrity.py` recomputes from stored values, so old rows stay verifiable.

## Security considerations
N/A: the digest is not a credential; the fail-closed behavior of the authorization path is unchanged, and rule 1 accepts a superset of what orjson accepted in the shapes found.

## Rollback considerations
Revert the commit; new rows written in between keep the new digest, which no code compares.

## Validation plan
- `uv run pytest tests/agent/test_tool_audit.py tests/agent/test_dedup_audit_correlation.py tests/agent/test_tool_runner.py tests/agent/workflow/test_workflow_state_store.py`
- `uv run pytest tests/integration/test_shell_audit_correlation.py tests/integration/test_replay_directive_across_restart.py tests/integration/test_call_state_matrix_across_processes.py -m integration`
- `uv run mypy scripts`, `uv run ruff check scripts tests`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`
- `PYTHONPATH=scripts uv run python -c "import agent.tool_audit, agent.tool_preparation"`
- `uv run pytest tests/agent`

## Completion criteria
- `rg -n "hashlib.sha256\(_json_dumps" scripts` returns no match (`REQ-001`).
- For the five shapes `build_event(...).args_hash == _canonical_args_hash(args)`; the new tests failed before and pass after (`REQ-002`).
- `tests/agent/test_dedup_audit_correlation.py` computes its expected digest with `_canonical_args_hash` and covers a non-ASCII call (`REQ-003`).
- The integration tests that pin rule 1 constants and the cross-side difference pass unchanged (`REQ-005`).

## Out of Scope
- The MCP-server rule `dispatch._normalize_args_hash` and the integration test that pins the cross-side difference (owner decision deferred, Plan UNK-01), `args_hash` on the MCP-side builder, `tool_hash_key`, `args_preview_hash`, the dedup ledger schema, and any migration of stored digests.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the failing five-shape tests in `tests/agent/test_tool_audit.py` and the non-ASCII correlation case plus the expected-digest fix in `tests/agent/test_dedup_audit_correlation.py` (companions) | Completed | 20261215-212100 | 20261215-212100 | Stale check clean. Claims verified: inline rule at :200-203, args param Mapping[str, object] or None at :172, 10 call sites, no import cycle. All five shapes confirmed divergent (orjson 1e-7 vs json 1e-07). 6 new tests fail on current code. |
| 2 | Use `_canonical_args_hash` in `build_event` in `scripts/agent/tool_audit.py` | Completed | 20261215-212119 | 20261215-212119 | Applied. Deviation recorded: the companion test's _json_dumps import became unused after the fix at :372, removed per ruff F401. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261215-212119 | Post-change: 260 targeted tests pass, 20 integration pass, tests/agent 5769 pass. mypy scripts clean, ruff clean, lint-imports 10 kept/0 broken, module size ALL OK, import smoke ok. |
| 4 | Update documentation: covered by the three documentation documents of this Plan | Completed | — | 20261215-213642 | Executed through the three documentation procedures of this Plan (05, 06, 07), archived in the same batch. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005` (one rule for the audit record)
- **Source issue**: issues/20261214-141009_mcprev009_single-canonical-args-hash.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095954_mcprev009_single-canonical-args-hash.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101937
- **Related target files**: `scripts/agent/tool_audit.py`, `tests/agent/test_tool_audit.py`, `tests/agent/test_dedup_audit_correlation.py`
