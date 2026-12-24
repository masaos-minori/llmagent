## Goal
- Remove the per-store attribute count from five documents and the dangling work-item references and the stray placeholder from `db_03` and `db_07`.

## Priority
Medium

## Scope
- **In-Scope**: One phrase in each of `deployment_01`, `db_01`, `db_06`, `db_07`, plus three sentences in `db_03` and `db_07`.
- **Out-of-Scope**: Code comments with `UNK-` ids, the drill cadence decision, the retention thresholds, and `db_08` itself.
- **Dependencies**: N/A: none.


## Background
- `docs/90_deployment/deployment_01_deployment.md` line 327 says `the SQLite-store inventory and its five per-store attributes are maintained by active databases`. `docs/41_db/db_08_active_databases.md` line 23 lists six: Owner, Config source, Schema authority, Connection owner, Lifecycle, and recovery classification, and `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` line 24, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` line 50, and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 85 say six (Explicit in code of the docs: `rg -n "per-store attributes" docs`). The count is written in five documents; only `docs/41_db/db_08_active_databases.md` owns it.
- `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` line 123 ends a bullet with `(Plan UNK-04)`; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 201 (the `rpo_seconds` row) and line 206 cite `UNK-01`. No document defines `UNK-01` or `UNK-04` (`rg -n "UNK-0[14]" docs --glob '!docs/10_adr/**'` finds only these three uses, and `docs/00_governance/` has no definition); they are ids of a past work-item table, not durable references.
- `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` line 206 ends with the text `{defer the drill cadence until UNK-01}`, a leftover template placeholder in the published paragraph.
- Review scope: `docs/24_eventbus/`, `docs/40_shared/`, `docs/41_db/`. Mechanical checks were clean (`check_docs_structure.py`, `check_docs_consistency.py --domain eventbus|shared|db`, `check_docs_content_policy.py`); cited paths and anchors resolve; EventBus routes and table columns match code (ad hoc scripts of this review, Derived). The EventBus and shared documents were not compared with code line by line beyond names and structure.
- Adversarial verification (2026-12-24, issue-to-plan): findings confirmed, with two corrections. (1) The attribute count is ambiguous, not simply wrong: each store section in `db_08` carries Owner, Config source, Schema authority, Connection owner, and Lifecycle (five), plus Role and Status (the two classification axes) and store-specific lines, while `db_08` line 23 counts six by adding the recovery classification. A corrected number would stay fragile, which supports removing the number. (2) `db_07` line 201 (the `rpo_seconds` row) cites `UNK-05`, not `UNK-01`; the dangling ids are `UNK-04` (`db_03`), `UNK-05` and `UNK-01` (`db_07`). Code comments use the same id style (`deploy/init_db.sh` line 228, `scripts/eventbus/health_route.py` line 234, `config/agent.toml` line 168); they are not documents and stay out of this issue.
- No document or `governance_03` entry records an owner decision on the drill cadence (`deploy/init_db.sh` line 228 says the cadence is undecided), so the statement `remains an owner decision` is still true and only the id is dangling.

## Problem
A numeric fact has two values in the repository, three statements cite ids that cannot be resolved, and one paragraph shows an unfinished placeholder.

## Reason for Change
Medium: the count error is a real inconsistency between a deployment chapter and its owner, and the cause (the count is repeated in five places) will recur; the other items are cosmetic.

## Implementation Intent
Write `its per-store attributes` without a number in the four documents that state one and in `deployment_01`; replace `(Plan UNK-04)`, `tracked under UNK-01`, `(see UNK-05)` by plain statements; delete the `{defer the drill cadence until UNK-01}` placeholder. The adversarial check showed the count is ambiguous (five section lines, six with the recovery classification), so deleting the number is preferred to correcting it. No Decision text changes.

## Requirements
- `REQ-001`: no document states a per-store attribute count, and `db_03` and `db_07` contain no `UNK-` id or `{defer` placeholder.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/90_deployment/deployment_01_deployment.md` | Modify line 327 by removing the number of attributes. | It says five where `db_08` and three others say six. | `REQ-001`, `AC-1` | Line 327; the five-versus-six comparison (checked in Step 3) | N/A: documentation | Verified |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify line 24 by removing the number of attributes. | The count is repeated outside its owner. | `REQ-001`, `AC-1` | Line 24 (checked in Step 3) | N/A: documentation | Verified |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify line 50 by removing the number of attributes. | Same reason. | `REQ-001`, `AC-1` | Line 50 (checked in Step 3) | N/A: documentation | Verified |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify line 85 (count), line 201 (`UNK-05`), and line 206 (`UNK-01` and the placeholder). | The ids are undefined and the placeholder is unfinished text. | `REQ-001`, `AC-1` | Lines 85, 201, 206 (checked in Step 3) | N/A: documentation | Verified |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify line 123 by removing `(Plan UNK-04)`. | The id is undefined. | `REQ-001`, `AC-1` | Line 123 (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/41_db/db_08_active_databases.md` | Owner of the attribute list at line 23. | `REQ-001` |
| `deploy/init_db.sh` | Line 228 states that the drill cadence is undecided; evidence that the owner decision is still open. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n "per-store attributes" docs` shows no number; `rg -n "UNK-0[0-9]|\{defer" docs/41_db` returns nothing; `uv run python tools/check_docs_structure.py "docs/41_db/*.md"`, `uv run python tools/check_docs_consistency.py --domain db`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: documentation checks only.

## Documentation Impact
- Five documents (`REQ-001`).

## Assumptions
- The drill cadence is still undecided (no entry in `governance_03`; `deploy/init_db.sh` line 228 says so), so only the id wording changes.
- The assumed-failure event behind `UNK-05` is documented somewhere in `db_07` or is an operator choice; the implementer reads `db_07` before writing the replacement (Step 3).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Which `db_07` section documents the assumed-failure event. | Not read in detail at plan time. | Read `db_07` in Step 1; if none does, state that the operator chooses the event at drill time. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low | N/A | N/A | none |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify | Low | N/A | N/A | none |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Low | N/A | N/A | none |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify | Low | N/A | N/A | none |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: delete the number. Rejected: correcting it to six (the count depends on how the classification axes are counted).
- Path A: five documentation files (checked in Step 3).
- Consumer scan: no test reads these sentences.

## Implementation steps
1. **Phase 1: Text**
   - [ ] Update the attribute count in `deployment_01` (`REQ-001`; `docs/90_deployment/deployment_01_deployment.md`).
   - [ ] Update the attribute count in `db_01` (`REQ-001`; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`).
   - [ ] Update the attribute count in `db_06` (`REQ-001`; `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`).
   - [ ] Update the count, the ids, and the placeholder in `db_07` (`REQ-001`; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`).
   - [ ] Update the id in `db_03` (`REQ-001`; `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`).
2. **Phase 2: Verification**
   - [ ] Run the checks in Validation plan and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the edited documents | Documentation checks | `uv run python tools/check_docs_structure.py "docs/41_db/*.md"`, `uv run python tools/check_docs_consistency.py --domain db` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the replacement for `UNK-05` claims a documented event that does not exist → **Mitigation**: the implementer reads `db_07` first and uses the operator-choice wording if no section exists.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the five documents | Completed | — | 20261224-140235 |  |
| 2 | Verify | Completed | — | — | gates 18 Pass, full suite no new failure |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-140225_01_docs_90_deployment_deployment_01_deployment.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-140225_02_docs_41_db_db_01_architecture_and_schema-overview-and-config.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-140225_03_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-140225_04_docs_41_db_db_07_api_and_operations-recovery-and-reference.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-140225_05_docs_41_db_db_03_architecture_and_schema-migration-and-scaling.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-134341_dbdoc001_db-docs-count-refs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-134741
- **Evidence revision**: 2fc9bff331e0dbc2c699a908e084aa5f91771b7d
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/90_deployment/deployment_01_deployment.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 1, 2 | AC-1 | N/A: documentation only | Verified |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-140225 -->
