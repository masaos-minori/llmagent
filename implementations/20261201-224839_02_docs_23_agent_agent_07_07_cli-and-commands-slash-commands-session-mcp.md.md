## Goal

Fix the one confirmed source editorial defect in this document — the plain file-name reference at line 53 — and add the missing front matter `related:` entry (`REQ-006` fix only confirmed source defects, `REQ-007` link resolution, `REQ-008` `related:` metadata, `REQ-009` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Edit line 53 and the front matter `related:` list (key at line 8, entries lines 9-19).

## Assumptions

- The defect categories the Issue suspected (joined link, command block without a preceding blank line, table column-count mismatch) return no match in the source Markdown of `docs/23_agent/` and `docs/41_db/` (checked 2026-12-01; `tools/check_docs_quality.py` reports no finding), so nothing is edited for them; the searched-and-not-found result is recorded with the change.
- The defect's origin is the source document itself, not generated output: `tools/generate_reference_table.py` is the only aggregate generator under `tools/` and no `AUTO-GENERATED` guard block exists in this file, so no generator is modified.
- The link at line 77 already resolves to `agent_04_03_state-and-persistence-platform-databases.md`; line 53 is made to match that form.

## Design decisions

- Convert line 53 to a link only; the sentence's content is not reworded.
- Add `agent_04_03_state-and-persistence-platform-databases.md` to `related:` so the metadata matches the documents the body links to.

## Alternatives considered

N/A: single-line editorial change; editing the other nine documents the Issue listed would fix defects that do not exist at their source.

## Implementation
### Target file
`docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

### Procedure

1. Replace the plain `agent_04_03` reference at line 53 with the link form used at line 77.
2. Add `agent_04_03_state-and-persistence-platform-databases.md` to the front matter `related:` list.

### Method

- Documentation-only change; the `/jobs` usage code spans that `tests/tools/test_check_command_contracts.py` asserts must not be touched.

### Details

- Record the searched-and-not-found defect categories in the commit message with the change (`REQ-006`).

## Compatibility considerations

N/A: `tests/docs/test_command_docs_sync.py` and `tests/tools/test_check_command_contracts.py` read this file's content and pass unchanged.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` — no findings; every inbound link to `agent_04_03` resolves.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run python tools/generate_reference_table.py` in check mode — pass; no generated block exists in this row.
- `uv run pytest tests/docs/test_command_docs_sync.py tests/tools/test_check_command_contracts.py` — pass unchanged.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.

## Completion criteria

- Line 53 is a link that resolves (`AC-005`, `AC-006`).
- `related:` contains `agent_04_03_state-and-persistence-platform-databases.md` (`AC-007`).
- The searched defect categories are recorded as not present at the source (`AC-005`).

## Out of Scope

- The documents whose suspected defects were not confirmed at their source (`agent_04_01`, `agent_04_02`, `agent_07_10`, `agent_00_document-guide.md`, `db_03`, `db_04`, `db_07`); the refocused structure of `agent_04_03` (the plan's other row); new tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Gated: plans/done/20261201-192410_dbdocs001_db-canonical-responsibility-model.md phase all - the link points to a document whose canonical-responsibility wording that Plan writes, so this row runs after it. |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Pending | — | — | Gated: plans/done/20261201-192410_dbdocs001_db-canonical-responsibility-model.md phase all - the gates run against the vocabulary that Plan defines. |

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
- **Requirement ID**: `REQ-006` (confirmed source defects only), `REQ-007` (link resolution), `REQ-008` (`related:` metadata), `REQ-009` (existing gates only)
- **Source issue**: `issues/done/20261201-173302_dbdocs002_agent-persistence-docs-refocus.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-193712_dbdocs002_agent-persistence-docs-refocus.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-224839
- **Related target files**: `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`
