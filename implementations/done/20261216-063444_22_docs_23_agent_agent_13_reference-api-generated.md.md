## Goal

- Regenerate the generated API index so the SchemaMissingError row moves from the agent.session section (currently `:153`) to the new module's section and SessionStoreRepository gains a row (REQ-007).

## Scope

**Release unit**: owner-level tests, docs, gates

## Assumptions

- Verified at HEAD 146f02001 (266 lines): the SchemaMissingError row is `:153` (the Plan's evidence `:154` drifted when the SessionTarget row moved out of the section); the index is tool-generated from registry/manifests/agent_api.yaml - never hand-edited.
- tools/generate_reference_table.py --manifests re-renders the guarded docs from the manifests; the new public class enters the manifest only after commit 1 exists, so the regeneration runs in phase 6 after the code commit.
- Commit order is the Plan's Release units: commit 1 combines phases 2-4 (new owner module, facade delegation, production import repoints, and all 26 test patch-target repoints) because an un-repointed site is an immediate AttributeError at patch time; commit 2 (phase 5) adds the owner-level test file; commit 3 (phase 6) is the docs pair. Phase 1 is baseline capture plus the patch census, phase 7 the gate run.
- Verified at HEAD 146f02001: grep reports 28 mentions (25 patch lines across 14 files, the 2 sites in the tests/agent/test_regression_diagnostic_persist.py tests that sessrev001 deletes, and the docstring mention at tests/agent/test_orchestrator.py:3985); after sessrev001 the census is the 26 sites the Plan lists; the drifted anchors were fixed during revalidation - scripts/agent/repl_input_loop.py import at :27 and catch at :106 (replrev drift commits 64c51e0b8 and 564b1f228), the test_repl.py SchemaMissingError import at :1244, TestSetTitleContract at :1712-1729, and the SchemaMissingError row of agent_13 at :153; the session.py anchors (:10, :15, :31-36, :52-56, :278-313, :335-359, :361-383, :400-417) match HEAD unchanged.

## Design decisions

- Tool regeneration, not manual edit (AC-7): run --manifests, then --check must be clean; whatever the tool renders is reported (UNK-02 covers agent_14: it covers subpackages and is expected unaffected - report the check outcome either way).

## Alternatives considered

- Hand-edit the generated file: rejected - the docs gate re-checks generated content.
- Skip regeneration and rely on --check: rejected - the new public class is a manifest-level entry and --check would fail on drift.

## Implementation

### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure

1. In commit 3 (Plan phase 6): run `uv run python tools/generate_reference_table.py --manifests`, then `uv run python tools/generate_reference_table.py --check` and `uv run python tools/check_docs_quality.py`; commit the regenerated file with the docs pair.

### Method

- One tool regeneration; the diff is whole-file rows only.

### Details

- Expected diff: SchemaMissingError leaves the agent.session section, a scripts/agent/session_store_repo.py section appears with the new class row; agent_14 is reported as affected or not (UNK-02).

## Compatibility considerations

- sessrev009 regenerated this file in its own gate step (its phase 6); each regeneration is a whole-file tool run inside its Plan's gate pass, and 003's --check pins the final content (Plan Risks mitigation 4).

## Security considerations

- Documentation only.

## Rollback considerations

- Commit 3 reverts alone; regeneration can be re-run.

## Validation plan

- agent_13 shows SchemaMissingError under the new module and a SessionStoreRepository row (AC-7).
- `uv run python tools/generate_reference_table.py --check`: clean after regeneration (AC-7).

## Completion criteria

- The generated index names the new owner and the moved error class (REQ-007; AC-7).

## Out of Scope

- agent_09_01 (sibling procedure) and agent_14 beyond the UNK-02 report.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the reference index in commit 3 | Completed | — | 2026-12-17 | REQ-007; commit 3; Plan step 6; Gated: plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md phase 6 - its regeneration of this file lands first |
| 2 | Run --check and the docs quality gate; report UNK-02 | Completed | — | 2026-12-17 | AC-7 |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/20261214-111827_sessrev003_extract-sessions-table-sql.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-185245_sessrev003_extract-sessions-table-sql.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-063444
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
## Execution Result (2026-12-17)
- Adversarial verification at HEAD 3aafab2ae: the `agent_13:153` `SchemaMissingError` row and the `registry/manifests/agent_api.yaml:1710-1715` `scripts/agent/session.py` entry confirmed; regeneration is the only edit (the tool writes both the manifest and the doc).
- Executed in commit 205c44643: `generate_reference_table.py --manifests` rewrote `registry/manifests/agent_api.yaml` and regenerated the doc - `SchemaMissingError` left the `agent.session` section and the new `scripts/agent/session_store_repo.py` section carries it plus the `SessionStoreRepository` row (`agent_13:159-160`). UNK-02 outcome: `agent_14` is unaffected - no `session_store_repo` rows in it and it stayed absent from the commit diff.
- Gates in the commit: `generate_reference_table.py --check` "No drift found" after regeneration (also green in the full-gates reference-drift step). Full gates Pass at base 580f9ceaea4affbd22a08ecaebafec0724216df6 (bandit/pytest/diff-cover/pre-commit/reference-drift/cited-adr-tests/diff-review); tests/agent 5779 = baseline 5771 + 8 new owner tests (AC-8).
