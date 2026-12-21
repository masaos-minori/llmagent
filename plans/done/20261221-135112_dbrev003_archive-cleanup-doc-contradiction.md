## Goal
- Make every archive-retention cadence claim in `docs/41_db/db_06`, `docs/41_db/db_07`, and the `scripts/db/maintenance.py` cadence table say one story: the two retention sweeps are operator-scheduled procedures with no in-repo caller, matching the recorded dbreview008 decision.

## Priority
Medium

## Scope
- **In-Scope**: `db_06` section 7 sentence and the "Note on retention"; `db_07` section 12 backstop sentence and section 9 sweep sentence; the two sweep rows of the `scripts/db/maintenance.py` module-docstring cadence table (docstring text only).
- **Out-of-Scope**: wiring the sweeps into the maintenance job framework or any scheduler/cron (rejected route, UNK-01); sweep implementations, their six config keys, the `*_corrupt_*` exclusion rule, and the never-delete-the-newest protection (landed, unchanged); the drill cadence tracked as UNK-01 of `db_07` section 12; production archive-directory growth measurement (the archive directory does not exist on this host).
- **Dependencies**: N/A: none (the landed dbreview008 "do NOT schedule at this stage" decision is the policy basis, not an ordering block; `docs/41_db/db_06` and `docs/41_db/db_07` are shared with sibling Plans of the same batch and grouped later by `tools/check_plan_target_overlaps.py`).

## Background
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md:58` (section 7) states `purge_archive_artifacts()` "runs on the same weekly schedule as `purge_corrupt_archives()`"; the same file's "Note on retention" `:82` states rotation archives "have no automatic cleanup — they accumulate indefinitely ... unless an operator or external job removes them". `scripts/db/maintenance.py:12-17` lists both sweeps as Weekly in the "Typical maintenance schedule" docstring. `db_07` `:168` promises "an orphan left by a crashed run is removed by the stale-work sweep of `purge_archive_artifacts()`" and `:204` says the drill JSON and quarantine classes are "both swept by `purge_archive_artifacts()`". A `scripts/ deploy config tools init.d` scan (re-run 2026-12-21) finds neither sweep called anywhere: only their definitions, `scripts/db/__init__.py` re-exports, and `tests/db/test_db_maintenance.py`. `plans/done/20261115-054021_dbreview008_artifact-retention-gaps.md` (work item WI-008-1, 2026-11-16) decided: add the six config keys, do NOT schedule the sweeps, no caller wired. Host re-measurement 2026-12-21: `crontab -l` — no crontab; `systemctl list-timers` — no matching timer; `/etc/cron.d` and `/etc/cron.daily` — standard system jobs only; the configured archive directory `/opt/llm/db/archive` (`config/agent.toml:24`) does not exist, so no rotation has run on this host.

## Problem
The contradiction is inside one domain: `db_06` section 7 promises a weekly sweep of rotation archives, drill JSONs, quarantine directories, and stale working files, while the same file's Note says rotation archives accumulate with no automatic cleanup. `_sweep_rotation_archives` (`scripts/db/artifact_retention.py:151-152`) globs exactly the names `rotation._archive_db_file` produces (excluding `*_corrupt_*`), so both statements describe the same files. An operator reading the runbook cannot tell whether cleanup happens; whichever way they resolve it, one document is wrong, and the `maintenance.py` cadence table reinforces the automation claim for functions nothing calls.

## Reason for Change
dbreview008 landed the sweeps with scheduling deliberately left operator-side; the docs landed a weekly-cadence claim in the same release that the Plan itself refused to wire. The residue to remove is the docs (and the docstring table) asserting an automation the owner decided against — not the absence of wiring.

## Implementation Intent
Docs-only route (recommended proposal, UNK-01): restate one consistent claim in all three texts. `db_06` section 7 replaces "runs on the same weekly schedule as" with an operator-scheduled framing (the sweeps are procedures an operator or external job invokes; a weekly cadence is the suggested operator cadence, not in-repo automation) and keeps exactly one claim about `rotate_all_dbs()`/`rotate_workflow_db()` archives consistent with the "Note on retention". `db_07` section 12 and section 9 state who runs the sweep (the operator-invoked `purge_archive_artifacts()` call, not an automatic job). `maintenance.py` cadence table marks the two sweep rows as operator-scheduled suggestions rather than weekly execution claims. No scheduler, cron entry, or job-framework wiring is added.

## Requirements
- `REQ-001`: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` section 7 and the "Note on retention" carry one non-contradicting claim: rotation-archive cleanup is operator-scheduled, with no automatic in-repo caller; exactly one claim about `rotate_all_dbs()`/`rotate_workflow_db()` archives remains in the file.
- `REQ-002`: The `scripts/db/maintenance.py` cadence table no longer claims Weekly execution for `purge_corrupt_archives()` or `purge_archive_artifacts()` without a real caller; the `vacuum_db` and `purge_old_sessions` rows (real invocation paths through the command layer) stay as they are.
- `REQ-003`: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` section 12's crashed-run backstop sentence and section 9's sweep sentence name the sweep's runner as the operator-invoked `purge_archive_artifacts()` procedure.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify: section 7 cadence sentence restated to operator-scheduled; "Note on retention" kept as the single archive-cleanup claim | Section 7 contradicts the file's own Note | REQ-001 | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` `:58` ("runs on the same weekly schedule as `purge_corrupt_archives()`") vs `:82` ("no automatic cleanup") (checked in Step 2) | N/A: prose claim verified by `tools/check_docs_consistency.py --domain db` | Verified |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify: section 12 and section 9 sentences name the sweep's runner | Both describe the sweeps as operative automation | REQ-003 | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` `:168` ("removed by the stale-work sweep of `purge_archive_artifacts()`") and `:204` ("both swept by `purge_archive_artifacts()`") (checked in Step 2) | N/A: prose claim verified by `tools/check_docs_consistency.py --domain db` | Verified |
| `scripts/db/maintenance.py` | Modify: module-docstring cadence table — the two sweep rows lose the Weekly automation claim (docstring text only, no code change) | The table claims weekly execution for functions no production path calls | REQ-002 | `scripts/db/maintenance.py` `:16-17` (Weekly rows); `rg` over `scripts/ deploy config tools init.d` finds callers only in definitions, `scripts/db/__init__.py` re-exports, and `tests/db/test_db_maintenance.py` (checked in Step 2) | `tests/db/test_db_maintenance.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/artifact_retention.py` | Sweep behavior and the `*_corrupt_*` exclusion glob must stay unchanged; the docs restate behavior, not code | REQ-001 |
| `scripts/agent/services/db_maintenance_service.py` | Confirms the production maintenance surface calls `checkpoint_wal`, `vacuum_db`, `purge_old_sessions`, `run_retention`, `recover_corruption` and neither sweep — the caller inventory the docs must match | REQ-002 |
| `plans/done/20261115-054021_dbreview008_artifact-retention-gaps.md` | WI-008-1 recorded decision ("do NOT schedule `purge_archive_artifacts()` weekly at this stage — no caller wired") that the docs must match | REQ-001, REQ-002 |

