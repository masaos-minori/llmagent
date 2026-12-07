## Goal
Remove the closed Known Issue entry for the missing Writer and the two sentences elsewhere in the document that point to it, keeping the NC-004 entry (REQ-008). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
One entry block and two cross-references in one document.

## Assumptions
- The Plan's phases apply in order, so the documents are edited after the code and scripts they describe exist.
- Current behavior to state: the Audit Writer is a separate process (`scripts/audit_store/writer_main.py`) that is the only writer of audit.sqlite, serves a Unix domain socket at a fixed path, authenticates callers by kernel peer credentials against an allow-list, queues appends in a bounded queue and answers a typed queue-full reply when it overflows, acknowledges an event only after its commit, and refuses to start on a missing, drifted or corrupt store without migrating or recreating it; its own settings are in `config/audit_writer.toml`; it starts before the Event Bus and the Agent and stops after them; the audit query interface is still not implemented (NC-004).
- The identifier of the closed Known Issue is written as plain text in this document so a stale-reference check does not read it as a live path.
- The entry's own Recommended Action says to remove it once the Writer exists; the query interface stays tracked by NC-004.
- The frozen intent-before-dispatch Plan (id `auditsql004`) added Needs Confirmation items to this document (its code landed); they are different entries and stay. Re-read the file before editing.
- The document has generated or checked structure (the docs gate reads it): keep entry order and headings, and run the documentation checkers after the removal.

## Design decisions
- Delete the whole entry block; reword the two cross-references (one in a Known Issue that says no Writer exists, one in a statement that no audit-side read path can answer) so they state the remaining fact (the query interface is not implemented, NC-004) without the closed identifier.

## Alternatives considered
N/A: the Plan prescribes documenting the running Writer in current-behavior wording.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`
### Procedure
1. Re-read the file. Delete the Known Issue block titled for the missing Audit Writer process (from its heading through its Resolution Target line).
2. Reword the cross-reference that says the audit store has no implementation (near the memory and database items) and the statement near the end that no audit-side read path can answer for a call, keeping the NC-004 reference and dropping the closed identifier.
3. Check that the document's index or summary lists, counts or tables that name Known Issues still match the removal.

### Method
Delete one block and edit two sentences; leave every other entry.

### Details
- A search for the closed identifier in this document must return no match afterwards; NC-004 must still be present.

## Compatibility considerations
N/A: prose only; links and front matter are preserved.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py`, `uv run python tools/check_docs_structure.py docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `uv run python tools/check_needs_confirmation_inventory.py`.
- `rg -n -e "SHARED-009" -e "NC-004" docs/00_governance/governance_03_issue-and-uncertainty-management.md` shows NC-004 and no closed identifier.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`; `git diff` shows only the named edits.

## Completion criteria
- The closed Known Issue entry and its two cross-references are gone and NC-004 remains (REQ-008).
- The governance checkers pass and only the named edits changed (REQ-008).

## Out of Scope
- Any other Known Issue or Needs Confirmation entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | validated: ruff, mypy, bandit, lint-imports, targeted tests, full suite (1 inherited failure outside this plan), diff-cover 98% |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261207-110826 | 20261207-110826 |  |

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
- **Requirement ID**: REQ-008 (remove the closed Known Issue and keep NC-004)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
