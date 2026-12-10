## Goal
Add the operator recovery requirement for each unavailable static-prerequisite state, with the Needs-Confirmation markers for the deployment settings the repository does not hold (REQ-009, REQ-012, AC-8, AC-10, AC-11).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the fail-open checklist. It states one shell-mcp precondition today and no recovery action per state, so this row adds the per-state recovery items. Documentation-only; no generated block in this file (`grep -c AUTO-GENERATED` = 0).

## Assumptions
- The shell-mcp checklist item is `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md` (backend must be `firejail` and the binary installed); the Firejail section at lines 33-37 points at `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` for installation and configuration. No per-state recovery requirement exists.
- The checklist form is `- [ ]` items; the form stays, so `tools/check_docs_structure.py` Keywords and H1 rules apply to the existing file.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- The markers this row writes must be registered in Part 2 of `docs/00_governance/governance_03_issue-and-uncertainty-management.md` with the next sequential NC id (NC-012 is the highest at the current revision), which is what `tools/check_needs_confirmation_inventory.py` checks.
- Finding recorded 2026-12-10: the NC-012 assumption is stale. The highest Part 2 entry at execution time is NC-018, assigned by plan row 29, which already registers the version policy (`UNK-01`), the capability settings (`UNK-02`), and the host-path mechanism (`UNK-06`) as NC-016, NC-017, and NC-018. The inventory tracks markers per file, so re-marking those three questions in this checklist would need duplicate entries for questions already open; this row points at the existing NC ids and registers only the two questions first stated here: NC-019 (`UNK-03`, Shell service unit location) and NC-020 (`UNK-04`, Landlock runtime support). The tool reports no untracked marker with this shape.
- Shape decision recorded 2026-12-10: the checklist carries one item per prerequisite state, eight items, not eleven. The Procedure's eleven names include four contract check ids (sandbox contract version, option support, version policy, capability support), and the derivation groups those four ids into one prerequisite state, `sandbox_contract` (decision recorded 2026-12-09 in `scripts/shared/mcp_health_contract.py`), so eleven items would name states no reader reports, which this row's Compatibility section forbids. The `sandbox_contract` item names the four checks behind it.
- The unconfirmed settings are `UNK-01` (version policy value), `UNK-02` (Linux capability settings), `UNK-03` (Shell service unit location), `UNK-04` (Landlock runtime support), and `UNK-06` (host-path isolation mechanism). None of them exists in the repository, so the checklist can state only the requirement and the marker; no unit file, deployed path, or host version value is written.
- The probe host's Firejail 0.9.76 is not written into the document (AC-10), and the checklist does not state `--exclude`, `--bind`, or Landlock as the implemented mechanism (`UNK-06` depends on `UNK-04`).

## Design decisions
- One checklist item per state, each naming the state, the precondition the operator must confirm, and the recovery action, so an unrecoverable state is visible in the checklist rather than implied.
- Write Needs-Confirmation markers in place rather than asserting a value, so a reader cannot take an unconfirmed deployment setting as a fact (AC-10, AC-11).
- Point the recovery items at the sandbox contract document (plan row 29) instead of restating the contract, so the checklist stays the recovery owner and the contract document stays the policy owner.

## Alternatives considered
- Write the recovery actions into the per-state vocabulary section (plan row 31): rejected, because that document owns the vocabulary and the plan names this checklist as the recovery owner.
- Record the probe host's values as the recovery baseline: rejected, because AC-10 forbids a deployed or host-derived path and version in a design document, and `UNK-01` has no confirmed value.

## Implementation
### Target file
`docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`
### Procedure
1. Add one checklist item per static-prerequisite state: sandbox contract version, option support, version policy, capability support, executable resolution, CWD policy, command-contract coverage, execution identity, resource limits, dedup readiness, and Audit Writer readiness (REQ-009, AC-8).
2. For each item state the operator action that restores the state and the condition that must be confirmed first, so the item is actionable without a repository value (AC-11).
3. Add the Needs-Confirmation markers for `UNK-01`, `UNK-02`, `UNK-03`, `UNK-04`, and `UNK-06` at the items that depend on them, stating that no setting exists in the repository (AC-10).
4. Register each marker in Part 2 of `docs/00_governance/governance_03_issue-and-uncertainty-management.md` with the next sequential NC id.
5. Keep the existing shell-mcp item at `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md:24` and the pointer at lines 33-37 unchanged; the pointer is extended to name the contract module that plan row 4 creates.
6. Point the recovery items at `docs/22_mcp/mcp_05_02_auth-profiles-and-sandboxing.md` (plan row 29) for the contract and at `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` (plan row 33) for the disabled reason, without restating either.

### Method
Source Markdown edits in an existing document; checklist item form unchanged, no generated block, no new document.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The states this row lists must match the states the derivation produces (plan row 2) and the codes plan row 1 declares; otherwise a checklist item names a state no reader reports.
- `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` (plan row 33) owns the disabled reasons; this document owns the recovery action, so the two must not restate each other.
- The governance inventory is a second target of this row; an inline marker without an inventory entry fails `tools/check_needs_confirmation_inventory.py`.

## Security considerations
- Recovery items describe operator actions, not runtime behavior, so no statement here can weaken the fail-closed contract (REQ-010).
- No deployed path, service unit file, or host version value appears in the document (AC-10).

## Rollback considerations
N/A: revert the commit; the inline markers and the governance inventory entries added by this row must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/check_needs_confirmation_inventory.py`, because this row adds markers.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for this document, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Every unavailable static-prerequisite state has a checklist item with an operator recovery action (REQ-009, AC-8, AC-11).
- The unconfirmed deployment settings carry Needs-Confirmation markers and an inventory entry, and no path, unit file, or version value is written (AC-10).

## Out of Scope
- The contract statement and the option set (plan row 29).
- The vocabulary enumeration (plan row 31) and the disabled reasons (plan row 33).
- The evidence pointer (plan row 34).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Recovery actions for the unconfirmed settings cannot state a value; the service unit location and the isolation mechanism stay Needs-Confirmation. Added the Shell Readiness Recovery section: one checklist item per prerequisite state (8 items, per the recorded shape decision; the sandbox_contract item names the four checks behind it), each naming the condition the operator confirms first and the recovery action. The two markers first stated here are NC-019 (unit location) and NC-020 (Landlock support); the questions already registered by row 29 are pointed at by NC id, not re-marked. No path, unit file, or host version value is written. The Firejail pointer is extended to name the contract module. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Documentation-only row, no test. Documentation-only row, no test. The markers are tracked by tools/check_needs_confirmation_inventory.py, which passes with NC-019 and NC-020 registered in Part 2. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | `check_needs_confirmation_inventory.py` runs because this row adds markers. Readiness-derivation unit; awaiting the end-of-batch full suite and diff-cover. Row checkers pass: check_docs_quality, check_docs_structure on the target file, check_docs_content_policy, check_docs_consistency --domain mcp, check_needs_confirmation_inventory, check_known_deviation_sync, generate_reference_table --check, check_docs_japanese, check_workitem_structure, and detect_stale_references for this document. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | This row is the documentation change, including the governance inventory entries. This row is the documentation change, including the two Part 2 inventory entries that register the markers it writes. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `UNK-01`, `UNK-02`, `UNK-03`, `UNK-04`, `UNK-06` Needs-Confirmation: the version policy value, the capability settings, the Shell service unit location, the Landlock runtime support, and the host-path isolation mechanism are not in the repository, so the checklist can state only the requirement and the marker. Needs-Confirmation. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-009, REQ-012
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`