## Acceptance Criteria
- `AC-001` (REQ-001): a `rg` over `docs/41_db/db_06*.md` yields one consistent claim about rotation-archive cleanup; section 7 no longer promises in-repo weekly automation.
- `AC-002` (REQ-002): the `maintenance.py` cadence table either matches a real invocation path or carries no weekly-execution claim for an uncalled function; `tests/db/test_db_maintenance.py` stays green (it pins sweep behavior, not the docstring).
- `AC-003` (REQ-003): `db_07` section 12 and section 9 sentences name the runner of the sweep as operator-invoked; `tools/check_docs_consistency.py --domain db` and `tools/check_docs_structure.py` report no issues.

## Tests
- `T-001` (all REQs): `uv run python tools/check_docs_consistency.py --domain db` and `uv run python tools/check_docs_structure.py`. No behavior tests: the wiring route was not chosen, so no pytest target beyond keeping `tests/db/test_db_maintenance.py` green (docstring-only change).

## Documentation Impact
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` and `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` (`docs/00_index.md` records no task row mapping either file at HEAD, corrected at Step 3a 2026-12-21: the index's `41_db` task rows cover `db_01`, `db_04`, and `db_10` only, so the `docs/00_index.md` task-scope mapping does not apply to this change and the two files are changed on this Plan's own task scope): cadence claims restated to the operator-scheduled story. The `scripts/db/maintenance.py` module docstring is the code-side document of the same change. Driven by REQ-001, REQ-002, REQ-003.

## Assumptions
- The dbreview008 decision stands: scheduling stays operator-side until the owner chooses wiring; this Plan changes claims, not sweep behavior.
- `vacuum_db` and `purge_old_sessions` cadence rows keep their current framing because those functions have real invocation paths (command layer via `db_maintenance_service`); only the two sweep rows are reworded.
- Host measurements on 2026-12-21 (no user crontab, no matching timer, standard cron jobs only, archive directory absent) remain valid at implementation time; a deviation only affects UNK-01's evidence, not the docs fix.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Docs-only restatement versus wiring the sweeps as maintenance jobs is the Issue's Needs-confirmation decision. Recommended proposal: docs-only — dbreview008 explicitly refused scheduling, host re-measurement shows no external operator job and no accumulating archive directory, and the wiring route would require a scheduler plus write-gate-contract handling with no measured need | Whether the operator runs the sweeps out-of-band on the production host | Resolved this cycle with the recommended proposal per the owner's live instruction in the 2026-12-21 memo1 batch; if the owner later wires the sweeps, the cadence sentences are re-worded in that Plan, not retroactively here | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/db/maintenance.py` | Modify | Low: docstring text only, no executable line changes | N/A | N/A | not applicable (rsynced) |

