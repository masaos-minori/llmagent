## Goal

Replace the stale module count in `SHARED-003`'s "Observed Implementation" statement - `scripts/agent/memory/` holds 19 `.py` modules - with the current count 17, leaving every other claim in the record unchanged (Plan `REQ-001`, `REQ-002`).

## Scope
**Release unit**: count correction in the record

- In scope: the token `19` inside the `SHARED-003` statement at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:169`.
- Out of this document: every other token of that statement, including the stale `vec0` claim and the `scripts/db/models.py:190` citation drift, which `REQ-003` requires reporting as observations, not fixing here; the record's status and resolution target.

## Assumptions

- `UNK-01` (non-blocking): the recorded decision is to keep a corrected number; replacing the count with a responsibility statement is an owner decision that would reopen the target row.
- `UNK-02` (non-blocking): the stale `vec0` half of the same statement and the `models.py` citation drift are reported to the owner for a separate finding (Plan's recommended option); nothing is changed by assumption in this document.
- Plan corrections made in Step 3a of this cycle: the Scope bullet was split and the UNK-02 first cell reworded, because the shared bullet read as a claim that the `vec0` symbol sits at `scripts/db/models.py:190`; the drift facts themselves are unchanged. `tools/check_plan_citations.py --drift` now reports 0 `absent`.
- No count-moving dependency: no procedure in this batch adds or removes a file under `scripts/agent/memory/` (memrev011-016 change content, not file sets), so the count at the landing commit is 17 as verified 2026-12-20 (`ls scripts/agent/memory/*.py | wc -l`).

## Design decisions

- Count the `.py` files in the directory at the landing commit rather than copying the Plan's number into the record: `AC-1` ties the record to "the commit the change lands in", and the implementation procedure's Validation step 1 re-runs the count after all sibling procedures in the batch are applied.
- The record's other citations (`scripts/db/models.py:190`, `scripts/db/helper.py:137`) stay byte-identical even though they drifted: the Plan's second Analysis bullet records the drift (fields at `scripts/db/models.py:216`; the unconditional default at `scripts/db/helper.py:153`, enablement implemented at `:167-170`) as an observation for the owner, and editing them here would change claims outside the frozen row.

## Alternatives considered

- Correct the count and the drifted citations in one pass; rejected per `REQ-002`/`REQ-003` and the Issue's scope: verification findings outside the count must be reported, not absorbed, and the record must not be changed by assumption.
- Delete the count from the record (`UNK-01` alternative); rejected for this Plan: keeping a correct number is the recommended option; deletion needs an owner decision.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
1. Verify the count first: `ls scripts/agent/memory/*.py | wc -l` at the landing commit (currently 17).
2. In the `SHARED-003` "Observed Implementation" statement (`:169`), replace `scripts/agent/memory/ holds 19 `.py` modules` with `scripts/agent/memory/ holds 17 `.py` modules`, changing only that token.
3. Verify the surrounding claims against the directory, config, and code before staging (step 4 lists the greps) and record the verification report for the owner (`REQ-003`, `AC-3`).
4. Verification greps run at the landing commit, all expecting zero matches unless noted: retired file names (`jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`, `rebuild_ops.py`, `count_ops.py`) absent from `scripts/agent/memory/` (verified 2026-12-20: 0 matches); historical config keys (`memory_jsonl_dir`, `memory_retention_days`, `memory_max_pinned`) absent from `config/agent.toml` (verified 2026-12-20: 0); `delete_memories_before` and `prune_old_memories` absent from `scripts/db/` (verified 2026-12-20: 0); `/memory` absent from `_COMMANDS` in `scripts/agent/commands/command_defs_list.py` (verified 2026-12-20: 0).

### Method
Single-token documentation edit inside one long line; the diff touches one character pair (`19` to `17`). The verification report (Method output of step 4 plus the observations below) goes to the owner in the implementation report; it changes nothing in the record.

### Details
Observations the report must carry (`AC-3`), verified 2026-12-20:
- The `vec0` half of the statement is stale: the record cites `scripts/db/helper.py:137` for an unconditional `vec0` load for `rag` and `session`; at HEAD the unconditional default is at `:153`, `:137` is inside the explicit-path branch, and the enablement condition the record calls unimplemented is implemented at `:167-170` (`session` with `session_vector_enabled` false sets `_default_load_vec` to `False`, comment citing ADR-008 Decision Details 9 and 24), covered by `tests/db/test_session_vector_mode.py`.
- Citation drift: the record's `scripts/db/models.py:190` fields are at `scripts/db/models.py:216` (`memories`) with `orphaned_memory_link_count` beside them; `scripts/db/session_consistency.py:10` and the defaults at `:241` match.
- The memory-module count in the record changes from 19 to 17; the six retired file names remain absent.

## Compatibility considerations

- `tests/tools/test_removed_memory_surface_scan.py` (the row's Related Test) reads scan roots `scripts`, `config`, `deploy`, `tools` and never the governance file; it stays green unchanged (`AC-4`), which the Validation step confirms.
- The governance record is read by `tools/check_docs_consistency.py` only for named claims it tracks; this record's `SHARED-003` entry is prose history and the docs quality gate checks formatting (`rules/coding.md` docs conventions), which a digit change cannot break.

## Security considerations

- N/A: a count token in a historical record.

## Rollback considerations

- N/A: single-token revert of one commit; no other artifact references the count.

## Validation plan

1. `ls scripts/agent/memory/*.py | wc -l` equals the number now written in the record (17 at this cycle)
2. `uv run python tools/check_docs_quality.py` reports no finding for `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
3. `uv run pytest tests/tools/test_removed_memory_surface_scan.py -q` (green unchanged)
4. `uv run python tools/run_validation_gates.py` after staging the path (`AC-4`)
5. The verification greps of Implementation step 4 and the two observations of Details are included in the implementation report (`AC-3`)

## Completion criteria

- The `SHARED-003` statement's module count equals the directory's `.py` count at the landing commit (`AC-1`); the diff is only that token and the record stays open with its resolution target intact (`AC-2`); the implementation report lists the confirmed claims and the two observations for the owner (`AC-3`); the docs gates and the scan test pass (`AC-4`).

## Out of Scope

- The `vec0` enablement condition and the stale `vec0` claim in the same statement (separate finding, `UNK-02`); the `scripts/db/models.py:190` and `scripts/db/helper.py:137` citation drifts; the record's status, severity, area, type, target, resolution target, and open question; any change to `scripts/db/helper.py`; the memory package's compatibility findings and `ADR-019` candidate status.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details, with the step 4 verification greps | Completed | 20261220-185438 | 20261220-185517 | Count at the landing commit single-token 19->17 at :169; count at landing commit 17; step 4 greps all 0 matches (retired file names, historical config keys, delete_memories_before/prune_old_memories, /memory command); observations verified for the AC-3 report |
| 2 | Run the validation sequence (`rules/toolchain.md`) and file the observations report (`AC-3`) | Completed | — | 20261220-185517 | check_docs_quality: no governance_03 finding; test_removed_memory_surface_scan 6 passed; gates exit 0; diff 1+/1- single token (AC-2). AC-3 report delivered in the implementation report; vec0 and models.py:190 drifts left as observations (Out of Scope) |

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
- **Requirement ID**: `REQ-001` (count at the landing commit), `REQ-002` (no other claim changes), `REQ-003` (surrounding claims verified, findings reported)
- **Source issue**: `issues/20261220-114225_memrev017_shared003-stale-module-count.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-125413_memrev017_shared003-stale-module-count.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-170705
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
