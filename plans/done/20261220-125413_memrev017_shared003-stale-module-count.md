## Goal
- Correct the module count in the `SHARED-003` evidence statement of `docs/00_governance/governance_03_issue-and-uncertainty-management.md` to the value at the landing commit, leaving every other claim in the record unchanged.

## Priority
Low

## Scope
- **In-Scope**: one factual correction inside `SHARED-003`'s "Observed Implementation" statement: the `scripts/agent/memory/` module count, 19 replaced by the current count.
- **Out-of-Scope**: the record's status, severity, area, type, target, resolution target, and open question; the `vec0` enablement condition itself; the stale `vec0` evidence claim found during verification, reported as an observation for a separate finding.
- **Out-of-Scope, citations**: citation line numbers in the same statement, including the `scripts/db/models.py:190` citation drift (fields currently at `scripts/db/models.py:216`); the memory package's compatibility findings and its `ADR-019` candidate status; any change to `scripts/db/helper.py`.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) governs the package's merge policy; this Plan requests no merge. No ordering dependency on another Plan: the count reflects the directory, which no plan in this batch changes at the file level. N/A.

## Background
- `SHARED-003`'s "Observed Implementation" states "`scripts/agent/memory/` holds 19 `.py` modules" (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:169`) (checked in Step 2).
- At HEAD `7a1e0d968` the directory holds 17 `.py` modules: `__init__.py` plus 16 sub-modules. The Issue's count at HEAD `65db5dd16` matches the current HEAD; the number has not changed since the Issue was filed, and the stale value is the record's own (checked in Step 2).
- The rest of the statement was verified before editing, as the Issue requires (checked in Step 2/3):
  - None of `jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`, `rebuild_ops.py`, `count_ops.py` is present in the package. Confirmed.
  - `config/agent.toml` defines none of `memory_jsonl_dir`, `memory_retention_days`, `memory_max_pinned`. Confirmed.
  - `/memory` is not in `_COMMANDS` (`scripts/agent/commands/command_defs_list.py`, `_COMMANDS` starts at `:30`, no `/memory` entry), and no memory command module is in `scripts/agent/commands/`. Confirmed.
  - `scripts/db/schema_sql.py` declares no memory table; the session group matches the names the record lists. Confirmed.
  - `scripts/db/` defines neither `delete_memories_before` nor `prune_old_memories`. Confirmed.
- Correction to the Issue's claim that every other claim in the statement is current: the `vec0` half of the same statement is stale at HEAD `7a1e0d968`. The record cites `scripts/db/helper.py:137` and states the default `vec0` load is set unconditionally for `rag` and `session`; at HEAD the unconditional default is set at `:153` and the enablement condition the record says is unimplemented is implemented at `:167-170`: for `session` with `DbConfig.session_vector_enabled` false, `_default_load_vec` is set to `False`, with the comment citing ADR-008 Decision Details 9 and 24. `:137` is inside the explicit-path branch (`self._db_path = db_path`), not the assignment line. The record must not be changed by assumption, so this Plan changes only the count and reports the stale claim to the owner as an observation; the record's open question and resolution target stay as recorded (INV-20 to INV-22 verification), with `tests/db/test_session_vector_mode.py` covering the switch behavior.
- Second citation drift in the same statement, reported not changed: the record cites `scripts/db/models.py:190` for the historical `memories` and `memory_links` defaults; the fields are at `scripts/db/models.py:216` at HEAD. The claim itself is correct; only the line number drifted. `scripts/db/session_consistency.py:10` matches.
- No checker verifies the count: `tests/tools/test_removed_memory_surface_scan.py` asserts historical-name absence from scan roots (`scripts`, `config`, `deploy`, `tools`), with `docs/` outside the roots, so the number in the record is test-visible to no consumer (checked in Step 2).

## Problem
The number in the record's evidence statement no longer matches the package it describes. Because the record is read as current evidence, a reader can take 19 as the package size, and a future review comparing the record against the directory produces a false discrepancy. The record states that no checker or runtime behavior depends on the difference, so the cost is limited to the accuracy of an open item.

## Reason for Change
The record is an active document and must state current behavior. The count is the stale part this issue targets, so the change is a single number, and it keeps the memory package's review findings from having to restate a value that no longer holds.

## Implementation Intent
Replace the 19-module claim with the count at the landing commit (17 at `7a1e0d968`), re-verified at the commit the change lands in. Change nothing else in the record. Report the stale `vec0` claim and the `models.py` citation drift as observations; do not close or re-scope the record.

