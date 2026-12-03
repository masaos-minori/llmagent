## Goal

Update the two governance entries with the implementation and test evidence, and register the `Needs confirmation` marker for the unapproved recurrence step value (REQ-014, REQ-015; AC-09).

## Scope
**Release unit**: evidence and governance

## Assumptions

- The entries change only after the engine and its contract test exist (Plan rows 7 and 21), because both entries are document-code-mismatch entries whose evidence is the implementation and the passing test.
- SHARED-004's own Recommended Action says the entry is removed once the state-aware retention and its test exist and INV-21 is verified (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:211-212`), so this row either records that evidence in the entry or removes the entry, whichever the maintainer's convention requires at the time; the entry is not left stating an implementation that now exists.
- SHARED-005 stays open for the recurrence step: the period values are approved, the step value is not (UNK-001, non-blocking), so the entry keeps the open part and points at the `Needs confirmation` entry.
- `NC-005` is the next free entry ID (`NC-004` is the last entry today, at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:406`). Post-execution citation note: after NC-005 is added the checker finds the token at the SHARED-005 cross-reference line rather than inside the cited NC-004 range, which is the expected result of adding a new entry at the end of Part 2.

## Design decisions

- The new entry carries the fields the inventory checker requires for an active entry — `Assigned To`, `Resolution Target`, and `Last Reviewed` (`tools/check_needs_confirmation_inventory.py:363-409`) — in the field shape the existing entries use (NC-004 at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:386`), so the entry passes the checker without a suppression.
- The entry states the question and points at the memory specification line that says the periods are undecided, rather than restating a numeric value, because `skills/DESIGN.md` "No concrete configuration values" forbids copying a configuration value into a design document; the number lives in `config/agent.toml` (Plan row 6).
- No sentence in this file claims a number of required fields, since `tools/check_needs_confirmation_inventory.py` reports a declared field count contradicted by the actual list.

## Alternatives considered

- Closing SHARED-004 and recording the recurrence step inside it: rejected, the step is a separate unresolved question and the entry's own Resolution Target is met only by the implementation and the verification.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Update SHARED-004 (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:194`) with the implementation and test evidence: the engine module, the contract test module, and the INV-21 coverage row updated by Plan rows 26 and 27; then follow the entry's Recommended Action.
- Update SHARED-005 (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:214`) so the periods and defaults are recorded as approved configuration, with the recurrence step left unresolved and cross-referenced.
- Add the `Needs confirmation` entry (`NC-005`, new) in Part 2 with the fields the checker requires, naming the memory specification as the source file, the section that states the periods are undecided, the question about the recurrence step value, the required action, and `Status: open`.

### Method

- Entry text only; no change to the document structure, the part headings, or other entries.

### Details

- The live governance file is the inventory source the test reads (`tests/tools/test_check_needs_confirmation_inventory.py:41`), so the entry shape is checked against the file itself, not against a fixture.
- Entry counts are not asserted by tests, so no count claim is added here.
- Adversarial verification finding (2026-12-03): SHARED-004 was updated with the implementation and test evidence rather than removed, which is the other branch of the procedure's Completion criteria. Removal is not executable in this change set: the entry is cross-referenced from `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:375` (Known Deviations) and from `tests/tools/test_legacy_memory_surface_inventory.py:11`, neither of which is a Plan target row for that reference, and its Resolution Target is met only for the retention half, since INV-21 is Partial until the memory-model scope is verified. The entry stays open for that half.
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` is 41041 B against its recorded ceiling of 42172 B (`tools/_docs_size_exceptions.py:222`), so the headroom is 1131 B. A `Needs confirmation` entry of the size the checker's required fields produce is larger than that (NC-004 at `docs/00_governance/governance_03_issue-and-uncertainty-management.md:406-427` is 1578 B), so the ceiling must be re-accepted with a dated comment naming the procedure; `tools/_docs_size_exceptions.py` is not a Plan target row, so re-accepting the ceiling is a `Needs confirmation` item for the maintainer. Maintainer decision (2026-12-03): re-accepting the ceiling is authorized for this procedure. Step 3b correction: the file is not at its ceiling, and `NC-004` is the last entry at `:406`, not `:386`.

## Compatibility considerations

- Other entries are unchanged; the cross-reference from SHARED-005 to the new entry is the only link added.

## Security considerations

N/A: governance record only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Needs-confirmation inventory | `uv run pytest tests/tools/test_check_needs_confirmation_inventory.py`, `uv run python tools/check_needs_confirmation_inventory.py` | Pass; the new entry carries `Assigned To` and `Resolution Target` |
| Stale references | `uv run python tools/detect_stale_references.py` | No finding for the entries' file and line references |
| Docs gates | `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria

SHARED-004 records the implementation and test evidence or is removed per its Recommended Action, SHARED-005 records the approved values and keeps the unresolved recurrence step, and the new `Needs confirmation` entry passes the inventory checker.

## Out of Scope

- The numeric values themselves, which live in `config/agent.toml` (Plan row 6).
- The ADR Approval Record and the coverage row, which are Plan rows 1, 26, 27.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update SHARED-004 and SHARED-005 with the implementation and test evidence | Completed | 20261203-144755 | 20261203-144755 | Step 1 executed. SHARED-004 records the implementation and test evidence and the open memory-model scope; SHARED-005 records the approved periods with the recurrence step still open. Finding folded: SHARED-004 was updated rather than removed, which is the other branch of the Completion criteria, because it is cross-referenced from the ADR Known Deviations and from tests/tools/test_legacy_memory_surface_inventory.py and its Resolution Target is met only for the retention half. |
| 2 | Register the `Needs confirmation` entry for the recurrence step | Completed | 20261203-144755 | 20261203-144755 | Step 2 executed. NC-005 is registered with the required fields and Status open, and SHARED-005 cross-references it. The value stays unapproved and the entry records that the code default 0 is not an approved decision, which is what UNK-001 required. |
| 3 | Run the inventory checker, the stale-reference checker, and the docs gates | Completed | 20261203-144755 | 20261203-144755 | Step 3 executed. check_needs_confirmation_inventory reports no issues and tests/tools/test_check_needs_confirmation_inventory.py passes 32 tests. The file is 44067 B against the ceiling re-accepted at 44067, above the 43152 size this procedure anticipated because the SHARED-004 evidence was written after that estimate. The gate run reports only the expected new_target_exists finding for this procedure, which declares the test module as new. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | The recurrence step value is unapproved (UNK-001); the marker records the open question, not a decision | No | — |
| 2 | The file has 1131 B of headroom against its recorded size ceiling (41041 B against 42172 B, `tools/_docs_size_exceptions.py:222`), so a new entry of the size the required fields produce fails `tools/check_docs_structure.py` unless the ceiling is re-accepted; that file is not a Plan target row | Yes | 2026-12-03: the maintainer accepted the re-acceptance for this procedure; the ceiling is 44067 with a dated comment naming this procedure, measured after the SHARED-004 evidence was written |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| NC-005 | 2 | Needs-confirmation | Open | maintainer | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-014` (governance evidence for the implementation), `REQ-015` (the unresolved value is registered as `Needs confirmation`)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
