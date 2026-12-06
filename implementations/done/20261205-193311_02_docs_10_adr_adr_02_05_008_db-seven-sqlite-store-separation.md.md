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

Step 3b corrections from Step 3a verification at HEAD:
- `:331` is accurate at HEAD and is not changed. Loading `vec0` for `session` unconditionally is the absence
  of the enablement condition, not its implementation, so the row keeps "(the Episodic Vector enablement
  condition for `session` is not implemented, SHARED-003)" and INV-08's `Not verified` scope. The procedure's
  earlier wording ("state the `session` vector enablement as implemented") is corrected.
- `:379` is deleted rather than rewritten as a closed-state sentence, per `docs/00_governance/governance_01_documentation-policy.md`
  Current-Specification-Only classification (`Remove` class) and `tools/check_known_deviation_sync.py` rule 1, which
  keep no resolved item in an active document. `SHARED-007` has no heading left in `governance_03` Part 1 (commit
  `510951768`), so the citation is a dangling reference. The failure contract is implemented in
  `scripts/agent/context_budget.py` (`REASON_IRREDUCIBLE_OVERFLOW` at `:107`, `FAIL_CLOSED_REASONS` at `:112`),
  and no still-applicable requirement is lost by removing the bullet.
- `:375` is reworded to the surviving sub-claim with the `historical` marker, and keeps the file's existing
  citation set so no DD attribution is added.
- `:78` loses the `rebuild_vec()` reference because `scripts/agent/services/rag_maintenance_service.py` defines
  `rebuild_fts()` (`:50`) and `prune_orphan_vectors()` (`:130`) and states at `:136` that the vector table cannot
  be rebuilt. Finding reported, not changed: the Recovery Policy Matrix at `:89` still lists the Vector Index as
  rebuildable from `chunks`, which contradicts `:136`.
- `:376` and `:380` (`SHARED-004`, `SHARED-009`) are stale at HEAD but are outside this frozen row's change; the
  maintainer decided to leave them and receive the report only.

## Compatibility considerations

Read by `tools/check_adr_reference.py` and `tools/check_adr_structure.py`; cited by 21 files in `docs/`.
`check_adr_preservation.py` reports an ERROR for any change to the `Known Deviations` section text, so the
rewording of `:379` is a flagged change, not a silent one.

Findings recorded at execution (intended content change for maintainer approval, not suppressed):
`check_adr_preservation.py` reports ERROR `section 'Known Deviations' text changed` for the `SHARED-003` reword
and the `SHARED-007` removal, and WARNING `section 'Decision' text changed` for the `rebuild_vec()` reference
removed from the `derived-data-rebuild` definition. Sentence-level mapping for the Decision WARNING: only the
`rebuild_vec()` symbol in that definition changed; its normative content (derived data is recreated from an
authoritative source, `rag.sqlite`-only per DD-20) and the normative keyword counts are unchanged.
`check_adr_reference.py`, `check_adr_structure.py`, and `check_known_deviation_sync.py` report no findings after
the change, and `check_compat_shims.py --check-doc-symbols` no longer reports `:78`.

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
| 1 | Replace the `SHARED-007` citation with the closed state per Procedure | Completed | 20261205-231147 | 20261205-231147 | Plan step 2, frozen row 2; release unit "documentation symbol references" SHARED-007 Known Issue bullet deleted, not rewritten, per governance_01 Current-Specification-Only Remove class and check_known_deviation_sync rule 1. SHARED-007 has no heading left in governance_03 Part 1 (commit 510951768) |
| 2 | Reword `:375` and `:331` as historical or implemented, and remove the `rebuild_vec()` reference at `:78` | Completed | 20261205-231147 | 20261205-231147 | Part of the release unit, so the compat-shims test is verified with rows 10-18 :375 reworded to the surviving sub-claim with the historical marker. :331 verified accurate at HEAD and left unchanged, so the procedure is corrected - helper.py:137 loads vec0 for session unconditionally, which is the absence of the enablement condition. :78 rebuild_vec reference removed. :376 and :380 left unchanged by maintainer decision, reported only |
| 3 | Run the ADR checkers (`check_adr_reference`, `check_adr_structure`, `check_adr_preservation`) and `uv run python tools/run_validation_gates.py` | Completed | 20261205-231147 | 20261205-231147 | `rules/tool-gates.md` docs and ADR rows check_adr_preservation ERROR on Known Deviations text and WARNING on Decision text reported as intended content change for maintainer approval, not suppressed. check_adr_reference, check_adr_structure, check_known_deviation_sync clean. tests/tools/test_check_adr_reference.py 15 passed. Gates pass |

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
