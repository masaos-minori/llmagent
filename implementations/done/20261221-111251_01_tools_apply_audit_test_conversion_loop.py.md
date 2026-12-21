## Goal

- Delete `tools/apply_audit_test_conversion_loop.py`, the driver of the audit test-conversion cycle the maintainer closed (Plan REQ-002: remove the five public audit conversion tools).

## Scope
**Release unit**: RU-01

## Assumptions

- Verified at HEAD `d4342e9ef`: the only mentions of this tool are family-internal (its own docstring usage lines 14-17) or historical records; no live consumer exists under `scripts/`, `tests/`, `skills/`, `rules/`, `prompts/`, or `docs/`.
- The only file of this Plan shared with another Frozen Plan is `tools/TOOL_DESCRIPTIONS.md` (row 10): judged compatible with the procaid001 Plan (disjoint rows); recorded in full in the row 10 document.

## Design decisions

- Retire rather than keep: the maintainer statement of 2026-12-21 closed the conversion cycle, so the "use cannot be ruled out" keep condition of `rules/pipeline.md` "Retiring a tool" does not apply (Plan Design).
- Deletion order follows import direction; the driver is deleted first because it invokes the family tools as subprocesses, keeping no live driver pointing at already-deleted tools mid-unit.

## Alternatives considered

- Keep the driver as a reusable conversion aid: rejected — the maintainer statement approved the nine-file retirement (Plan REQ-001).

## Implementation
### Target file
`tools/apply_audit_test_conversion_loop.py`

### Procedure
- `git rm tools/apply_audit_test_conversion_loop.py` inside the single RU-01 commit that also removes the nine `tools/TOOL_DESCRIPTIONS.md` rows (row 10's document).

### Method
- No import or reference cleanup is needed: the whole-word search re-verified at HEAD found no reference outside the retired family and historical records (Plan AC-002).

### Details
- The driver invokes `rename_audit_slot_tests.py` at `tools/apply_audit_test_conversion_loop.py:73`, `normalize_audit_capture_tests.py` at `:74` and `:110`, and `apply_audit_hand_decisions.py` at `:94`; these are subprocess calls, not imports, so deleting this file first leaves no live caller.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` fails between a file deletion and its row removal, so run it only after the whole RU-01 commit lands (Plan RU-01 rationale).

## Security considerations

- N/A: deletion of an inert script; no secrets, network, or production access.

## Rollback considerations

- N/A: revert the RU-01 commit (`tools/TOOL_DESCRIPTIONS.md` "Tool lifecycle" restore path).

## Validation plan

| Target | Strategy | Command | Expected outcome |
|---|---|---|---|
| `tools/apply_audit_test_conversion_loop.py` | Post-unit check | `uv run python tools/check_tool_descriptions_sync.py` | exit `0` (row removed together with the file) |
| Repository | Static gate | `uv run python tools/run_validation_gates.py drift` | exit `0` |

## Completion criteria

- The file no longer exists; a whole-word search for `apply_audit_test_conversion_loop` finds only historical records (`plans/done/`, `issues/done/`, and the `Tool lifecycle` run records); the sync check exits `0` after the RU-01 commit.

## Out of Scope

- Removal of this tool's `tools/TOOL_DESCRIPTIONS.md` row (row 10's document). Any change to the converted tests (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `git rm tools/apply_audit_test_conversion_loop.py` (Procedure) | Completed | — | — | Part of the RU-01 commit |
| 2 | Run the Validation plan checks after the RU-01 unit commit completes | Completed | — | — |  |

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
- **Requirement ID**: REQ-002 (remove the five public audit conversion tools)
- **Source issue**: issues/20261220-122354_auditret001_audit-tools-retire.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-072800_auditret001_audit-tools-retire.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-111251
- **Related target files**: `tools/apply_audit_test_conversion_loop.py`
