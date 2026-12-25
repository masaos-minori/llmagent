## Goal
Remove four entries from `DEFAULT_ALLOWLIST` and record the bucket rationale above it (`REQ-002`, `REQ-004`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit
- Edits only the `DEFAULT_ALLOWLIST` set and the comment above it; detection rules, CLI, and exit codes are unchanged.

## Assumptions
- Runs after the procedures for `scripts/db/helper.py`, `scripts/eventbus/app.py`, and `scripts/rag/repository.py`: no entry is removed before its justification is verified (Plan Design item 6).
- The default run reports two findings in other work (`tests/agent/memory/test_memory_lifecycle.py:146`, `tests/agent/memory/test_memory_retriever.py:1027`); they are not this change's concern and stay as reported (Plan Background).

## Design decisions
- Remove exactly: `tests/agent/shared/test_mcp_health_interpretation.py` (zero coverage), `scripts/db/helper.py`, `scripts/eventbus/app.py`, `scripts/rag/repository.py`. Keep `scripts/eventbus/ack_route.py`, `scripts/eventbus/route_helpers.py`, and `scripts/mcp_servers/github/github_server.py` (no verifiable reason, Plan Design item 8).
- No allowlist-length test is added (Plan Design decision D3).

## Alternatives considered
N/A: the approach is fixed by the Plan (Design decisions D1 to D3).

## Implementation
### Target file
`tools/check_suppression_justification.py`

### Procedure
1. Confirm the empty-allowlist run reports no finding for the three justified files.
2. Delete the four entries.
3. Add the bucket rationale comment above the block.
4. Verify the length and the default run.

### Method
Edit tool; the allowlist is a Python set of paths, so delete one line per entry.

### Details
- The comment names the three accepted classes: test-double `type: ignore` entries in `tests/`, detector-input literals in `tests/tools/test_check_suppression_justification.py`, and `scripts/` entries held for lack of a verifiable reason (with the follow-up note).
- Expected: 36 entries; `rg -n 'test_mcp_health_interpretation' tools/check_suppression_justification.py` reports no match.

## Compatibility considerations
N/A: comment or governance text only; detection rules, CLI, and exit codes are unchanged.

## Security considerations
N/A: no code path, credential, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Parse `DEFAULT_ALLOWLIST`: 36 entries; the `rg` detector reports no match.
- `uv run python tools/check_suppression_justification.py --allowlist <empty file>`: `304 issue(s) found`.
- `uv run python tools/check_suppression_justification.py`: only the two findings named in Assumptions.
- `uv run pytest tests/tools/test_check_suppression_justification.py -q` (14 passed); `uv run ruff check tools/check_suppression_justification.py`; `uv run mypy tools/check_suppression_justification.py`.

## Completion criteria
- The allowlist holds 36 entries with the rationale comment above it, and the tool tests, ruff, and mypy pass.

## Out of Scope
Removing any suppression marker, fixing the findings behind them, `tests/` suppression edits, and every file other than the target (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the target as described in Implementation > Procedure | Completed | 2026-12-25 | 2026-12-25 | Changed tools/check_suppression_justification.py: 36 entries, rationale comment; empty-allowlist run 304; default run only the 2 findings of other work; 14 passed |
| 2 | Run the validation plan | Completed | 2026-12-25 | 2026-12-25 | Validation plan run; see step 1 |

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
- **Requirement ID**: REQ-002, REQ-004, REQ-005
- **Source issue**: issues/20261224-111436_taudit005_suppression-allowlist-pruning.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-223904_taudit005_suppression-allowlist-pruning.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-153808
- **Related target files**: `tools/check_suppression_justification.py`
