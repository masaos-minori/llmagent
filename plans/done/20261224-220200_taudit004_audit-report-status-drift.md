## Goal
- Amend the stored audit report `docs/test_audit_report.md` so its `F-002` finding, its `T-002` task, its `TC-003` test-case row, the `F-002` traceability status, the section 1 verdict sentence, and the section 8 ordering entry record the implemented state the repository is in at HEAD `9d31185f6`, while keeping the audited-pass observations as recorded history.

## Priority
Medium

## Scope
- **In-Scope**: seven text amendments in `docs/test_audit_report.md`: the `F-002` finding row (line 44), the `T-002` task row (line 61), the `TC-003` test-case row (line 75), the `F-002` traceability status cell (line 85), the section 8 item 5 entry (line 95), the section 1 weakest-area sentence (line 24), and one section 1 amendment marker after line 20.
- **Out-of-Scope**: re-examining `F-001`, `F-003`, or `F-004` or their rows; the still-open section 9 item at line 101 (whether the unconditional-skip finding blocks or is report-only); any change to code, tests, or tools; rewriting the commands recorded in section 2; regenerating the report.
- **Dependencies**: N/A: none. The report's own section 8 sequencing (the skip-marker rule before un-skipping) was already executed by the 2026-12-09/10 maintainer cycle; this Plan edits only the report's status text.

## Background
`docs/test_audit_report.md` is the stored report of an earlier test-suite audit. Its
`F-002`/`T-002` rows describe a gap between a documented startup failure and the code, and route
the fix through the maintainer decision of 2026-12-09 recorded in
`issues/done/20261209-180644_test002_embedding-dimension-pins.md`. The status claims below were
re-measured at HEAD `1ccb5881b`.

Verification update (direct route D3, 20261225): at HEAD `9d31185f6` every cited artifact still holds; only `config/agent.toml` moved by one line (`memory_embed_dim` is now at line 152), and the evidence-freshness check lists `scripts/agent/startup_validation.py` and the `agent_10_01` document as changed since the Plan was recorded, with the cited lines (`:152`, `:166`, `:336`) unchanged. The re-measurement marker therefore names HEAD `9d31185f6` and 2026-12-25. The `T-002` row does not claim that the decision was registered in `governance_03_issue-and-uncertainty-management.md`: that document carries no embedding-dimension entry at HEAD, so only the recorded decision file named in the report is cited. (Explicit in code)

## Problem
The finding is implemented, and the report still presents it as unimplemented:
- `docs/test_audit_report.md:44` states "No implementation exists: `memory_embed_dim` appears in no
  file under `scripts/`, `config/`, or `docs/`, and `embedding_dimensions` appears nowhere in
  `scripts/`." At HEAD the key is configured (`config/agent.toml:152`), the startup check exists
  (`scripts/agent/startup_validation.py:152` `_check_embedding_dimensions`, called at line 336, and
  it reads `ctx.cfg.memory.memory_embed_dim` at line 163), and the module it cites has no skip
  marker left (`rg -n "skip" tests/agent/test_startup_memory_failures.py` reports nothing, over 8
  defs, including `test_embedding_dimensions_fatal_when_mismatch` at line 97 and
  `test_embedding_dimensions_ok_when_match` at line 109).
- The same row names a "third unconditional skip": `tests/agent/test_context.py:22`
  (`skipif(True)`, "Requires real `config/agent.toml`"). At HEAD that decorator is a conditional
  `@pytest.mark.skipif(not _AGENT_TOML.is_file(), ...)` at line 28 on
  `class TestRestrictToUnconditional`, and `config/agent.toml` exists, so the class runs.
- `docs/test_audit_report.md:24` still summarizes "three pins never execute because they carry an
  unconditional skip (F-002)", the task table at line 61 still lists `T-002` as work to do
  ("Implement the check per the maintainer's 2026-12-09 decision"), the traceability table at line 85
  keeps `F-002` at "Confirmed; decision recorded 2026-12-09", and the execution order at line 95 still
  lists `T-002` as pending work.
The report's other findings (`F-001`, `F-003`, `F-004`) are not re-examined here.

## Reason for Change
The report is the document a later agent or reviewer reads to learn what test debt exists. A finding
that reads as open invites re-implementing a check that already runs, and it makes the report's
"weakest area" sentence wrong.