## Requirements
- `REQ-001`: the `SHARED-003` "Observed Implementation" statement carries the current module count for `scripts/agent/memory/` at the commit the change lands in, replacing 19.
- `REQ-002`: no other claim in the record changes: no status, severity, area, type, target, resolution target, open question, surrounding wording, or the stale `vec0` claim; the record stays open with the same resolution target.
- `REQ-003`: the surrounding claims are verified against the directory, config, and code before editing, and verification findings that fall outside the count (the `vec0` staleness, the citation drift) are reported to the owner, not absorbed into the record.
- `REQ-004`: the documentation gates pass on the changed file: `uv run python tools/run_validation_gates.py` after `git add -N` on the path, `uv run python tools/check_docs_quality.py` for the governance document, and the evidence-freshness check at the landing commit.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Replace the 19-module count in `SHARED-003`'s "Observed Implementation" with the count at the landing commit. | `REQ-001` | Record statement `:169`, directory count 17 at HEAD `7a1e0d968` (checked in Step 2). | `tests/tools/test_removed_memory_surface_scan.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/` | The count source, read only; 17 `.py` modules at HEAD (`__init__.py` plus 16 sub-modules). | `REQ-001` |
| `scripts/db/helper.py` | `:137`-`:170`; the stale `vec0` claim in the same statement, verified for `REQ-003` and reported, not changed. | `REQ-003` |
| `scripts/db/models.py` | `:216` the historical defaults the record cites at `:190`; citation drift reported, not changed. | `REQ-003` |
| `scripts/db/schema_sql.py` | Session group names the record lists; read only. | `REQ-003` |
| `scripts/agent/commands/command_defs_list.py` | `_COMMANDS` at `:30` has no `/memory` entry; read only. | `REQ-003` |
| `config/agent.toml` | No historical memory keys; read only. | `REQ-003` |
| `tests/tools/test_removed_memory_surface_scan.py` | Shows no test consumes the count (`docs/` outside scan roots); stays green unchanged. | `REQ-004` |
| `tests/db/test_session_vector_mode.py` | Covers the implemented `vec0` switch; stays green unchanged; the basis for reporting the stale claim without acting on it. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the record's module count matches `scripts/agent/memory/` at the commit the change lands in.
- `AC-2` (`REQ-002`): the diff touches only the count token in the `SHARED-003` statement; `SHARED-003` stays open with the same resolution target, and no other claim changes.
- `AC-3` (`REQ-003`): the verification report lists the confirmed claims, the stale `vec0` claim with its current line numbers, and the `models.py` citation drift as observations for the owner; nothing is changed by assumption.
- `AC-4` (`REQ-004`): `uv run python tools/run_validation_gates.py`, `uv run python tools/check_docs_quality.py`, and `uv run python tools/check_evidence_freshness.py` pass for the changed file at the landing commit; `tests/tools/test_removed_memory_surface_scan.py` stays green unchanged.

## Tests
- `T-1` (`REQ-004`): `uv run python tools/run_validation_gates.py` (after `git add -N` on the path) and `uv run python tools/check_docs_quality.py` pass on the changed governance document.
- `T-2` (`REQ-001`): the count is re-read at the landing commit (`ls scripts/agent/memory/*.py | wc -l`) and matches the record; no checker verifies it, so this re-read is the validation.
- `T-3` (`REQ-004`): `uv run pytest tests/tools/test_removed_memory_surface_scan.py tests/db/test_session_vector_mode.py` stays green unchanged; no behavior test is added because the Plan changes no code.

## Documentation Impact
One factual correction inside an open uncertainty record: the kind of information affected is the record's evidence statement; the design intent, boundaries, and open question are unchanged. No other `docs/*.md` content changes; the `docs/00_index.md` task-scope mapping routes this file's gate run through `tools/run_validation_gates.py`. The stale `vec0` claim and the citation drift are reported to the owner as observations for possible separate findings; this Plan does not edit them.

## Assumptions
- The count is stated as current evidence without a history note, per the record's own constraint that active documents state current behavior only.
- The Issue's unresolved question on whether the record should carry a count at all is answered with the recommended option: keep the number, corrected, because the evidence-freshness tool tracks the cited directory and the Issue's intent is a single-number accuracy fix; the maintainer may replace it with a responsibility statement, which would reopen this row. Recorded as `UNK-01`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the record should carry a module count at all, since counts go stale without a checker. | No repository record decides it; it is a maintainer decision. | Recommended option recorded in Assumptions: keep the corrected number this Plan applies; replace with a responsibility statement only by owner decision, which would reopen the target row. | False |
| UNK-02 | Whether the stale `vec0` claim inside the same `SHARED-003` statement, and the citation drift recorded in the Analysis section, should be corrected in a separate finding; the claim's substance may already be resolved at code level. | No repository record decides whether an open item whose code half is implemented should be re-scoped; the Issue forbids changing other claims by assumption. | Recommended option: file a separate finding that re-verifies the `vec0` half against `scripts/db/helper.py:153`, `:167-170` and `tests/db/test_session_vector_mode.py`, and fixes the citation; the owner decides whether the record closes. Not acted on here. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low: one factual token in an open record, no consumer | 61 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A classification: 1 target file, a single number inside an evidence statement; no interface, schema, or behavior change.
- Validation quality baseline at HEAD `7a1e0d968`: no checker consumes the count (`docs/` outside the scan roots of `tests/tools/test_removed_memory_surface_scan.py`); `tests/tools/test_removed_memory_surface_scan.py` and `tests/db/test_session_vector_mode.py` green at HEAD; `uv run python tools/check_evidence_freshness.py` tracks the cited paths for this document.
- Dependency graphing: no import graph change; the change is documentation-only. No module's `ADR-019` candidate status is affected; the package stays outside the candidate rule per the record.
- Consumer scan: grep for `19 .py modules` finds no consumer of the count string outside the record itself; no tool parses governance records for numbers; the number is read by humans and by future review comparisons only.
- Predictable fallout check: module size — no baseline row change, no module touched; skill size — no covered instruction file changes; pinned counts — no test pins this count; the ADR-file-count pins in `tests/tools/test_check_adr_structure.py` are unaffected (no ADR file touched); tool inventory — no tool added or removed; generated blocks — no generated text quotes this record; documentation consistency — the memory-domain check has no claim to update, and the record's own historical-name exemption (`is_historical_line`) is unaffected because no historical name is added or removed.
- Design decision (`UNK-01`, alternatives): keep-and-correct was chosen over replacing the number with a responsibility statement, because the record's evidence style already names the module set and the Issue targets only the number; the alternatives (drop the count, or add a history note) conflict with the record's active-document constraint or exceed the Issue's scope.

