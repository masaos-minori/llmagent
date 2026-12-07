## Goal
Enumerate the closed health reason-code vocabulary with the codes this Plan emits, state the counts as numbers, and state the no-path/no-username rule (REQ-006, REQ-012, AC-5, AC-10).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that owns the health reason-code vocabulary. The document states the rule and points at the code as the definition; it does not define the codes. Documentation-only; no generated block in this file (`grep -c AUTO-GENERATED` = 0).

## Assumptions
- Citation drift: the plan cites `scripts/shared/security/result_dto.py:15-34` for the code definitions. At the current revision the constants are `scripts/shared/security/result_dto.py:16-44` and the closed set is `scripts/shared/security/result_dto.py:47-80`; line 15 is `REASON_OK`. The enumerated vocabulary in this document is at lines 86-91, while the plan's cited lines 20-22 are the section-ownership statement. Reported, not resolved by changing the plan.
- The enumerated table holds 4 codes today (`config_missing`, `server_unavailable`, `half_open_trial_in_progress`, `capacity_critical`), which is the health vocabulary `scripts/shared/mcp_health_contract.py:39-46` defines; after plan row 2 it holds 13 members, so the enumeration gains the 9 prerequisite codes plan row 1 declares that are health members.
- `static_prerequisite_denied` (plan row 1) is not a health vocabulary member, because `REQ-007` keeps a bind refusal distinct from a runtime degradation; the document must state it as a check-level code outside the health vocabulary, not add it to the enumerated table.
- Shellmcp001 enumerates its own codes in the same table and this Plan adds only the prerequisite codes, per the plan Post-freeze overlap judgment; the enumeration is applied in row order.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- Counts have no documented shape in this document today; the producer puts them at the report level (`scripts/mcp_servers/health_response.py`), not inside a capability entry, which is plan row 8's decision.
- This row adds no "Needs confirmation" marker, so `tools/check_needs_confirmation_inventory.py` is not triggered by it; the markers for the unconfirmed deployment settings are plan row 32's.

## Design decisions
- Point at `scripts/shared/security/result_dto.py` as the single definition and enumerate the members, so the document cannot become a second source of code values.
- Keep the capability-entry shape unchanged, so a count stays a report-level number and the round-trip contract plan row 8 keeps its shape.
- State the no-path/no-username rule as an emission rule for codes and counts, which is the rule the test pins enforce (AC-5), rather than as a formatting preference.

## Alternatives considered
- Add every code plan row 1 declares to the enumerated health table: rejected, because `static_prerequisite_denied` is a posture code and adding it would state a health vocabulary the contract does not have, which contradicts `REQ-007`.
- Move the enumeration into the fail-open checklist (plan row 32): rejected, because this document owns the vocabulary and the checklist owns recovery actions.

## Implementation
### Target file
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
### Procedure
1. Add the 9 prerequisite codes plan row 1 declares that are members of the health vocabulary to the enumerated table at `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md:86-91`, one row each with the state it names.
2. State that the enumerated set is defined once by `scripts/shared/security/result_dto.py` and read by `scripts/shared/mcp_health_contract.py`, so the document names the single definition instead of restating values.
3. State that `static_prerequisite_denied` is a check-level code that is not a health vocabulary member, so a startup refusal and a runtime degradation stay distinct (REQ-007).
4. Add the counts rule: counts are numbers reported at the report level, not inside a capability entry (plan row 8).
5. Add the no-path/no-username rule for codes and counts (AC-5).
6. Keep the existing producer-contract and parser-contract sections unchanged, including the display-only reason section.

### Method
Source Markdown edits in an existing document; no generated block, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The enumeration must match the constants plan row 1 declares and the membership decision plan row 2 makes; otherwise the document and the pinned guards in `tests/shared/test_security_result_dto.py` (plan row 21) and `tests/shared/test_mcp_health_contract.py` (plan row 20) disagree.
- `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` (plan row 30) points at this document for the enumeration, so this document must not point back at it.
- Shellmcp001's codes stay in the same table; this row adds members only.

## Security considerations
- The documented no-path/no-username rule is the control that keeps an operational value out of a health body (AC-5, AC-10).

## Rollback considerations
N/A: revert the commit; the document and the vocabulary it enumerates (plan row 1) must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for this document, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The enumerated table lists the health vocabulary including the codes this Plan emits, and the counts and the no-path/no-username rule are stated (REQ-006, REQ-012, AC-5, AC-10).
- `static_prerequisite_denied` is stated as outside the health vocabulary (REQ-007).

## Out of Scope
- The constants and the membership decision (plan rows 1, 2).
- The readiness statement in the `/health` content table (plan row 30) and the recovery actions per state (plan row 32).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Depends on plan rows 1 and 2 landing; the enumeration cannot list members before the set exists. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Documentation-only row, no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | This row is the documentation change. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Citation drift recorded: the plan cites `scripts/shared/security/result_dto.py:15-34` for the code definitions; at the current revision the constants are 16-44 and the set is 47-80, and the enumerated table in this document is 86-91. Needs-Confirmation. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-006, REQ-012
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