## Implementation Intent
Amend the stored report in place. Keep each audited-pass observation as a past-tense record of what
the audit measured at revision `7b09b5caf`, and add the implemented-state record with evidence
re-measured at HEAD, under one section 1 amendment marker that scopes the re-measurement to
`F-002`/`T-002`/`TC-003`. Do not rewrite the commands recorded in section 2 and do not touch the
rows of the findings this Issue excludes.

## Requirements
- `REQ-001`: Rewrite the `F-002` finding row (line 44) so the skip-family observations are past-tense audit-pass findings and the row records the HEAD state with evidence: `config/agent.toml:152` `memory_embed_dim = 1024`; `scripts/agent/startup_validation.py:152` `_check_embedding_dimensions` called at line 336 with source `embedding_dimensions` (line 166); no skip marker in `tests/agent/test_startup_memory_failures.py`; the `test_context.py` decorator is now the conditional `skipif` at line 28; the class-docstring citation resolves (full path at `tests/agent/test_startup_memory_failures.py:93`); the skip-family rule the row says `tools/check_test_taxonomy.py` lacks now exists (`unconditional-skip` rule at `tools/check_test_taxonomy.py:27`). Remove the sentences "No implementation exists: ...", "The third unconditional skip is ...", and "tools/check_test_taxonomy.py has no skip rule".
- `REQ-002`: Rewrite the `T-002` task row (line 61) so its Actions and Acceptance Criteria columns read as completed work implemented on 2026-12-10 by the test002 procedures (commit `0191819d7`), naming the delivered artifacts already listed in the row's Affected Files column.
- `REQ-003`: Rewrite the `TC-003` test-case row (line 75) to record that the two pins exist in `tests/agent/test_startup_memory_failures.py` and pass: mismatch records `FATAL` for source `embedding_dimensions`, match records `OK`.
- `REQ-004`: Update the `F-002` traceability status cell (line 85) from "Confirmed; decision recorded 2026-12-09" to a status that also names the implementation of 2026-12-10.
- `REQ-005`: Update the section 8 item 5 entry (line 95) so it records `T-002` as executed last, as ordered, and completed.
- `REQ-006`: Rewrite the section 1 weakest-area sentence (line 24) so its `F-002` clause no longer claims the pins never execute; keep the `F-001` clause and the rest of the sentence unchanged.
- `REQ-007`: Add one amendment marker in section 1 (after line 20) recording that `F-002`/`T-002`/`TC-003` were re-measured at HEAD `9d31185f6` on 2026-12-25 and updated; keep "Audited revision: `7b09b5caf`" unchanged.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/test_audit_report.md` | Modify seven locations: the `F-002` row (line 44), the `T-002` row (line 61), the `TC-003` row (line 75), the `F-002` status cell (line 85), the section 8 item 5 (line 95), the section 1 verdict sentence (line 24), and one new section 1 amendment marker after line 20. | The finding is implemented (`config/agent.toml:152`; `scripts/agent/startup_validation.py:152,166,336`; skip-free test module with the two pins at `tests/agent/test_startup_memory_failures.py:97,109`; implementation commit `0191819d7` 2026-12-10) and the report still states the opposite (verified 2026-12-24 at HEAD `9d31185f6`) | REQ-001 to REQ-007; AC-1 to AC-7 | itself | none (content gates) | Verified |

### Direct route details
- `docs/test_audit_report.md`: location: the seven cited lines in place, no section renumbering and no
  id renumbering (`F-`, `T-`, `TC-` ids stay stable so other documents' citations keep resolving);
  method: rewrite each row's prose from the evidence list in the Requirements, converting the audit-pass
  observations to past-tense clauses ("the audit recorded ...") and appending the implemented-state
  sentences anchored to the artifacts named in `REQ-001` and `REQ-002`; validation: the `rg` detectors in
  `AC-1` to `AC-4`, the pytest pair in `AC-7`, `uv run python tools/check_docs_structure.py`, and
  `uv run python tools/generate_reference_table.py --check`.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup_validation.py` | The implemented check the rewritten `F-002` row cites: def at `:152`, source name at `:166`, `:169`, call site at `:336`. | REQ-001 |