## Implementation steps
1. **Phase 1: Core change**
   - [ ] Re-verify the surrounding claims and the directory count at the landing commit (`REQ-003`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
   - [ ] Replace the 19-module count in `SHARED-003`'s "Observed Implementation" with the count at the landing commit (`REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
   - [ ] Report the stale `vec0` claim (`scripts/db/helper.py:153`, `:167-170`) and the `scripts/db/models.py` citation drift to the owner as observations for a possible separate finding; change no other claim and do not close or re-scope the record (`REQ-002`, `REQ-003`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
2. **Phase 2: Verification & Deployment**
   - [ ] Run `uv run python tools/run_validation_gates.py` after `git add -N` on the changed path, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_evidence_freshness.py`, and `uv run pytest tests/tools/test_removed_memory_surface_scan.py tests/db/test_session_vector_mode.py` (`REQ-004`, `AC-4`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the documentation sync; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-4`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).

### Release units
**Unit**: count correction in the record | **Phases**: 1 | **Reason**: a single token change; nothing can be validated in parts, and the gate run covers the whole unit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Documentation quality gates | `uv run python tools/run_validation_gates.py` (after `git add -N`), `uv run python tools/check_docs_quality.py` | Pass. |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Evidence freshness at landing commit | `uv run python tools/check_evidence_freshness.py` | Passes; cited paths unchanged since the recorded revision. |
| `scripts/agent/memory/` | Count re-read | `ls scripts/agent/memory/*.py \| wc -l` | Matches the record. |
| `tests/tools/` | Regression, unchanged | `uv run pytest tests/tools/test_removed_memory_surface_scan.py` | Green unchanged. |
| `tests/db/` | Regression, unchanged | `uv run pytest tests/db/test_session_vector_mode.py` | Green unchanged. |

## Risks
- **Risk**: correcting only the count leaves the stale `vec0` claim in the same statement, so the record still reads partially inaccurate → **Mitigation**: `REQ-003` requires reporting the finding to the owner as an observation with its current line numbers; the Issue's scope forbids absorbing it, and `UNK-02` carries it forward.
- **Risk**: the count goes stale again at the next module addition or removal, since no checker verifies it → **Mitigation**: the record is tracked by `tools/check_evidence_freshness.py` against the cited directory; `UNK-01` carries the maintainer's option to replace the number with a responsibility statement.
- **Risk**: the record could be misread as closable because the code half appears implemented → **Mitigation**: `REQ-002` keeps status, target, and resolution target unchanged; the record closes only through its recorded resolution path (owner verification of INV-20 to INV-22).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-verify claims, correct the count, report observations (`REQ-001`, `REQ-003`) | Completed | — | 20261220-185529 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` |
| 2 | Run gates, quality check, freshness check, and unchanged regressions (`REQ-004`) | Completed | — | 20261220-185529 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` |
| 3 | Deploy hand-off | Pending | — | — | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-170705_01_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114225_memrev017_shared003-stale-module-count.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-125413
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Acceptance Criteria; record statement `:169`, directory count 17 at HEAD `7a1e0d968` (checked in Step 2) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Phase 1 | AC-1 | T-2 | Confirmed by repository evidence |
| REQ-002 | Constraints and Acceptance Criteria; no other claim changes, record stays open (checked in Step 2) | N/A: verification only, no file row | Phase 1 | AC-2 | — | Confirmed by repository evidence |
| REQ-003 | Required Changes and AI Implementation Instruction; verification findings outside the count reported not absorbed (`scripts/db/helper.py:153`, `:167-170`, `scripts/db/models.py:216`) (checked in Step 3) | N/A: verification only, no file row | Phase 1 | AC-3 | — | Confirmed by repository evidence |
| REQ-004 | Testing Expectations; documentation gates and evidence freshness for the changed file (checked in Step 2) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Phase 2 | AC-4 | T-1, T-3 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-170705 -->