## Design
- Path A classification: 3 target files; two docs files plus a docstring-only change in a `scripts/` Python file; no signature, behavior, or schema change. Recorded in Step 3.
- Validation quality baseline (Step 5): suite baseline recorded 2026-12-21: 20210 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7); the clean tree has no diff against master, so `diff-cover` measures no changed lines before implementation; this Plan's own diff has no executable changed lines (docstring-only), so `tools/run_validation_gates.py --full` skips `diff-cover` for it (`rules/toolchain.md` section 7 coverage rule).
- Consumer scan (`tools/scan_change_consumers.py --seed purge_archive_artifacts`): 1 candidate — `tests/db/test_db_maintenance.py` (7 recorded tests executing `scripts/db/artifact_retention.py`); no production consumer exists, which is the verified premise of the docs change.
- Predictable fallout check: module size — `scripts/db/maintenance.py` is 29581 B, under the 32768 B gate, not baselined. Skill size — N/A: no covered instruction file changes. Pinned counts — no test pins the cadence-table text (`rg` for cadence claims in `tests/` hits only unrelated ADR/reference-table tool tests). Tool inventory — N/A. Generated blocks — db_06 and db_07 are hand-written pages.
- Route decision (UNK-01): docs-only. The Issue's own instruction line says "Documentation-first fix unless the owner chooses wiring; do not add a scheduler or cron entry without that decision", and the 2026-12-21 host measurements (no cron, no timer, no archive directory) show no operational evidence that the wiring route is needed now.

## Implementation steps
1. **Phase 1: Docs restatement**
   - [ ] Rewrite `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` section 7's cadence sentence to the operator-scheduled framing and align it with the "Note on retention", keeping exactly one archive-cleanup claim (REQ-001; `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`)
   - [ ] Rewrite `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` section 12's backstop sentence and section 9's sweep sentence to name the operator-invoked sweep runner (REQ-003; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`)
2. **Phase 2: Docstring table**
   - [ ] Reword the two sweep rows of the `scripts/db/maintenance.py` "Typical maintenance schedule" docstring so no Weekly execution claim remains for uncalled functions; leave `vacuum_db` and `purge_old_sessions` rows unchanged (REQ-002; `scripts/db/maintenance.py`)
3. **Phase 3: Verification, deploy hand-off**
   - [ ] Run `tools/check_docs_consistency.py --domain db`, `tools/check_docs_structure.py`, and `uv run pytest tests/db/test_db_maintenance.py -q` (REQ-001, REQ-002, REQ-003; `tests/db/test_db_maintenance.py`)
   - [ ] Deploy hand-off per `skills/deploy/SKILL.md`: `scripts/` and `docs/` changed, so deploy after the change is committed and pushed; deploying is the user's decision (approval gate) (REQ-002; `scripts/db/maintenance.py`)

### Release units
N/A: no release unit — all changes are claim text with no behavior change; one phase group passes validation alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Consistency check | `uv run python tools/check_docs_consistency.py --domain db`; `rg` over the file for the single claim | One consistent cadence claim |
| `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | Consistency check | `uv run python tools/check_docs_structure.py` | No issues |
| `scripts/db/maintenance.py` | Behavior unchanged | `uv run pytest tests/db/test_db_maintenance.py -q`; `uv run python tools/check_module_size.py` | Green; size stays under gate |
| Whole change | Release gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: a future reader treats "operator-scheduled" as a mandate to build automation → **Mitigation**: the reworded sentences cite the dbreview008 decision record and state that scheduling is owner-side; the wiring route remains an owner decision, not an unimplemented TODO.
- **Risk**: rewording db_06/db_07 collides with dbrev004's Plan touching db_06 or db_07 → **Mitigation**: `tools/check_plan_target_overlaps.py --plan` ran at freeze; shared rows are grouped by `plan-to-implementation-procedure` frozen-row grouping.
- **Risk**: host state changes between planning and implementation (cron added, archive directory created) → **Mitigation**: re-run the two host measurements at implementation time before finalizing the wording; UNK-01 records the evidence date.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: db_06 and db_07 restatement | Completed | — | 20261222-071946 |  |
| 2 | Phase 2: maintenance.py cadence-table docstring | Completed | — | 20261222-071946 |  |
| 3 | Phase 3: verification, deploy hand-off | Completed | — | 20261222-071946 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded during planning | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-202023_01_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-202023_02_docs_41_db_db_07_api_and_operations-recovery-and-reference.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-202023_03_scripts_db_maintenance.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-055131_dbrev003_archive-cleanup-doc-contradiction.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-135112
- **Evidence revision**: c6320f48aa55e82ce527e69ca1f2461ca1ac8fdf
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`, `scripts/db/maintenance.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background; `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` `:58` vs `:82` | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 1 | AC-001 | N/A | Explicit in issue |
| REQ-003 | Background / Required Changes; `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` `:168`, `:204` | `docs/41_db/db_07_api_and_operations-recovery-and-reference.md` | 1 | AC-003 | N/A | Explicit in issue |
| REQ-002 | Required Changes; `scripts/db/maintenance.py` `:16-17` | `scripts/db/maintenance.py` | 2, 3 | AC-002 | `tests/db/test_db_maintenance.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-202023 -->