| `config/agent.toml` | The configured key the rewritten row cites (`memory_embed_dim = 1024` at `:151`). | REQ-001 |
| `tests/agent/test_startup_memory_failures.py` | The un-skipped pins and the resolved docstring citation the rewritten row and `TC-003` row cite (`:93`, `:97`, `:109`). | REQ-001, REQ-003 |
| `tests/agent/test_context.py` | The conditional `skipif` at `:28` that replaced the recorded `skipif(True)` claim. | REQ-001 |
| `tools/check_test_taxonomy.py` | The `unconditional-skip` rule at `:27` that supersedes the row's "has no skip rule" claim. | REQ-001 |
| `issues/done/20261209-180644_test002_embedding-dimension-pins.md` | The maintainer decision the report routes through, and the source of the "Implemented on 2026-12-10" anchor (executed by commit `0191819d7`). | REQ-001, REQ-002, REQ-004, REQ-005, REQ-007 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `rg -n 'No implementation exists' docs/test_audit_report.md` reports no match. Baseline: one match at line 44.
- `AC-2` (`REQ-001`, `REQ-006`): `rg -n 'skipif\(True\)|never execute' docs/test_audit_report.md` reports matches only in the section 9 decision record (line 101), and none in sections 1, 4, 5, or 8. Baseline: matches at lines 24, 44, and 101.
- `AC-3` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`): `rg -n 'Implemented on 2026-12-10' docs/test_audit_report.md` reports matches on the `F-002` row, the `T-002` row, the `TC-003` row, the `F-002` status cell, and the section 8 item 5. Baseline: no match.
- `AC-4` (`REQ-007`): `rg -n 'Amended' docs/test_audit_report.md` reports exactly one section 1 line naming HEAD `9d31185f6` and the re-measured ids, and `rg -n 'Audited revision: .7b09b5caf'` still reports one match. Baseline: no `Amended` match.
- `AC-5` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`): `uv run python tools/check_docs_structure.py` reports `All checks passed`. Baseline: `All checks passed` at plan time.
- `AC-6` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`): `uv run python tools/generate_reference_table.py --check` reports no drift. Baseline: `No drift found` at plan time.
- `AC-7` (`REQ-001`, `REQ-003`): the code claims the rewritten rows make stay true: `uv run pytest tests/agent/test_startup_memory_failures.py tests/agent/test_context.py -q` reports `29 passed` with no skip. Baseline: `29 passed in 0.72s` at plan time.

## Tests
- No new test: the change is document-only. The pins the report newly cites are the regression set that
  proves the rewritten claims true: `uv run pytest tests/agent/test_startup_memory_failures.py
  tests/agent/test_context.py -q` (29 defs, 29 passed, no skips at plan time).
- Detector evidence: the `AC-1` and `AC-2` `rg` detectors currently find the stale text (1 and 3 matches
  at plan time), so they fail before the fix and pass after it.

## Documentation Impact
`docs/test_audit_report.md` itself is the document updated by `REQ-001` to `REQ-007`; it is the report
named by the Issue, and no other document cites `F-002` or `T-002` status (`rg -n 'test_audit_report'
tests/ tools/ rules/ docs/00_index.md` reports nothing, so no inbound citation needs updating). No
other `docs/*.md` change: the implementation claims the rewritten rows state are already what
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` records.

## Assumptions
- The report is amended in place rather than regenerated; the Issue's Implementation Intent is to update
  the existing rows, and three open plans treat this file as recorded history they deliberately do not
  rewrite (see Design item 4).
- The implemented-state anchor is the test002 execution commit `0191819d7` (2026-12-10, "feat(config):
  execute the 28 test002 procedures and archive them"), located by `git log -S '_check_embedding_dimensions'`.
- The section 2 command records, the `F-001` clause of the verdict sentence, and all `F-`/`T-`/`TC-` ids
  stay valid after the edit; only status prose changes.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The report's front matter keeps `status: draft`; the amendment does not say whether the report should now be marked final. | No maintainer statement about the report's lifecycle. | Recommended and adopted: keep `status: draft`; an amendment of recorded status rows does not finalize an audit record. Owner may override. | False |
| UNK-02 | The marker form for the re-measurement: one section 1 line versus per-row amendment notes. | No repository convention for amended stored reports. | Recommended and adopted: one section 1 amendment line plus the shared "Implemented on 2026-12-10" anchor phrase on the five rows (`AC-3`); a later full re-audit supersedes it. | False |
| UNK-03 | The section 9 item at line 101 ("Whether the new finding blocks or is report-only is still open") may itself be stale after test003 shipped the rule. | The blocking-vs-report-only decision is not recorded in the checked sources read this cycle. | Out of this Issue's scope; leave the line unchanged and leave it open for a later issue. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/test_audit_report.md` | seven in-place text amendments and one added marker line | documentation only; no code, test, or tool consumer references the file (`rg -n 'test_audit_report' tests/ tools/ rules/ docs/00_index.md` is empty) | 2 commits | N/A: single-purpose stored report | content only: `deploy/deploy.sh:212-213` rsyncs `docs/` to the deployment docs directory |

## Design
1. Amendment, not regeneration: each edited row keeps the audited-pass observation as a past-tense
   clause and appends the HEAD-state sentence. The report stays a truthful record of the audit at
   `7b09b5caf` and becomes accurate about the repository at HEAD.
2. Evidence discipline: every new state claim cites only artifacts verified on 2026-12-24 at HEAD
   `9d31185f6` — `config/agent.toml:152`, `scripts/agent/startup_validation.py:152,166,336`,
   `tests/agent/test_startup_memory_failures.py:93,97,109` (skip-free, 8 defs),
   `tests/agent/test_context.py:28`, `tools/check_test_taxonomy.py:27`, and commit `0191819d7`.
   No new tool or file path is introduced into the document, so the reference table cannot drift
   (`AC-6`).
3. Step 2 verification corrections (additions beyond the Issue's list): the `F-002` row at line 44 also
   carries the now-false claim "tools/check_test_taxonomy.py has no skip rule" (the `unconditional-skip`
   rule exists at `tools/check_test_taxonomy.py:27`) and a docstring-citation complaint already fixed
   (`tests/agent/test_startup_memory_failures.py:93` shows the full path); the `TC-003` row at line 75
   reads as a test still to add although both pins exist and pass. All three join the amendment scope.
   Every Issue claim was confirmed unchanged at HEAD `9d31185f6`.
4. Step 8b overlap judgment: three open plans (`taudit001`, `taudit003`, `toolcheck001`) cite
   `docs/test_audit_report.md` as recorded history they deliberately do not rewrite, and none of them
   has it as a target row. This Plan is the only writer; the edit preserves the section 2 command
   records they cite, so the overlap is compatible with no ordering dependency.
5. Id stability: `F-001` to `F-004`, `T-001` to `T-004`, and `TC-001` to `TC-006` keep their ids,
   severities, and section placement; only status prose and one added line change. Line numbers shift
   after the edit, so the `rg` detectors in the Validation plan are content-based.
6. Consumer scan not triggered: no schema, public API, shared constant, or symbol changes. The
   generated-reference-domain check (`generate_reference_table.py --check`) is still run because a
   `docs/` edit can break reference drift.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Re-anchor the evidence at the implementation HEAD: run `uv run python tools/check_evidence_freshness.py` for the Plan, then the evidence `rg`/`sed` commands in Design item 2; if any artifact moved, update the cited line numbers before editing (REQ-001; `docs/test_audit_report.md`)
   - [ ] Confirm section 2 command records, the `F-001` clause, and all `F-`/`T-`/`TC-` ids are untouched by the planned edits (REQ-006, REQ-007; `docs/test_audit_report.md`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Rewrite the `F-002` finding row and the `T-002` task row per REQ-001 and REQ-002 (REQ-001, REQ-002; `docs/test_audit_report.md`)
   - [ ] Rewrite the `TC-003` row and the `F-002` traceability status cell per REQ-003 and REQ-004 (REQ-003, REQ-004; `docs/test_audit_report.md`)
   - [ ] Update the section 8 item 5 entry and the section 1 weakest-area sentence per REQ-005 and REQ-006 (REQ-005, REQ-006; `docs/test_audit_report.md`)
   - [ ] Add the section 1 amendment marker per REQ-007 (REQ-007; `docs/test_audit_report.md`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the detectors `AC-1` to `AC-4` and the pytest pair `AC-7`; then the deployment/docs gates `uv run python tools/check_docs_structure.py` and `uv run python tools/generate_reference_table.py --check` (`AC-1` to `AC-7`; `docs/test_audit_report.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/test_audit_report.md` | content detector | `rg -n 'No implementation exists' docs/test_audit_report.md` | no match after the fix | 1 match at line 44 |
| `docs/test_audit_report.md` | content detector | `rg -n 'skipif\(True\)\|never execute' docs/test_audit_report.md` | matches only in the section 9 decision record | 3 matches at lines 24, 44, 101 |
| `docs/test_audit_report.md` | content detector | `rg -n 'Implemented on 2026-12-10' docs/test_audit_report.md` | matches on the `F-002` row, `T-002` row, `TC-003` row, status cell, and section 8 item 5 | 0 matches |
| `docs/test_audit_report.md` | content detector | `rg -n 'Amended' docs/test_audit_report.md` | exactly 1 section 1 marker line naming `9d31185f6` | 0 matches |
| `docs/test_audit_report.md` | docs gate | `uv run python tools/check_docs_structure.py` | `All checks passed` | `All checks passed` (2026-12-24) |
| `docs/` reference domain | generated-reference gate | `uv run python tools/generate_reference_table.py --check` | `No drift found` | `No drift found` (2026-12-24) |
| `tests/agent/test_startup_memory_failures.py`, `tests/agent/test_context.py` | regression pins behind the rewritten claims | `uv run pytest tests/agent/test_startup_memory_failures.py tests/agent/test_context.py -q` | `29 passed`, no skips | `29 passed in 0.72s` (2026-12-24) |

## Risks
- **Risk**: a rewritten state claim becomes stale before implementation because the cited code moved → **Mitigation**: Phase 1 step 1 re-anchors every cited artifact at the implementation HEAD before any edit.
- **Risk**: the amendment reads as a full re-audit of all four findings → **Mitigation**: the section 1 marker names only `F-002`/`T-002`/`TC-003` as re-measured, and the other findings' rows are untouched (`REQ-001` to `REQ-007` name the seven edited locations exhaustively).
- **Risk**: table-cell rewrites break the docs gates (structure, section layout) → **Mitigation**: `AC-5` runs `check_docs_structure.py` before commit; only cell prose and one bullet change, no table structure change.
- **Risk**: an open plan that cites the report as history loses a citation it depends on → **Mitigation**: the section 2 command records and all `F-`/`T-`/`TC-` ids stay unchanged (Design item 5), which is exactly what the three citing plans preserve.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-anchor the evidence at the implementation HEAD | Completed | 2026-12-25 | 2026-12-25 | Re-anchored at 9d31185f6; config/agent.toml moved to line 152 |
| 2 | Amend the seven locations of `docs/test_audit_report.md` | Completed | 2026-12-25 | 2026-12-25 | Changed file: docs/test_audit_report.md (7 locations) |
| 3 | Run the detectors, the pytest pair, and the docs gates | Completed | 2026-12-25 | 2026-12-25 | AC-1 to AC-7 pass; 29 passed; docs gates pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111435_taudit004_audit-report-status-drift.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-24
- **Evidence revision**: eeafa7a2a04d2ed7e8c2472ddf250dcb313d2fbc
- **Related target files**: `docs/test_audit_report.md` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem bullet 1; `scripts/agent/startup_validation.py:152,166,336`, `config/agent.toml:152`, `tests/agent/test_startup_memory_failures.py:93,97,109`, `tools/check_test_taxonomy.py:27` | `docs/test_audit_report.md` | Phase 2 step 1 | AC-1, AC-2, AC-3, AC-7 | Validation plan rows 1-3, 7 | Confirmed by repository evidence |
| REQ-002 | Problem bullet 3 (task table line 61); commit `0191819d7` | `docs/test_audit_report.md` | Phase 2 step 1 | AC-3 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-003 | Step 2 verification finding (line 75 `TC-003` row); pins at `tests/agent/test_startup_memory_failures.py:97,109` | `docs/test_audit_report.md` | Phase 2 step 2 | AC-3, AC-7 | Validation plan rows 3, 7 | Derived from confirmed evidence |
| REQ-004 | Problem bullet 3 (traceability table line 85) | `docs/test_audit_report.md` | Phase 2 step 2 | AC-3 | Validation plan row 3 | Explicit in issue |
| REQ-005 | Problem bullet 3 (execution order line 95) | `docs/test_audit_report.md` | Phase 2 step 3 | AC-3 | Validation plan row 3 | Explicit in issue |
| REQ-006 | Problem bullet 3 (weakest-area sentence line 24) | `docs/test_audit_report.md` | Phase 2 step 3 | AC-2 | Validation plan row 2 | Explicit in issue |
| REQ-007 | Implementation Intent (report must stay a truthful audit record) | `docs/test_audit_report.md` | Phase 2 step 4 | AC-4 | Validation plan row 4 | Derived from confirmed evidence |
