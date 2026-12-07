## Goal
Make the audit-persistence failure a member of the closed `error_code` registry, so the shell's audit-failure code is a registry name rather than a local spelling (REQ-009).

## Scope
**Release unit**: N/A: not part of a release unit

One added member of an existing frozen union. No schema, no migration, no new vocabulary module.

## Assumptions
- `ERROR_CODES` is the frozen union at `scripts/audit_store/events.py:63-101` and `validate_event()` refuses a code outside it (`scripts/audit_store/events.py:264-271`), so a shell code that is not a member cannot be persisted.
- `error_code` is a contract vocabulary, not a persisted CHECK constraint (`scripts/audit_store/ddl.py`), so adding a member needs no schema work (plan Assumptions).
- The shell module must not define a local code set (REQ-009), so the shell document keeps its own subset only for the codes it can report and reads the registry for membership.
- The plan's other Shell plans in this batch already add members to the same union: `plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` row 2 adds the execution codes. Both rows are additive on the same frozen union, which is why the Step 8b overlap judgment recorded them as compatible.

## Design decisions
- The registry keeps one member per distinct condition. This row adds the name for a Writer that cannot be reached at append time; the sibling plan's name for a refused persist is a different condition (the write landed and only the record failed), so both names stay distinct rather than being merged.
- The member is added to the existing sorted union in place, keeping the comment style that records which consumer registered each name.

## Alternatives considered
- Let the shell module define `audit_unavailable` (new) locally: rejected, because REQ-009 states no shell module defines a code set and `validate_event()` would refuse the value at append.
- Reuse `unexpected_error` for a refused append: rejected, because AC-8 requires the caller to see the audit failure as its own code, and AC-9 requires the name to be a registry member.

## Implementation
### Target file
`scripts/audit_store/events.py`
### Procedure
1. Add `audit_unavailable` (new) to `ERROR_CODES` (`scripts/audit_store/events.py:63-101`), keeping the union sorted and the existing comment shape that names the consumer that registered the value (REQ-009).
2. Do not add a persisted constraint or a CHECK clause: the contract module is the validator, and the store keeps `error_code` as a text column (plan Assumptions).
3. Keep the comment that names the consumer: the shell call boundary is the emitter for this member, so the comment states that the shell document's subset reads it.

### Method
One additive member of an existing frozenset; no signature, no call-site, and no storage change.

### Details
- `validate_event()` needs no change: it checks membership in the live set, so the new member is accepted as soon as it is in the union.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
- `tests/audit_store/test_events.py` (Plan row 8)
  - Procedure: `test_error_codes_accept_every_enumerated_value` (`tests/audit_store/test_events.py:49-51`) iterates the live set, so the new member is covered by the existing test; add one explicit assertion that `audit_unavailable` (new) is a member of `ERROR_CODES` and that `validate_event()` accepts it, because a dynamic iteration alone cannot show the member was added on purpose (REQ-009, AC-9).
  - Validation: `uv run pytest tests/audit_store/test_events.py -q`.

## Compatibility considerations
- The consumer scan found no test pinning the contents of `ERROR_CODES`; the dynamic iteration test keeps passing with the added member, and the new explicit assertion is added in the companion.
- `tests/mcp_servers/test_audit_redaction.py` must keep passing unchanged (REQ-012, Tests section), so the change stays additive.
- The two Shell plans that add members to the same union must not rename each other's values; the naming condition is recorded in the Blocker Log.

## Security considerations
- A registry code is what keeps raw exception text and secrets out of a persisted record and out of the response (AC-8, AC-9); the trust boundary statement is in `docs/91_security/security_01_architecture-and-trust-boundaries.md`.

## Rollback considerations
N/A: remove the added member; the shell call boundary and the companion assertion both read it, so the rollback is the whole unit.

## Validation plan
- `uv run ruff check scripts/audit_store/events.py`, `uv run mypy scripts/audit_store/events.py`.
- `uv run pytest tests/audit_store/test_events.py -q`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `audit_unavailable` (new) is a member of the closed union, `validate_event()` accepts it, and the explicit assertion names the requirement ID (REQ-009, AC-9).

## Out of Scope
- The shell subset that reports the code (plan row 3).
- The response contract that carries it to the caller (plan row 3, REQ-008).
- The documentation statement of the vocabulary, which is plan row 12.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Additive on the same union the sibling plan extends; the naming condition is in the Blocker Log. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Companion row 8. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation is plan row 12. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The same condition has two names across this batch: this Plan registers `audit_unavailable` (new) for a Writer that cannot be reached, while the typed outcome contract Plan registers audit_persist_failed for a refused persist. Both are additive members, and the plan Assumptions judge them compatible, but the documentation row that lists the codes must state which condition each name answers before the vocabulary is read as one. Needs owner confirmation. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-009
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-174147
- **Related target files**: `scripts/audit_store/events.py`, `tests/audit_store/test_events.py`
