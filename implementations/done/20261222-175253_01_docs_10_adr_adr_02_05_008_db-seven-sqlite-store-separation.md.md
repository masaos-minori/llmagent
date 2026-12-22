## Goal
- Rewrite the first `## Implementation Notes` bullet of ADR-008 so it names exactly the three `SQLiteHelper` targets (`rag`, `session`, `workflow`) and states that `eventbus.sqlite` is opened by the Event Bus service's own connection (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Documentation-only row: the lightweight fill of `templates/implementation-procedure.md` applies; no test file and no `scripts/` change.
- The edit is a wording/evidence correction under the ADR Change Protocol (`docs/00_governance/governance_01_documentation-policy.md:362`): the decision does not change, so no `## Approval Record` bullet is written.
- Re-verified at procedure time (evidence revision `becd373bf579`): `DbTarget` has only `RAG`, `SESSION`, `WORKFLOW` (`scripts/db/helper.py:59-64`); the constructor raises `ValueError` for any other string (`:149-150`); the default vec load is `resolved in ("rag", "session")` (`:153`); `scripts/eventbus/db_conn.py::open_db` (`:83`) loads no extension.
- Known pre-existing tension, out of scope: the second `## Implementation Notes` bullet says `recover_corruption()` rejects `workflow` and `eventbus` with `no_recovery_allowed`, but `scripts/db/recovery.py:563-568` returns that only for `workflow` (`eventbus` reaches `unsupported_target`, `:556`). The rewritten first bullet must not state anything that bullet contradicts; the second bullet is not edited. File it as a separate issue.

## Design decisions
- Keep the bullet's order (targets, vec default-load, `load_vec` override) and append one clause for the Event Bus, so the ADR structure check sees the same shape.
- `eventbus` stays in the never-loaded statement only through the Event Bus clause, justified by `open_db()` loading no extension, so INV-08 (`:273`) is unchanged and still accurate.

## Alternatives considered
N/A: single-bullet wording correction; the only other option (editing INV-08 or the second bullet) is out of scope.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`

### Procedure
1. Re-read `scripts/db/helper.py:59-64`, `:149-153`; stop and report if the target set or the vec default changed.
2. Replace the first bullet under `## Implementation Notes` (currently line 369) with the text in Details.
3. Run the validation commands.

### Method
- Edit tool replacement of that one bullet; no other line of the file changes.

### Details
New bullet text:

```markdown
- `SQLiteHelper` resolves one of three targets (`rag`, `session`, `workflow`) to its configured file path and loads the sqlite-vec extension by default only for `rag` and `session`, never for `workflow`; an explicit `load_vec` overrides the default. `eventbus.sqlite` is not a helper target: the Event Bus service opens it through its own connection (`open_db()` in `scripts/eventbus/db_conn.py`), which loads no extension (INV-08).
```

## Compatibility considerations
N/A: documentation-only; no test cites the first bullet's text (ADR citation rows name test functions, not this bullet).

## Security considerations
N/A: documentation-only change, no trust boundary involved.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` for the changed file (ADR structure check `tools/check_adr_structure.py`, ADR reference check `tools/check_adr_reference.py`). Run `git add -N` first only if a new file exists (none here).
- Manual wording check against AC-1 to AC-3: compare the rewritten bullet with `scripts/db/helper.py:59-64`, `:149-150`, `:153`; `rg -n "eventbus" docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` shows no sentence implying a helper-served `eventbus`.

## Completion criteria
- The bullet names exactly `rag`, `session`, `workflow` as `SQLiteHelper` targets (AC-1).
- No sentence in ADR-008 states or implies that `SQLiteHelper` serves `eventbus.sqlite` (AC-2).
- The sqlite-vec default-load statement matches `scripts/db/helper.py:153` (`rag` and `session` only) (AC-3).
- `tools/run_validation_gates.py` passes (AC-4).

## Out of Scope
- The second `## Implementation Notes` bullet (`recover_corruption()` wording), the INV-08 and SHARED-003 verification rows, Approval Record, Decision text, and any code change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the first `## Implementation Notes` bullet per Implementation > Details | Completed | 20261222-215819 | 20261222-215819 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 2 | Run `tools/run_validation_gates.py` for the changed file | Completed | 20261222-215819 | 20261222-215819 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261222-092911_dbaccess001_adr008-helper-target-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-164649_dbaccess001_adr008-helper-target-count.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-175253
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
