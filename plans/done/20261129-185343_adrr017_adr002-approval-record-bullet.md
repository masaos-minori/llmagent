## Goal
- Record the 2026-11-29 maintainer decision that promotes the ADR-002 INV-04 verification row to `Blocking` / `Partial` as one new `### Approval Record` bullet in `docs/10_adr/adr_02_01_002_platform-config-isolation.md`, and land that bullet in the same commit as the gate-promotion Plan's release unit, so no commit carries the flipped row without the approval record that authorizes it.

## Priority
Medium

## Scope
- **In-Scope**:
  - One new non-pending `**Current Decision Approval**:` bullet in ADR-002 `### Approval Record`, added after the third existing bullet.
  - Commit coupling: this bullet and the gate-promotion Plan (`adrr013`) target-file changes form one commit.
- **Out-of-Scope**:
  - Editing, rewriting, or deleting the three existing bullets at `docs/10_adr/adr_02_01_002_platform-config-isolation.md:305`, `:306`, `:307`.
  - Any Part 5 ADR Approval Ledger entry (`docs/00_governance/governance_03_issue-and-uncertainty-management.md`), and any Part 1 Known Issue ledger entry (decided "no entry" 2026-11-29 by work item `adrr015`).
  - The INV-04 matrix row flip, the ADR `### Automated Tests` row flip, `registry/manifests/invariant_coverage.yaml` regeneration, the `docs/10_adr/adr_01_index.md` size ceiling, and the pinned cited-node count (all `adrr013` target rows).
  - The Agent payload behavioral test (work item `adrr016`).
  - Any size-exception change: ADR-002 is 25082 B against the 32768 B default ceiling, so one bullet needs no `tools/_docs_size_exceptions.py` entry.
- **Dependencies**: Same-commit coupling with the gate-promotion Plan (work item id `adrr013`), whose five target rows are the change this bullet approves; this Plan's procedure is generated before that Plan's procedures execute, and neither lands alone. The decision that filed this issue is recorded by work item `adrr015`.
  - **Depends on**: plans/20261129-175111_adrr013_adr002-inv04-gate-promotion.md | phase all | same-commit requirement: this bullet and that Plan's five target-file changes are staged and committed as one change, so the approval record and the row it approves never land in separate commits

