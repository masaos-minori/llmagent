## Goal
Widen `_canonical_args_hash` to accept a `Mapping` and state in its docstring that it is the single agent-side `args_hash` rule (`REQ-001`) without changing the digest (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the parameter annotation, the docstring, and the `Mapping` import. Not in scope: the JSON serialization (`json.dumps` with `sort_keys` and compact separators), `_resolve_replay_call_id`, and the generator rename of another Plan.

## Assumptions
- The rule is canonical because the repository designates it: `scripts/agent/context.py:299-302` names it, the grant and the gateway compare against it (`tool_approval.py:335`, `repository_gateway.py:131`), and replay and state rows store it.
- `typing.Any` stays imported for other uses in the module.
- Overlap with the logical call id ownership Plan on `scripts/agent/tool_preparation.py` and `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` was judged compatible: disjoint hunks (generator and call-id pointer there; `_canonical_args_hash` and the `args_hash` join paragraph here); that Plan lands first.

## Design decisions
- Annotation-only change: `Mapping[str, Any]` accepts the audit builder's `Mapping[str, object]` call (the function only reads items via `json.dumps`).
- Docstring states the rule: sorted keys, compact separators, ASCII-escaped, SHA-256 hex, raising on non-serializable values.

## Alternatives considered
Renaming the function public was rejected: five test modules and three production modules import the private name.

## Implementation
### Target file
`scripts/agent/tool_preparation.py`

### Procedure
1. Change `args: dict[str, Any]` to `args: Mapping[str, Any]`. 2. Import `Mapping` from `collections.abc`. 3. Extend the docstring. 4. Run the tests that pin stored constants.

### Method
Do not change the `json.dumps` arguments or the encoding. Confirm the digest of a sample is byte-identical before and after.

### Details
Consumers that must stay unchanged: `tool_approval.py:335`, `repository_gateway.py:131`, `_resolve_replay_call_id`, `new_execution_context`, and tests in `tests/agent/workflow/test_workflow_state_store.py` and `tests/agent/test_tool_runner.py`.

## Compatibility considerations
N/A: type widening only; every existing call passes a `dict`.

## Security considerations
N/A: the authorization-boundary digest is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_tool_preparation.py tests/agent/test_tool_approval_preflight.py tests/agent/test_tool_approval_paths.py tests/agent/workflow/test_workflow_state_store.py tests/agent/test_tool_runner.py`
- `uv run mypy scripts` and `uv run ruff check scripts tests`
- `uv run pytest tests/integration/test_replay_directive_across_restart.py tests/integration/test_call_state_matrix_across_processes.py -m integration`

## Completion criteria
- `_canonical_args_hash` accepts a `Mapping` and documents the single rule (`REQ-001`).
- All stored-constant tests pass unchanged (`REQ-005`).

## Out of Scope
- The MCP-server rule `dispatch._normalize_args_hash` and the integration test that pins the cross-side difference (owner decision deferred, Plan UNK-01), `args_hash` on the MCP-side builder, `tool_hash_key`, `args_preview_hash`, the dedup ledger schema, and any migration of stored digests.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Widen the annotation and extend the docstring in `scripts/agent/tool_preparation.py` | Completed | 20261215-211136 | 20261215-211435 | Files: scripts/agent/tool_preparation.py Stale check clean; claims verified against source (:105-112). Digest byte-identical before/after (sample with U+2028, 2**70). |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261215-211435 | mypy scripts clean; ruff scripts tests clean (incl. --select I); lint-imports 10 kept/0 broken; check_module_size ALL OK; 312 targeted tests pass; integration 16 pass. |
| 3 | Update documentation: covered by the three documentation documents of this Plan | Completed | — | 20261215-213642 | Executed through the three documentation procedures of this Plan (05, 06, 07), archived in the same batch. |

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
- **Requirement ID**: `REQ-001`, `REQ-005` (single agent-side rule, digest unchanged)
- **Source issue**: issues/20261214-141009_mcprev009_single-canonical-args-hash.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095954_mcprev009_single-canonical-args-hash.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101937
- **Related target files**: `scripts/agent/tool_preparation.py`
