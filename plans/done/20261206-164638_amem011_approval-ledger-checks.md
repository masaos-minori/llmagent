# Plan: Add Approval Ledger integrity regression checks

## Goal
- Extend the two existing documentation checkers so that ADR Approval Ledger integrity — field completeness, duplicate and malformed `AAL` IDs, ordering, approved-but-active entries, and bidirectional consistency between ledger entries and ADR pending bullets — is validated by documentation CI, without re-implementing the forward pending-bullet → entry check that already exists.

## Priority
Low

## Scope
- **In-Scope**: Extending `tools/check_issue_inventory_conformance.py` (Part 5 checks) and `tools/check_adr_structure.py` (reverse reference), unit-test fixtures under `tests/tools/`, checker documentation and remediation guidance in the governance documentation-checks doc (named via `docs/00_index.md`'s Document References by Task table), and the existing `tools/TOOL_DESCRIPTIONS.md` rows. CI integration is already satisfied: the governance CI job runs `tools/check_issue_inventory_conformance.py` directly, and `tools/check_adr_structure.py` runs as the `adr-structure` pre-commit hook executed by the CI `lint` job's Pre-commit step, so no CI file change is required.
- **Out-of-Scope**: Changing ledger content or ADR decisions (issue constraint); inferring approval evidence; deleting ledger entries automatically.
- **Dependencies**: The source Issue depends on the `amem010` final-validation-gate issue, which is closed in `issues/done/` (no Plan; content-state unverified — see Unknowns, non-blocking).
  - **Depends on**: issues/done/20261127-085938_amem010_final-validation-gate.md | phase all | Low-priority hardening follow-up; closed at issue level, so this Plan is not gated, but its checker-row content claims could not be confirmed as implemented.

## Background
Source: issue bundle item L-01, verified against master on 2026-11-27. `tools/check_adr_structure.py` already requires every `AAL` ID cited by an ADR pending bullet to have a ledger entry (governance policy, checked in Step 2/3). `tools/check_issue_inventory_conformance.py` validates Parts 1–4 of `docs/00_governance/governance_03_issue-and-uncertainty-management.md` — vocabulary, template field count, orphaned bullets, closing-summary consistency, referential integrity — and its docstring, code, and tests never reference Part 5, so Part 5 is out of its current scope. No existing checker validates ledger field completeness, duplicate IDs, ordering, reverse references, or approved-but-active entries; the Issue's `Needs confirmation` item is resolved: none of the requested checks duplicates existing coverage (the only existing AAL coverage is the acknowledged forward existence check).

## Problem
Field completeness, duplicate `AAL` IDs, ascending order, reverse references from ledger entries to ADR pending bullets, and approved entries that remain active are not validated, so governance drift in Part 5 can pass CI. The live run of `tools/check_issue_inventory_conformance.py` currently reports one pre-existing, unrelated conformance error (`MCP-003`), showing that CI-visible drift is possible today.

## Reason for Change
Independent of runtime implementation and not release-critical; a Low-priority hardening follow-up to the `amem010` final-validation-gate issue.

## Implementation Intent
Fail documentation CI when ledger structure or bidirectional consistency is broken, at `ERROR` severity (consistent with the existing error classes in both checkers), without inferring approval evidence or deleting entries. Extend existing checkers; do not create a new tool.

## Requirements
- `REQ-001`: Validate that every Part 5 ledger entry contains the six required fields (ID, ADR, Decision, Approver, Date, Scope) and that the `ID` field matches the entry heading (`AAL-NNN`, three digits) — `ERROR`.
- `REQ-002`: Detect duplicate `AAL` IDs across ledger entries — `ERROR`.
- `REQ-003`: Enforce the policy's ascending-ID ordering of ledger entries within Active Items — `ERROR`.
- `REQ-004`: Detect approved entries that remain active: an Active Items entry whose `Approver` or `Date` is recorded, or whose approval is recorded in the ADR's `### Approval Record` while the entry is still listed — `ERROR`.
- `REQ-005`: Validate the reverse reference direction: every active ledger entry must be cited by a `Current Decision Approval (pending)` bullet in the ADR it names, completing the bidirectional consistency with the existing forward check — `ERROR`.
- `REQ-006`: Add valid and invalid fixtures per new check class in the existing test files, and keep the live-governance-document smoke run passing.
- `REQ-007`: Document the new checks and remediation guidance in the governance documentation-checks checker sections (via `docs/00_index.md`'s task mapping), and update the existing `tools/TOOL_DESCRIPTIONS.md` rows; the existing `rules/tool-gates.md` "When to run which tool" row already covers `docs/` changes, so no tool-gates row change is needed.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b Implementation Target Files Validation passed on 2026-12-06; all six rows `Verified`; `finalize_plan.py` pre-freeze checks passed).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_issue_inventory_conformance.py` | Modify | Add Part 5 checks: field completeness, duplicate IDs, ascending order, approved-but-active entries | REQ-001, REQ-002, REQ-003, REQ-004 | Part 1–4-only scope confirmed from the docstring, `check_*` function list, and zero `AAL`/Part 5 matches in the file and its tests (checked in Step 2/3); `wc -c` 21436 B, below the 32768 B gate, so no split row (Step 3 fallout) | `tests/tools/test_check_issue_inventory_conformance.py` | Verified |
| `tests/tools/test_check_issue_inventory_conformance.py` | Modify | Add valid and invalid fixtures for REQ-001–REQ-004; existing fixture pattern and live-doc test already present (checked in Step 3) | REQ-006 | Fixture pattern (`tmp_path`, one violation per fixture) and `test_live_governance_document_is_clean` exist (checked in Step 3) | itself | Verified |
| `tools/check_adr_structure.py` | Modify | Add the reverse-reference check (every active ledger entry cited by a pending bullet in its named ADR); already parses pending bullets and loads ledger IDs | REQ-005, REQ-004 (ADR-side half) | `check_pending_approval_form` and `_load_ledger_ids` exist and cover only the forward direction (checked in Step 2/3); `wc -c` 16691 B, below the 32768 B gate | `tests/tools/test_check_adr_structure.py` | Verified |
| `tests/tools/test_check_adr_structure.py` | Modify | Add valid and invalid fixtures for the reverse-reference check | REQ-006 | Existing per-check test classes and a live-ADR-file test exist (checked in Step 3) | itself | Verified |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Document the new check items and remediation guidance in the checker sections | REQ-007 | Sections `### 10. ADR Structure Check` and `### 14. Issue Inventory Conformance Check` exist and currently list no Part 5 checks (checked in Step 2) | `tests/tools/test_check_docs_quality.py` (docs-quality gate applies) | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Update the two existing tool rows to state the new checks | REQ-007 | Existing rows describe only current coverage (checked in Step 2); `check_tool_descriptions_sync.py` enforces row sync on tool changes (Step 3 fallout) | `tests/tools/test_check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Policy source for the six fields, `AAL-NNN` ascending format, and the removal rule; live content is the smoke-run target — MUST NOT be modified (Out-of-Scope) | REQ-001–REQ-004 |
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Live example of pending bullets citing AAL-021/022/023; confirms the new reverse check passes on current content (checked in Step 2) | REQ-005 |
| `tests/tools/test_run_validation_gates.py` | Pins the gates mapping for `check_adr_structure` (`_ADR_GATES`); must stay green with an unchanged gate mapping — not affected beyond keeping gates unchanged (Step 3 pinned-count hit) | REQ-006 |
| `.github/workflows/governance-docs-consistency.yml` | Runs `tools/check_issue_inventory_conformance.py` in CI and already lists it as a trigger path; no modification needed (checked in Step 2) | REQ-007, CI integration |
| `.pre-commit-config.yaml` | The `adr-structure` hook runs `tools.check_adr_structure`; CI runs all hooks via the `lint` job Pre-commit step; no modification needed (checked in Step 2) | REQ-005, CI integration |

## Acceptance Criteria
- AC-01 (REQ-001): A fixture with a missing required field makes the checker exit 1 at `ERROR`, so the documentation CI run fails on such content.
- AC-02 (REQ-002): A fixture with a duplicate `AAL` ID makes the checker exit 1 at `ERROR`.
- AC-03 (REQ-003): A fixture with an out-of-order `AAL` ID makes the checker exit 1 at `ERROR`.
- AC-04 (REQ-004): A fixture with a recorded-approval entry still listed in Active Items makes the checker exit 1 at `ERROR`.
- AC-05 (REQ-005): A fixture with an active ledger entry not cited by a pending bullet in its named ADR makes the checker exit 1 at `ERROR`, while a bidirectionally consistent fixture passes.
- AC-06 (REQ-006): Every new check class has a valid and an invalid fixture, and the live smoke runs of both checkers report no Part 5 finding on current content.
- AC-07 (REQ-007): `uv run python tools/check_tool_descriptions_sync.py` and the docs-quality gates pass after the documentation updates.

## Tests
- Unit fixtures per new check class — valid and invalid, one violation per fixture, matching the existing `tmp_path` pattern (`tests/tools/test_check_issue_inventory_conformance.py`, `tests/tools/test_check_adr_structure.py`) (REQ-006).
- Live smoke run against the live governance document and live ADR files (both existing live tests stay green; run locally with `-m repo_scan` because the change touches these checkers per `rules/toolchain.md`) (REQ-006, AC-03).
- `rules/toolchain.md` tool gates for `tools/` changes: ruff, mypy on the two changed tool files, bandit, `check_tool_descriptions_sync.py`, `check_tool_descriptions_sync` row sync, `run_validation_gates.py` (REQ-007).

## Documentation Impact
- Required for REQ-007: the governance documentation-checks checker sections (named via `docs/00_index.md`'s Document References by Task table) gain the new check items and remediation guidance; `tools/TOOL_DESCRIPTIONS.md` rows are updated in the same change. No new `docs/` file; `rules/tool-gates.md` needs no row change (existing `docs/` row already applies).

## Assumptions
- New findings are `ERROR` (Blocking), consistent with the existing error classes in both checkers; existing `Warning`-level classes are not changed.
- The checkers' shared base (`tools/_docs_consistency_lib.py`, `tools/_docs_markdown.py`) remains sufficient; no shared-constant or public-API change is planned, so no consumer scan candidates beyond the pinned-count hit recorded in Design.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the `amem010` final-validation-gate content is implemented (its checker-row claims); the dependency Issue is closed in `issues/done/` with no Plan | No Plan exists, so its state cannot be read from Execution Status rows | Confirm at implementation time that the tool-gates row still covers the change; the Issue is closed, so this Plan is not gated | False |

(The Issue's other `不明` — the documentation CI workflow file — is resolved by repository evidence in Step 2: `​.github/workflows/governance-docs-consistency.yml` and the `adr-structure` hook via the CI Pre-commit step; no blocking Unknown remains, so no standalone Unknowns file was filed.)

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_issue_inventory_conformance.py` | Modify | Low (CI checker; consumers are the governance CI job and its test file only) | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_issue_inventory_conformance.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tools/check_adr_structure.py` | Modify | Low (CI checker; consumers are the `adr-structure` hook, CI Pre-commit step, and its test file) | 4 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_adr_structure.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_04_documentation-checks.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 121 | High (100% single author) | not applicable (not rsynced) |

## Design
- **D1 (Path B design decision, narrow `python-design`):** All new checks land in the two existing checkers per ownership boundary instead of a new standalone ledger checker: `tools/check_issue_inventory_conformance.py` is the single-document checker for `governance_03` and owns governance_03-content checks (fields, duplicates, order, approved-but-active entry state); `tools/check_adr_structure.py` already has both data sources in scope (pending bullets + ledger IDs) and owns the cross-file reverse reference. Alternative considered — one new tool — rejected: the Issue instructs extending existing checkers, CI already runs both, and `check_tool_descriptions_sync.py` plus tool-gates rows already cover the existing pair.
- **Predictable fallout check (Step 3):**
  - Module size: `tools/check_issue_inventory_conformance.py` 21436 B and `tools/check_adr_structure.py` 16691 B, both below the 32768 B gate → no split row.
  - Skill size: `routing.md` headroom 8531 B; no instruction-file text is added → not affected.
  - Pinned counts: `tests/tools/test_run_validation_gates.py` pins the `check_adr_structure` gates mapping; the mapping stays unchanged → reference row, not a target row. Existing per-fixture `len(issues) == 1` assertions are not affected because new check classes add separate fixtures.
  - Tool inventory: no tool added or removed; existing `tools/TOOL_DESCRIPTIONS.md` rows are updated → target row.
  - Generated blocks: governance docs are not a generated-reference domain → not affected.
- **Consumer scan:** not triggered — no persisted schema, public API, or shared-constant change; only checker-internal functions gain checks.
- **Severity model:** new findings are `ERROR` so that broken entries fail CI (acceptance criterion); `Warning`-level classes are not altered.
- **Validation quality baseline (Step 5, Path B, run at `4f52946793b23af99166e2b6e91cc144437b0103`):**
  - radon: max CC 11 (`check_vocabulary`, C) in the inventory checker; all other functions A/B — new check functions should stay within `rules/toolchain.md`'s CC guidance.
  - vulture (--min-confidence 80): zero findings on both target tools.
  - bandit (`-c pyproject.toml`): zero findings on both target tools.
  - diff-cover baseline at plan time: no diff lines exist; the suite coverage baseline over `scripts/` is 96.37%; the implementation must reach `--fail-under=90` on its own changed lines per `rules/toolchain.md` section 7. Two pre-existing failing tests (`tests/docs/test_command_docs_sync.py`, `tests/mcp_servers/test_mcp_dispatch_concurrency.py`) are unrelated to these targets.

## Implementation steps
1. **Phase 1: Part 5 checks in the inventory checker**
   - [ ] Add the Part 5 entry parser and checks for field completeness, duplicate IDs, ascending order, and approved-but-active entries as `ERROR` findings (REQ-001, REQ-002, REQ-003, REQ-004; `tools/check_issue_inventory_conformance.py`)
2. **Phase 2: Fixtures for the inventory checker**
   - [ ] Add valid and invalid fixtures per new check class; keep the live-doc smoke test green (REQ-006; `tests/tools/test_check_issue_inventory_conformance.py`)
3. **Phase 3: Reverse-reference check**
   - [ ] Extend `check_pending_approval_form` (or a new check function) so every active ledger entry is cited by a pending bullet in its named ADR, including the ADR-side half of the approved-but-active rule (REQ-005, REQ-004; `tools/check_adr_structure.py`)
4. **Phase 4: Fixtures for the ADR checker**
   - [ ] Add valid and invalid fixtures for the reverse check; keep the live-ADR test green (REQ-006; `tests/tools/test_check_adr_structure.py`)
5. **Phase 5: Documentation and tool-row updates**
   - [ ] Add the new check items and remediation guidance to the governance documentation-checks checker sections (REQ-007; `docs/00_governance/governance_04_documentation-checks.md`)
   - [ ] Update the two tool rows in the tool descriptions (REQ-007; `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit — each phase passes validation alone (checker + its fixtures per phase; docs rows are independent).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/check_issue_inventory_conformance.py` | Unit fixtures + live smoke run | `uv run pytest tests/tools/test_check_issue_inventory_conformance.py`; `uv run python tools/check_issue_inventory_conformance.py` | New fixtures fail per class; live run shows no new Part 5 finding (the pre-existing `MCP-003` error is tracked separately) |
| `tools/check_adr_structure.py` | Unit fixtures + live run | `uv run pytest tests/tools/test_check_adr_structure.py`; `uv run python tools/check_adr_structure.py` | Reverse-reference fixtures pass/fail correctly; live run stays at 3 warnings, no new findings |
| `tests/tools/` targets | Targeted then impact-based suite run | `uv run pytest tests/tools/ -q`, then `uv run python tools/check_test_taxonomy.py` | All green; no pinned-count breaks |
| Both tools (tool gates) | Static gates | `uv run ruff check tools/check_issue_inventory_conformance.py tools/check_adr_structure.py`; `uv run mypy` on each; `uv run bandit` on each | Clean |
| `tools/TOOL_DESCRIPTIONS.md`, governance doc | Gate sync | `uv run python tools/check_tool_descriptions_sync.py`; `uv run python tools/check_docs_quality.py` | Pass |
| diff-cover | Section 7 sequence | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`; `uv run coverage xml`; `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Changed lines ≥ 90% (baseline 96.37% suite coverage) |

## Risks
- **Risk**: The new `ERROR` checks could flag live governance content, failing CI on content this Plan cannot modify (Out-of-Scope) → **Mitigation**: Step 2 confirmed the live Part 5 content passes every new rule (six fields, no duplicates, ascending, Approver/Date `Not recorded`, all three active entries cited by ADR-003 pending bullets); the live smoke run is an acceptance criterion (AC-03).
- **Risk**: The live inventory checker already reports a pre-existing `MCP-003` error, so a plain live run cannot isolate new-check findings → **Mitigation**: validation compares findings against the recorded pre-existing finding at the evidence revision; `MCP-003` remediation stays out of scope.
- **Risk**: A change to the gates mapping would break `tests/tools/test_run_validation_gates.py`'s pinned mapping → **Mitigation**: no gates mapping change is planned; the targeted test is in the validation plan (REQ-006).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Part 5 checks in `tools/check_issue_inventory_conformance.py` | Completed | — | 20261206-184456 | executed through implementation procedures 20261206-171307 seq 01/03/05/06; all gates pass, full suite 17637 passed with 1 pre-existing unrelated failure, diff-cover 95 percent at the 90 threshold |
| 2 | Fixtures in `tests/tools/test_check_issue_inventory_conformance.py` | Completed | — | 20261206-184456 |  |
| 3 | Reverse-reference check in `tools/check_adr_structure.py` | Completed | — | 20261206-184456 |  |
| 4 | Fixtures in `tests/tools/test_check_adr_structure.py` | Completed | — | 20261206-184456 |  |
| 5 | Documentation and tool-row updates (`docs/00_governance/governance_04_documentation-checks.md`, `tools/TOOL_DESCRIPTIONS.md`) | Completed | — | 20261206-184456 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261206-171307_01_tools_check_issue_inventory_conformance.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261206-171307_03_tools_check_adr_structure.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261206-171307_05_docs_00_governance_governance_04_documentation-checks.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261206-171307_06_tools_TOOL_DESCRIPTIONS.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-085939_amem011_approval-ledger-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-164559
- **Evidence revision**: 4f52946793b23af99166e2b6e91cc144437b0103
- **Related target files**: `tools/check_issue_inventory_conformance.py`, `tests/tools/test_check_issue_inventory_conformance.py`, `tools/check_adr_structure.py`, `tests/tools/test_check_adr_structure.py`, `docs/00_governance/governance_04_documentation-checks.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; coverage gap confirmed by `tools/check_issue_inventory_conformance.py` docstring and tests (Step 2) | `tools/check_issue_inventory_conformance.py` | 1 | AC-01 | `tests/tools/test_check_issue_inventory_conformance.py` | Confirmed by repository evidence |
| REQ-002 | Problem; no duplicate-ID check found in either checker (Step 2) | `tools/check_issue_inventory_conformance.py` | 1 | AC-02 | `tests/tools/test_check_issue_inventory_conformance.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; policy `AAL-NNN` ascending rule in Part 5, no order check found (Step 2) | `tools/check_issue_inventory_conformance.py` | 1 | AC-03 | `tests/tools/test_check_issue_inventory_conformance.py` | Confirmed by repository evidence |
| REQ-004 | Problem; Part 5 Rules removal condition with no enforcement found (Step 2) | `tools/check_issue_inventory_conformance.py` | 1 | AC-04 | `tests/tools/test_check_issue_inventory_conformance.py` | Confirmed by repository evidence |
| REQ-004 | ADR-side half: `### Approval Record` match check lives with the existing pending-bullet check (Step 3) | `tools/check_adr_structure.py` | 3 | AC-04 | `tests/tools/test_check_adr_structure.py` | Confirmed by repository evidence |
| REQ-005 | Problem; `check_pending_approval_form` covers the forward direction only (Step 2) | `tools/check_adr_structure.py` | 3 | AC-05 | `tests/tools/test_check_adr_structure.py` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations | `tests/tools/test_check_issue_inventory_conformance.py` | 2 | AC-06 | itself plus the live smoke run | Derived from confirmed evidence |
| REQ-006 | Testing Expectations | `tests/tools/test_check_adr_structure.py` | 4 | AC-06 | itself plus the live smoke run | Derived from confirmed evidence |
| REQ-007 | Documentation Impact | `docs/00_governance/governance_04_documentation-checks.md` | 5 | AC-07 | `tests/tools/test_check_docs_quality.py` | Derived from confirmed evidence |
| REQ-007 | Required Changes (tool row) | `tools/TOOL_DESCRIPTIONS.md` | 5 | AC-07 | `tests/tools/test_check_tool_descriptions_sync.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261206-171307 -->
