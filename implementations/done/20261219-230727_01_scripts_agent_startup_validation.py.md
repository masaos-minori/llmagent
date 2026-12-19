## Goal

Renumber the seven stage comments in `scripts/agent/startup_validation.py` to 1-7 in actual pipeline order (REQ-001: comments match execution order).

## Scope
**Release unit**: N/A: not part of a release unit

- Comment-only change: the seven numbered stage comments, three in `check_config` and four in `check_services`.

## Assumptions

- Cross-plan overlap recorded by `tools/check_plan_target_overlaps.py`: this doc row is also targeted by the startuprev001 plan (its REQ-002 reportability sentence). Judged compatible, not a conflict: that plan adds a distinct sentence, this document changes one citation string; either order is safe.
- The numbering form is kept (not replaced by stage names) because the documentation already cites the numbered form; recorded as a Plan decision, not a blocker.
- The ADR reference "6. Non-Persistence of Startup Validation Results" is the ADR's own section heading and is not a code comment citation, so it stays unchanged.

## Design decisions

- Use the Plan's mapping: config stage 1 (MCP authentication check), 2 (Component mandatoriness cross-check), 3 (Routing tier drift); runtime stage 4 (Embedding dimension agreement), 5 (Service readiness), 6 (MCP tool discovery and validation), 7 (RAG consistency).
- Rename the sub-numbered comments (`1b`, `5b`, `1c`) to plain numbers; the runtime stage comment currently numbered `3` stays within the runtime range only after renumbering, so no comment keeps a sub-letter.

## Alternatives considered

- Dropping numbering in favor of stage names: rejected per the Plan's decision, because the documentation cites the numbered comment verbatim and the citation form would have to change shape.

## Implementation
### Target file
`scripts/agent/startup_validation.py`

### Procedure
Renumber the seven stage comments in place.

### Method
- In `check_config`: `1b. MCP authentication check` to `1.`, `3. Component mandatoriness cross-check` to `2.`, `5b. Routing tier drift` to `3.`.
- In `check_services`: `1c. Embedding dimension agreement` to `4.`, `2. Service readiness` to `5.`, `4. MCP tool discovery and validation (consolidated)` to `6.`, `6. RAG consistency` to `7.`.

### Details
- Comment text after the number is unchanged; no code line is touched and no stage is reordered.
- English-only comments; 88-character line limit (`rules/coding.md`).

## Compatibility considerations

- No behavior change, so existing tests must keep passing unchanged; no public contract, config, or persisted state is affected.

## Security considerations

N/A: comment-only change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Target File/Module | Testing Strategy | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/startup_validation.py` | No-behavior-change check plus existing unit tests | `uv run pytest tests/agent/test_startup_validation.py` | Pass unchanged |
| Changed file | Read order check | comments read in file order | Numbers ascend 1-7 across `check_config` then `check_services` (AC-1) |
| Changed file | Fast gates | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria

- The seven comments read 1-7 in file order (AC-1).
- Existing tests pass unchanged and the fast gates pass; the documentation citation is updated by Plan row 2's document.

## Out of Scope

- The documentation citation update (Plan row 2, covered by its own procedure document).
- Any logic change or stage reordering.
- The ADR section heading "6. Non-Persistence of Startup Validation Results".

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Renumber the seven comments per Procedure/Method/Details | Completed | 20261220-075132 | 20261220-075132 | Changed files: `scripts/agent/startup_validation.py`; comments read 1-7 in file order |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-075738 | 20261220-075738 | `tests/agent/test_startup_validation.py` 35 passed unchanged; ruff clean; end-of-batch coverage run + diff-cover pending |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (stage comments in execution order)
- **Source issue**: issues/done/20261219-215117_startuprev005_stale-stage-comments.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-223013_startuprev005_stale-stage-comments.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-230727
- **Related target files**: `scripts/agent/startup_validation.py`
