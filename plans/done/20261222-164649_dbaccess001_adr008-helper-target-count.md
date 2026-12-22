## Goal
- Correct the first `## Implementation Notes` bullet of ADR-008 so it names exactly the three `SQLiteHelper` targets (`rag`, `session`, `workflow`) and states that `eventbus.sqlite` is opened by the Event Bus service, matching `scripts/db/helper.py` and `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`.

## Priority
Medium

## Scope
- **In-Scope**: Rewrite the first `## Implementation Notes` bullet of ADR-008 (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:369`): name exactly the three helper targets, state that `eventbus.sqlite` is opened by the Event Bus service's own connection and is not a `SQLiteHelper` target, and keep the sqlite-vec default-load statement consistent with `scripts/db/helper.py` and INV-08.
- **Out-of-Scope**: Any other ADR-008 text, including the second `## Implementation Notes` bullet (`:370`) and the SHARED-003 wording in the INV-08 Verification table row (`:332`); `scripts/db/helper.py` and any code change; the per-store connection-owner convention (companion issue, see Risks).
- **Dependencies**: Related to the companion issue `dbaccess002`, which cites the helper target set; no ordering requirement, this Plan landing first is preferred. `N/A: no plan-to-plan ordering dependency.`
  - No `Depends on` bullet: this Plan does not have to wait for the companion issue; the preferred order is sequencing only and is recorded here by id, not by path.

## Background
- ADR-008 `## Implementation Notes`, first bullet (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:369`) states `SQLiteHelper` resolves one of four targets including `eventbus`.
- `scripts/db/helper.py` `DbTarget` declares only `RAG` (`:62`), `SESSION` (`:63`), `WORKFLOW` (`:64`); the constructor raises `ValueError` ("target must be 'rag', 'session', or 'workflow'") for any other string (`scripts/db/helper.py:149-150`, checked in Step 2).
- `docs/41_db/db_01_architecture_and_schema-overview-and-config.md:50` already states the current behavior: the Event Bus service owns `eventbus.sqlite` through `open_db()` in `scripts/eventbus/db_conn.py` and `SQLiteHelper` does not serve it (checked in Step 2).
- Found while surveying SQLite access conventions under `scripts/` (session of 2026-12-22).

## Problem
The ADR names `eventbus` as a `SQLiteHelper` target; a reader who follows the ADR can expect `SQLiteHelper("eventbus")` to work, while the constructor raises `ValueError` (`scripts/db/helper.py:149-150`). The ADR and `db_01` disagree on the same fact (`:369` vs `docs/41_db/db_01_architecture_and_schema-overview-and-config.md:50`).

## Reason for Change
The ADR is the first document a reader consults for store ownership. The companion issue `dbaccess002` cites the helper's target set, so the ADR must state it correctly first. Nothing else makes this time-sensitive.

## Implementation Intent
- Edit only the first `## Implementation Notes` bullet of ADR-008 (`:369`).
- State the three helper targets and that `eventbus.sqlite` is opened by the Event Bus service, not by `SQLiteHelper`, consistent with `db_01` section 4 (`docs/41_db/db_01_architecture_and_schema-overview-and-config.md:50`).
- Keep the sqlite-vec part of the sentence consistent with `scripts/db/helper.py:153` (default load only for `rag` and `session`) and with INV-08 (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:273`); `eventbus` stays in the never-loaded statement only as far as INV-08 needs it, justified by `scripts/eventbus/db_conn.py::open_db` loading no extension (checked in Step 2).
- This is a wording/evidence correction under the ADR Change Protocol (`docs/00_governance/governance_01_documentation-policy.md:362`): the decision does not change, so approval is not reopened and no new `## Approval Record` bullet is written.

## Requirements
- `REQ-001`: The rewritten bullet names exactly the three `SQLiteHelper` targets (`rag`, `session`, `workflow`).
- `REQ-002`: The rewritten bullet states that `eventbus.sqlite` is opened by the Event Bus service's own connection and is not a `SQLiteHelper` target.
- `REQ-003`: The sqlite-vec default-load statement in the bullet still matches `scripts/db/helper.py` (`rag` and `session` only) and stays consistent with INV-08.

## Implementation Target Files
**Freeze status**: Frozen.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify the first `## Implementation Notes` bullet | The bullet states a four-target set that contradicts the code; it must name exactly the three helper targets and state the Event Bus ownership fact | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:369` (the four-target bullet); `scripts/db/helper.py:59-64` (`DbTarget`), `:149-150` (`ValueError`), `:153` (default vec load `rag`/`session`); `docs/41_db/db_01_architecture_and_schema-overview-and-config.md:50`; `scripts/eventbus/db_conn.py:83` (`open_db`, no vec) (checked in Step 2) | N/A: documentation-only change; validation by the documentation gates (Validation plan row 1) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/helper.py` | The fact to state must be verified against the code at the time of the edit; stop and report if the code has changed (Issue AI Implementation Instruction) | REQ-001, REQ-003 |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Section 4 (`:50`) is the already-correct wording the rewritten bullet must be consistent with | REQ-002 |
| `scripts/eventbus/db_conn.py` | `open_db()` (`:83`) is the evidence for the Event Bus ownership statement and for INV-08's never-load rule on `eventbus` | REQ-002, REQ-003 |
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Change Protocol (`:362`): a wording/evidence edit does not reopen approval; governs what must not change | REQ-001, REQ-002, REQ-003 |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` `### Approval Record`, Decision, Invariant, Verification | Must stay unchanged; read to confirm no other sentence states or implies helper-served `eventbus` (AC-2) | REQ-001, REQ-002; AC-2 |

## Acceptance Criteria
- AC-1 (REQ-001): The ADR-008 `## Implementation Notes` bullet names exactly `rag`, `session`, and `workflow` as `SQLiteHelper` targets.
- AC-2 (REQ-002): No sentence in ADR-008 states or implies that `SQLiteHelper` serves `eventbus.sqlite`.
- AC-3 (REQ-003): The sqlite-vec default-load statement in the bullet still matches `scripts/db/helper.py` (`rag` and `session` only).
- AC-4 (REQ-001, REQ-002, REQ-003): `uv run python tools/run_validation_gates.py` passes for the changed file.

## Tests
- Not required: documentation-only change (Explicit in issue).
- Gate coverage for REQ-001 to REQ-003: the documentation gates selected by `uv run python tools/run_validation_gates.py` for the changed file, including the ADR structure check (`tools/check_adr_structure.py`) and the ADR reference check (`tools/check_adr_reference.py`).

## Documentation Impact
- Yes. The target doc is ADR-008 itself, the `## Implementation Notes` section (via `docs/00_index.md` "Document References by Task", ADR Index row). The fact to correct is the boundary of `SQLiteHelper` (which stores it serves). `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` section 4 is already correct and needs no change.

## Assumptions
- The rewrite keeps INV-08 accurate: `eventbus` is never loaded with sqlite-vec because the Event Bus's own `open_db()` connection loads no extension (`scripts/eventbus/db_conn.py:83`, no `vec` reference in the file), not because `SQLiteHelper` serves it (checked in Step 2).
- The edit qualifies as a wording/evidence correction under the ADR Change Protocol, not a decision change, so no approval record is needed (`docs/00_governance/governance_01_documentation-policy.md:362`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False unless stated) |
|---|---|---|---|---|
| UNK-01 | Companion issue `dbaccess002` (the per-store connection-owner convention) is still open in `issues/` and cites the helper target set corrected by this Plan | None: the fact itself is verified against `scripts/db/helper.py` | Not blocking for this Plan: the Issue states no ordering requirement, preferred order is this Plan first; the companion resolves against the corrected ADR after this change lands | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |

## Design
- Single-sentence wording change inside one bullet; no architecture decision. The bullet's structure is preserved (targets, then vec default-load, then load_vec override) so the ADR structure check stays consistent. The INV-08 verification row (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:332`) already matches the code. The Event Bus ownership clause is added inside the same bullet per the Implementation Intent.
- Path A collapse: no architecture, dependency-graph, historical, or operational analyses were run; Path A sizing check passes (1 target row).

## Implementation steps
1. **Phase 1: Wording correction**
   - [ ] Rewrite the first `## Implementation Notes` bullet (`:369`) of `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`: name exactly the three helper targets, add the Event Bus ownership statement, keep the vec statement consistent with `scripts/db/helper.py` and INV-08 (REQ-001, REQ-002, REQ-003). Verify the target set against `scripts/db/helper.py` at the time of the edit; stop and report if the code has changed. Do not edit Approval Record, Decision, Invariant, or Verification text; do not touch other files.
2. **Phase 2: Verification**
   - [ ] Run `uv run python tools/run_validation_gates.py` for the changed file (REQ-001, REQ-002, REQ-003; AC-4). N/A: no deploy step — no `scripts/` or `config/` change; the ADR is rsynced by deploy.sh.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Documentation gates for the changed file (static checks; no unit tests required) | `uv run python tools/run_validation_gates.py` | Pass for the changed file, including `tools/check_adr_structure.py` and `tools/check_adr_reference.py` |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Manual wording check against AC-1, AC-2, AC-3 at the time of the edit | Read the rewritten bullet; compare with `scripts/db/helper.py:59-64`, `:149-150`, `:153` | Bullet names exactly `rag`, `session`, `workflow`; no helper-serves-eventbus statement; vec statement matches the code |

## Risks
- **Risk**: The second `## Implementation Notes` bullet (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:370`) states that `recover_corruption()` rejects `workflow` and `eventbus` with `no_recovery_allowed`, but `scripts/db/recovery.py:563-568` returns `no_recovery_allowed` only for `workflow`; `eventbus` reaches `unsupported_target` (`scripts/db/recovery.py:556`) because `DbConfig` has no `eventbus` path key, and the function's docstring (`scripts/db/recovery.py:533`) lists only `rag`/`session`/`workflow`. The bullet is stale. → **Mitigation**: Out of scope for this Plan per the Issue's Out-of-Scope; file it as a separate issue. This Plan must not create a new contradiction between the two bullets: the rewritten first bullet must not state anything the second bullet then contradicts.
- **Risk**: The corrected ADR and the companion issue `dbaccess002` share the helper-target fact; if the companion lands first with the old ADR citation, its citation would have to be re-verified. → **Mitigation**: No ordering requirement is enforced; the preferred order (this Plan first) is recorded in Scope. The companion's citations are verified against `scripts/db/helper.py`, not against ADR prose, so a stale ADR citation is a wording risk only.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the first `## Implementation Notes` bullet of `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Completed | — | 20261222-215819 |  |
| 2 | Verification: documentation gates for the changed file | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blockers identified | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-175253_01_docs_10_adr_adr_02_05_008_db-seven-sqlite-store-separation.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261222-092911_dbaccess001_adr008-helper-target-count.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-164649
- **Evidence revision**: becd373bf5795aab8d1b3f910dd41fdf5da2b7d8
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes item 1; Problem; Background (`scripts/db/helper.py:59-64`, `:149-150`) | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 1 | AC-1 | Validation plan row 2 (manual wording check), row 1 (documentation gates) | Confirmed by repository evidence |
| REQ-002 | Required Changes item 2; Implementation Intent; Background (`docs/41_db/db_01_architecture_and_schema-overview-and-config.md:50`, `scripts/eventbus/db_conn.py:83`) | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 1 | AC-2 | Validation plan row 2 (manual wording check), row 1 (documentation gates) | Confirmed by repository evidence |
| REQ-003 | Implementation Intent; AC-3; evidence `scripts/db/helper.py:153` and `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:273` (INV-08) | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 1 | AC-3 | Validation plan row 2 (manual wording check), row 1 (documentation gates) | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-175253 -->
