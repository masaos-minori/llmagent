## Goal

State the memory overview as the implemented shape at HEAD: the retention periods are configured, the
context-overflow behavior is defined, and the closed governance item is not cited as open.

## Scope
**Release unit**: N/A: not part of a release unit

Plan step 3 (Phase 3) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change
Responsibility (frozen row 3): Modify — replace the stale `SHARED-007` citation; record the retention
periods as configured rather than undecided.

## Assumptions

- `SHARED-007` is closed by commit `510951768` and the failure contract is implemented in
  `scripts/agent/context_budget.py` (`FAIL_CLOSED_REASONS`, `REASON_IRREDUCIBLE_OVERFLOW`), so the citation
  must read as closed, not as undefined behavior (Plan A2).
- Retention per event type is configured at `config/agent.toml:138` and implemented in
  `scripts/db/episodic_retention.py`, so `SHARED-005` is not the right citation for that sentence.
- The file is not inside the release unit, so its line can change independently of rows 10-18.

## Design decisions

- Only the part of the sentence that is stale changes: the retention clause and the `SHARED-007` citation;
  the schema-mismatch statement stays, because it records a final ADR decision.
- The citation is rewritten to the governance item that is still open for the surviving sub-claim, so the
  inventory stays consistent with the checker.

## Alternatives considered

- Keeping the `SHARED-005` citation and adding a note: rejected, because the periods are configured, so the
  sentence would assert an implementation gap that does not exist.

## Implementation
### Target file
`docs/23_agent/agent_11_01_memory-overview-and-modes.md`

### Procedure
Reword the context-budget sentence so the failure behavior is stated as implemented, and reword the
retention sentence so the configured periods are stated as configured; remove the closed-item citation.

### Method
Name the implementing module for each claim so the statement is verifiable from `scripts/`, and keep any
retired-name mention inside a historical-marker sentence from `tools/_docs_consistency_lib.py`.

### Details
Lines to correct: `docs/23_agent/agent_11_01_memory-overview-and-modes.md:61` ("The failure behavior when
mandatory input alone exceeds the context limit is undefined (SHARED-007)") and `:119` ("The retention period
per Episodic event type is undecided (SHARED-005) and the context-overflow failure behavior is undefined
(SHARED-007)"). `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md:43` carries the
same claim and is row 14.

## Compatibility considerations

Read by `tools/check_docs_consistency.py --domain agent`; cited by 9 files in `docs/`. The `SHARED-007` and
`SHARED-005` citations are compared against the governance inventory, so the wording must not cite a closed
item.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent`: 0 errors and 0 warnings.
- `uv run python tools/check_canonical_source_registry.py`, `uv run python tools/check_canonical_source_conflicts.py`, `uv run python tools/check_needs_confirmation_inventory.py`: 0 findings.
- `uv run pytest tests/tools/test_check_agent_docs_consistency.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

The two sentences describe HEAD, no closed item is cited as open, and the domains report no issues (AC-001,
AC-002, AC-003).

## Out of Scope

The ADR index invariant evidence rows owned by
`issues/20261127-085938_amem010_final-validation-gate.md`; `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`
(row 14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword `:61` and `:119` per Procedure/Method/Details | Pending | — | — | Plan step 3, frozen row 3 |
| 2 | Run the documentation checkers (`check_docs_consistency.py --domain agent`, `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`) and `uv run python tools/run_validation_gates.py` | Pending | — | — | `rules/tool-gates.md` docs rows |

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
- **Requirement ID**: `REQ-001` (governance items describe only unimplemented sub-claims); `REQ-002` (retired-name statements are historical phrasing); `AC-001`, `AC-002`, `AC-003`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`