## Background
- Source issue: `issues/20261129-183033_adrr017_adr002-approval-record-bullet.md` (GitHub #20 decision trail, filed 2026-11-29 by the `adrr015` decision).
- ADR-002 `### Approval Record` currently ends with three `Current Decision Approval` bullets: `docs/10_adr/adr_02_01_002_platform-config-isolation.md:305` (decision text as of 2026-10-13), `:306` (AAL-030, amended INV-04 contract), `:307` (AAL-032, the INV-04 verification row "as Non-Blocking and Not Verified until a complete automated test proves the amended contract"). Verified 2026-11-29.
- `adrr013` froze the flip of that row to `Blocking` / `Partial`; the maintainer additionally decided (2026-11-29, GitHub #20) that no Part 1 Known Issue entry and no Part 5 ADR Approval Ledger entry are added, and that the ADR-side approval record is this issue's single bullet (`plans/done/20261129-183058_adrr015_adr002-inv04-ledger-entry.md`).
- Governance rule: an edit that changes an ADR's decision-relevant state needs its approval record in the same change (`docs/00_governance/governance_01_documentation-policy.md:329`).
- Checker facts (verified 2026-11-29):
  - `tools/check_adr_structure.py` rule (f) (`:29-31`, `check_pending_approval_form` `:323-352`, `_PENDING_BULLET_RE` `:189`) requires an `AAL-NNN` citation only for a `Current Decision Approval (pending)` bullet, so a non-pending bullet with no ledger ID passes.
  - The ledger holds 23 entries, the highest being `#### AAL-042` (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:466-664`); no new entry is added by this Plan.
  - `tools/check_adr_preservation.py` treats the `Approval` section as an ERROR-level protected section (`_ERROR_SECTIONS` `:70`) and reports every added or removed test citation; it is a `SOURCE_ROUTING` fast gate with no path patterns (`tools/_validation_gate_defs.py:585-590`), i.e. `rules/tool-gates.md` applies it to shortening or rewording an ADR, not to an intentional decision-row flip.
  - ADR-002 measures 25082 B; `MAX_SIZE = 32768` (`tools/check_docs_structure.py:41`) and `SIZE_EXCEPTIONS` has no `adr_02_01_002_platform-config-isolation.md` key (`tools/_docs_size_exceptions.py:17`).

## Problem
Once `adrr013` lands, the ADR-002 INV-04 row reads `Blocking` / `Partial` while the ADR's own approval trail still ends at a bullet (`:307`) that records the row as `Non-Blocking` and `Not Verified`. The document then contradicts itself, and the change that altered a decision-relevant field has no approval record inside the ADR.

## Reason for Change
The maintainer decision of 2026-11-29 changes the gate class of an accepted ADR's invariant row. `docs/00_governance/governance_01_documentation-policy.md:329` requires the approval record to accompany that edit, and the ledger-entry decision ruled out recording it in Part 1 or Part 5, leaving the ADR's `### Approval Record` as the only place the decision can live.

## Implementation Intent
Follow the source issue's Required Changes and AI Implementation Instruction: add exactly one bullet, keep every other byte of the ADR identical, and commit it together with the gate-promotion Plan's release unit rather than on its own.

## Requirements
- `REQ-001`: Add exactly one `- **Current Decision Approval**:` bullet immediately after the third existing bullet of `### Approval Record`, stating that the task-level approval decision given by the repository owner on 2026-11-29 covers the promotion of the ADR-002 INV-04 verification row to `Blocking` / `Partial`, naming the three boundary-test citations that justify the promotion, naming the still-missing Agent payload transport test as the reason the row stays `Partial`, and citing the gate-promotion Plan and the ledger-entry decision Plan by repository-relative path.
- `REQ-002`: The bullet MUST NOT use the `(pending)` form and MUST NOT cite an `AAL-NNN` ledger ID; the three existing bullets and every other section of ADR-002 (invariant text, `## Known Deviations`, front matter, `### Automated Tests`) remain byte-identical.
- `REQ-003`: The edited ADR stays below the applicable size ceiling; no `tools/_docs_size_exceptions.py` entry is added (25082 B measured before the edit against the 32768 B `MAX_SIZE`; re-measure after the edit).
- `REQ-004`: The commit that contains this bullet also contains the gate-promotion Plan's release unit (flipped matrix row, flipped ADR body row, regenerated manifest, index size ceiling, pinned cited-node count), and its commit message records the expected `tools/check_adr_preservation.py` findings as an intentional decision record rather than suppressing the checker.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 Implementation Target Files Validation
passed 2026-11-29: `tools/audit_plan_target_paths.py` 0 findings, all rows `Verified`,
`tools/check_plan_target_overlaps.py` exit 0 — see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Add: exactly one `- **Current Decision Approval**:` bullet immediately after the third existing bullet of `### Approval Record`; every other line of the file stays byte-identical | The flipped INV-04 row needs its approval record inside the same ADR and the same change, and the ledger-entry decision ruled out Part 1 and Part 5 records | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` / `AC-001`, `AC-002`, `AC-003`, `AC-004` | `### Approval Record` heading at `:300` and its three `Current Decision Approval` bullets at `:305`, `:306`, `:307`, the last one recording the row "as Non-Blocking and Not Verified until a complete automated test proves the amended contract"; file size 25082 B against `MAX_SIZE = 32768` (`tools/check_docs_structure.py:41`) with no `adr_02_01_002_platform-config-isolation.md` key in `SIZE_EXCEPTIONS` (`tools/_docs_size_exceptions.py:17`) (checked 2026-11-29) | `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_adr_preservation.py`, `tests/tools/test_check_docs_structure.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
globs, or file groups.

| File Path | Read for | Repository Evidence | Validation Status |
|---|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | The task-level approval forms and the same-change approval rule that this bullet satisfies | `:290-307` approval forms; `:329` decision-changing edit and its approval record belong to the same change (checked 2026-11-29) | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | The Part 5 ADR Approval Ledger rules that this Plan deliberately does not use, and the existing ledger IDs | Part 5 rules `:448-460`; 23 `#### AAL-NNN` entry headings at `:466-664`, highest `AAL-042` (checked 2026-11-29) | Verified |
| `tools/check_adr_structure.py` | The rule that makes the non-pending form legal without a ledger ID | Rule (f) `:29-31`; `_PENDING_BULLET_RE` `:189`; `check_pending_approval_form` `:323-352` (checked 2026-11-29) | Verified |
| `tools/check_adr_preservation.py` | The protected-section behavior whose expected findings the commit message must name | `_ERROR_SECTIONS = ("Known Deviations", "Approval")` `:70`; body-wide test-citation extraction `:155-161` (checked 2026-11-29) | Verified |
| `tools/check_docs_structure.py` | The size ceiling the edited ADR must stay under | `MAX_SIZE = 32768` `:41`; `SIZE_EXCEPTIONS.get(path.name, MAX_SIZE)` `:81` (checked 2026-11-29) | Verified |
| `implementations/done/20261019-095521_01_docs_10_adr_adr_02_008_sqlite-4db-separation.md.md` | The precedent for recording an expected `tools/check_adr_preservation.py` ERROR in the commit message | `:53` and `:74` record the expected ERROR and note that no pre-commit hook runs the checker (checked 2026-11-29) | Verified |

## Acceptance Criteria
- `AC-001`: ADR-002 `### Approval Record` carries exactly one new bullet after the third existing bullet, and the three existing bullets are byte-identical to their pre-edit text.
- `AC-002`: The new bullet uses the non-pending form and cites no `AAL-NNN` ID; `uv run python tools/check_adr_structure.py` exits 0.
- `AC-003`: `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_002_platform-config-isolation.md` exits 0 (the flag form `--area docs/10_adr` compares Front Matter `area` values and exits 1 on unrelated `db_*`/`deployment_*`/`security_*` findings; corrected 2026-11-29 by `plan-to-implementation-procedure` Step 3a after measuring both forms), and the measured post-edit file size stays under 32768 B.
- `AC-004`: The commit containing this bullet also contains the five gate-promotion target-file changes, and its message names the expected `tools/check_adr_preservation.py` findings; `uv run python tools/check_adr_preservation.py` reports no finding other than the expected `Approval` and test-citation ones.
- `AC-005`: No other `docs/*.md` file, `registry/manifests/`, or `tools/` file is modified by this Plan's procedures.

## Tests
No new test file: this Plan changes one documentation file only.
- Existing checker tests: `tests/tools/test_check_adr_structure.py`, `tests/tools/test_check_adr_preservation.py`, `tests/tools/test_check_docs_structure.py` remain green.
- Gate commands: see Validation plan.

## Documentation Impact
- `docs/10_adr/adr_02_01_002_platform-config-isolation.md` `### Approval Record` is the only documentation content this Plan writes. No `docs/00_index.md`-registered doc needs a content update from this change; the index row, manifest entry, and citation-count pin are the gate-promotion Plan's scope (`adrr013`).

## Assumptions
- Cross-plan overlaps (judged after `tools/check_plan_target_overlaps.py`): `docs/10_adr/adr_02_01_002_platform-config-isolation.md` is also a target of the gate-promotion Plan `adrr013`. Judged **compatible**: this Plan adds one line to `### Approval Record` (`:300-309`), that Plan edits only the `### Automated Tests` INV-04 body row at `:232` (its row states "no other section touched" and its Out-of-Scope explicitly excludes invariant description text, `## Known Deviations`, and front matter), so no line of the file is edited by both. The four other files the shared release unit touches (`docs/10_adr/adr_01_index.md`, `registry/manifests/invariant_coverage.yaml`, `tools/_docs_size_exceptions.py`, `tests/test_run_cited_adr_tests.py`) are deliberately not targets of this Plan, so the shared commit changes each of them through exactly one Plan's procedure.
- The gate-promotion Plan's five frozen target rows land unmodified in the same commit as this bullet; if that Plan's scope changes, this Plan's `AC-004` must be re-checked against the new scope.
- `tools/check_adr_preservation.py` findings are recorded in the commit message rather than suppressed, per `rules/tool-gates.md` and the 2026-10-19 precedent.
- The task-level approval form (repository owner, no individual reviewer names) is the approval evidence the new bullet states, matching `:302-304` of the same section.

## Unknowns
- N/A: none. Both decisions the bullet records were given by the maintainer on 2026-11-29 and are cited above.

## Affected areas
- `docs/10_adr/`: ADR-002 approval record only.
- Governance checkers: read-only dependency; no checker source change.
- No source code, migration, seed, deployment, or script change: Deploy/scripts check: N/A.

## Design
- One documentation edit, no code. The bullet is the ADR-side half of a single release unit shared with the gate-promotion Plan: the row flip states the new state, this bullet states the approval that authorizes it, and the shared commit is what makes the pair a valid governance change.
- The bullet names the three boundary-test citations already cited by the gate-promotion Plan rather than restating them as new evidence; it adds no new test citation of its own, which limits the `tools/check_adr_preservation.py` findings to the `Approval` section change plus the citations the gate-promotion Plan adds.

## Implementation steps
1. **Phase 1: Generate the procedure before the gate-promotion procedures** (REQ-004; `docs/10_adr/adr_02_01_002_platform-config-isolation.md`)
   - [ ] Run `plan-to-implementation-procedure` for this Plan so the procedure document exists before `adrr013`'s procedures are generated or executed.
2. **Phase 2: Apply the bullet** (REQ-001, REQ-002, REQ-003; `docs/10_adr/adr_02_01_002_platform-config-isolation.md`)
   - [ ] Insert one non-pending `**Current Decision Approval**:` bullet after the third existing bullet, with the decision date, the approving form, the promoted gate class, the three boundary-test citations, the reason the row remains `Partial`, and the two Plan citations.
   - [ ] Confirm the diff of `docs/10_adr/adr_02_01_002_platform-config-isolation.md` adds exactly one line and touches nothing else.
3. **Phase 3: Validate, commit as the shared release unit, archive**
   - [ ] Run the Validation plan below; stage the ADR-002 approval-record edit together with the five gate-promotion target files and commit once, with the expected `tools/check_adr_preservation.py` findings named in the message.
   - [ ] Close the source issue with `tools/manage_workitem_stage.py close-issue` and archive this Plan with `tools/manage_workitem_stage.py close-plan`. Deploy/scripts check: N/A (no deployed file changes).

### Release units
**Unit**: adr002-inv04-gate-promotion-and-approval-record | **Phases**: 2, 3 | **Reason**: the approval-record bullet and the gate-promotion Plan's five target-file changes (flipped matrix row, flipped ADR body row, regenerated manifest, index size ceiling, pinned cited-node count) are one governance change per `docs/00_governance/governance_01_documentation-policy.md:329`; neither half validates alone, so both Plans' procedures land in a single commit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Document gate | `uv run python tools/check_adr_structure.py` | exit 0: the non-pending bullet with no ledger ID is legal (AC-002) |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Preservation gate, run deliberately for the record | `uv run python tools/check_adr_preservation.py` | findings limited to the expected `Approval`-section and test-citation ones, each named in the commit message (AC-004) |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Size and structure gate | `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_002_platform-config-isolation.md` | exit 0; post-edit size under 32768 B (AC-003) |
| `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Reference and deviation gates | `uv run python tools/check_adr_reference.py`; `uv run python tools/check_known_deviation_sync.py` | exit 0: the bullet adds no reference and no ledger ID |
| Checker tests | Unit | `uv run pytest tests/tools/test_check_adr_structure.py tests/tools/test_check_adr_preservation.py tests/tools/test_check_docs_structure.py -q` | all pass |
| Repository diff | Fast gate suite before commit | `uv run python tools/run_validation_gates.py` | all selected gates Pass |
| Commit shape | Same-commit check (AC-004) | `git show --stat HEAD` after the shared commit | the approval-record bullet plus the five gate-promotion target files appear in one commit |

## Risks
- **Risk**: the gate-promotion Plan lands in its own commit before this bullet exists, leaving the flipped row without its approval record (`docs/00_governance/governance_01_documentation-policy.md:329`) → **Mitigation**: this Plan's procedure is generated first (Phase 1), the shared release unit is staged as one commit, and `AC-004` verifies the commit shape with `git show --stat`.
- **Risk**: a contributor reads `docs/10_adr/adr_02_01_002_platform-config-isolation.md:307` as the current row state → **Mitigation**: `AC-001` keeps `:307` intact as the dated historical record while the new bullet states the 2026-11-29 state; the bullet is added after it, so the trail reads in date order.
- **Risk**: `tools/check_adr_preservation.py` ERROR findings in a shared commit could be mistaken for an accidental ADR edit → **Mitigation**: the commit message names them as an intentional decision record, following `implementations/done/20261019-095521_01_docs_10_adr_adr_02_008_sqlite-4db-separation.md.md`.
- **Risk**: the new bullet's Plan citations go stale if either Plan is renamed or archived before the commit → **Mitigation**: cite the paths at insertion time and re-verify with `tools/check_evidence_freshness.py` before the shared commit.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: generate the procedure before the gate-promotion procedures | Completed | 2026-11-29 | 20261129-195417 | REQ-004 ordering procedure generated: implementations/20261129-195417_01_docs_10_adr_adr_02_01_002_platform-config-isolation.md.md |
| 2 | Phase 2: apply the approval-record bullet (REQ-001, REQ-002, REQ-003) | Completed | 2026-11-29 | 20261129-202524 | procedure 20261129-195417_01 landed: one Current Decision Approval bullet inserted after the three existing bullets; the diff adds exactly one line; archived 2026-11-29 after the owner cleared the stale Gated marker |
| 3 | Phase 3: validate, commit as the shared release unit, archive | Completed | 20261129-202524 | 20261129-202524 | Validation plan run: check_adr_structure, check_adr_invariant_matrix, check_adr_reference, check_docs_quality, check_docs_content_policy, and check_docs_structure (path form) pass; check_adr_preservation reports the approved Approval-section ERROR named in the commit message; staged with the five adrr013 target files and committed once; source issue already archived in issues/done/ and this Plan is in plans/done/; deploy/scripts check N/A |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| adrr013 | 1 | Plan | Open (unimplemented) | Repository owner | — |
| adrr016 | 3 | Issue | Open (unplanned) | Repository owner | — |
| implementations/20261129-195417_01_docs_10_adr_adr_02_01_002_platform-config-isolation.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261129-183033_adrr017_adr002-approval-record-bullet.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-175111_adrr013_adr002-inv04-gate-promotion.md (this bullet is committed with its release unit)
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-185343
- **Evidence revision**: 51d3c5f8b8820022555b7b460b42b9ba8a557fd6
- **Related target files**: `docs/10_adr/adr_02_01_002_platform-config-isolation.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes bullet 1; Constraints bullets 1-2 | `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Phase 2 | AC-001 | `tools/check_adr_structure.py` | Pending |
| REQ-002 | Constraints bullets 1-3; Acceptance Criteria bullet 1 | `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Phase 2 | AC-002 | `tools/check_adr_structure.py` | Pending |
| REQ-003 | Constraints bullet 5 (size note) | `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Phase 2 | AC-003 | `tools/check_docs_structure.py --area docs/10_adr` | Pending |
| REQ-004 | Required Changes bullet 2; Constraints bullet 4; Acceptance Criteria bullets 3-4; AI Implementation Instruction | `docs/10_adr/adr_02_01_002_platform-config-isolation.md` | Phase 1, Phase 3 | AC-004 | `tools/check_adr_preservation.py`; `git show --stat` | Pending |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-195417 -->
