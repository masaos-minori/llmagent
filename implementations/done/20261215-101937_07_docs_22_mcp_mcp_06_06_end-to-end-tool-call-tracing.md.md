## Goal
State in `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` which hashing rule each store uses for `args_hash` and which field is safe to join on, without declaring a decision about the MCP-server rule (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the paragraph at lines 49-56 that begins "Two records of one operation join on the logical call id, `args_hash`, and `call`". Not in scope: any other section. English only.

## Assumptions
- The agent state row and the agent audit record share one rule after the code documents of this Plan land (`_canonical_args_hash`: sorted keys, compact separators, ASCII-escaped JSON, SHA-256); the ledger's `_normalize_args_hash` is its own rule and the MCP-side audit builder carries no `args_hash` (`mcp_02_03:63`).
- Documentation-only row, lightweight form; edit through `skills/python-documentation/SKILL.md` and verify each claim with `rg` against `scripts/` in the same pass.
- Overlap with the logical call id ownership Plan on `scripts/agent/tool_preparation.py` and `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` was judged compatible: disjoint hunks (generator and call-id pointer there; `_canonical_args_hash` and the `args_hash` join paragraph here); that Plan lands first.

## Design decisions
- Add after the Agent-side pair description: on the Agent side `args_hash` is the same value in the audit records and in `tool_call_state.args_hash` (`_canonical_args_hash`); the dedup ledger uses its own argument hash, so `args_hash` is not a join key between the ledger and the audit store, and those two join through `idempotency_key_hash`.
- Describe current behavior only; the cross-side canonical-rule decision stays open (Plan UNK-01).

## Alternatives considered
N/A: a targeted wording correction.

## Implementation
### Target file
`docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`

### Procedure
1. Open `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` at the paragraph at lines 49-56 that begins "Two records of one operation join on the logical call id, `args_hash`, and `call`". 2. Apply the wording change described under Details. 3. Run the doc gates.

### Method
Smallest possible diff; cite function names and module paths exactly as they exist (`scripts/agent/tool_preparation.py`, `scripts/agent/tool_audit.py`, `scripts/mcp_servers/dispatch.py`).

### Details
Add after the Agent-side pair description: on the Agent side `args_hash` is the same value in the audit records and in `tool_call_state.args_hash` (`_canonical_args_hash`); the dedup ledger uses its own argument hash, so `args_hash` is not a join key between the ledger and the audit store, and those two join through `idempotency_key_hash`.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (doc gates of `rules/tool-gates.md`: `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_consistency.py --domain agent`)
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- The chapter states the per-store rule and the safe join key without overclaiming (`REQ-004`).
- The doc gates pass.

## Out of Scope
- The MCP-server rule `dispatch._normalize_args_hash` and the integration test that pins the cross-side difference (owner decision deferred, Plan UNK-01), `args_hash` on the MCP-side builder, `tool_hash_key`, `args_preview_hash`, the dedup ledger schema, and any migration of stored digests.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the passage | Completed | 20261215-212448 | 20261215-212448 | Claim verified with rg against scripts/: _canonical_args_hash now the only agent-side rule (build_event calls it), _normalize_args_hash only in scripts/mcp_servers/dispatch.py, no args_hash in scripts/mcp_servers/audit.py. Wording applied. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | 20261215-212448 | run_validation_gates.py Pass (docs quality/structure/content policy), generate_reference_table.py --check no drift. |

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
- **Requirement ID**: `REQ-004` (document the per-store `args_hash` rule)
- **Source issue**: issues/20261214-141009_mcprev009_single-canonical-args-hash.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095954_mcprev009_single-canonical-args-hash.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101937
- **Related target files**: `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`
