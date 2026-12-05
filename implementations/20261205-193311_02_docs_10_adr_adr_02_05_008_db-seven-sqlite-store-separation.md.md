## Goal

Bring the ADR's current-state statements and its `SHARED-007` citation in line with HEAD, and remove the
reference to a symbol that no longer exists.

## Scope
**Release unit**: documentation symbol references

Plan step 2 (Phase 2) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change
Responsibility (frozen row 2): Modify — replace the stale `SHARED-007` citation with the closed state,
reword the current-implementation claim for the retired memory model, state the `session` vector
enablement as implemented, remove the `rebuild_vec()` reference.

## Assumptions

- Part 1 lists only open items, so `SHARED-007` is not re-added; the citation records the closed state
  (Plan A2, `git log -S "SHARED-007"` commit `510951768`).
- The failure contract is implemented in `scripts/agent/context_budget.py` (`FAIL_CLOSED_REASONS`,
  `REASON_IRREDUCIBLE_OVERFLOW`), so the citation reads as closed rather than as an open issue.
- The ADR decision itself is unchanged; only the recorded state of the cited item changes.

## Design decisions

- The ADR body is a record, so a stale claim is rewritten as historical phrasing with a marker from
  `tools/_docs_consistency_lib.py` rather than deleted (Plan `Design`).
- `docs/10_adr/adr_01_index.md` invariant evidence rows are not touched: they belong to the
  validation-gate issue.

## Alternatives considered

- Leaving the `Known Issue` line as written and marking it stale elsewhere: rejected, because
  `tools/check_adr_reference.py` compares this file's citations with the governance inventory, and the
  item is closed.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`

### Procedure
Replace the `SHARED-007` Known Issue citation with the closed state, reword the retired-memory-model claim
as historical, state the `session` `vec0` enablement as implemented, and remove the `rebuild_vec()` reference.

### Method
State only what is verified at HEAD, and keep each retired name inside a sentence that carries a historical
marker. Report the `check_adr_preservation.py` finding for the changed Known Issue line as an intended
content change for maintainer approval (`docs/00_governance/governance_01_documentation-policy.md:366`);
do not suppress it.

### Details
Lines to correct: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:379` (cites `SHARED-007`
as a Known Issue), `:375` (states the code still implements the dual memory model and the JSONL archive),
`:331` (states the `session` enablement condition is not implemented while `scripts/db/helper.py:137` loads
`vec0` for `rag` and `session`), `:78` (references `rebuild_vec()`, not defined under `scripts/`).

## Compatibility considerations

Read by `tools/check_adr_reference.py` and `tools/check_adr_structure.py`; cited by 21 files in `docs/`.
`check_adr_preservation.py` reports an ERROR for any change to the `Known Deviations` section text, so the
rewording of `:379` is a flagged change, not a silent one.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_structure.py`: no findings.
- `uv run python tools/check_adr_preservation.py docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`: the Known Issue line is recorded as an approved content change.
- `uv run pytest tests/tools/test_check_adr_reference.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

No documentation cites a closed governance item as open (AC-001), every statement in the file matches
`scripts/` at HEAD, and the retired-name line keeps a historical marker (AC-002).

## Out of Scope

The `docs/10_adr/adr_01_index.md` invariant evidence rows (`:226`, `:228`) owned by
`issues/20261127-085938_amem010_final-validation-gate.md`; the `AAL-011` approval record, which needs no Part 5 row (Plan A6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the `SHARED-007` citation with the closed state per Procedure | Pending | — | — | Plan step 2, frozen row 2; release unit "documentation symbol references" |
| 2 | Reword `:375` and `:331` as historical or implemented, and remove the `rebuild_vec()` reference at `:78` | Pending | — | — | Part of the release unit, so the compat-shims test is verified with rows 10-18 |
| 3 | Run the ADR checkers (`check_adr_reference`, `check_adr_structure`, `check_adr_preservation`) and `uv run python tools/run_validation_gates.py` | Pending | — | — | `rules/tool-gates.md` docs and ADR rows |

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
- **Requirement ID**: `REQ-001` (no documentation cites a closed governance item as open); `REQ-002` (retired-name statements are historical phrasing); `AC-001`, `AC-002`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
