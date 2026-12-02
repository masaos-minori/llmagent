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

### Verification findings (2026-12-02)

- Premises confirmed at source at this pass before the edit: line 53 held the plain-text mention of
  `agent_04_03`, the only instance in the file; line 77 already linked to
  `agent_04_03_state-and-persistence-platform-databases.md`; the front matter `related:` key at line 8
  with entries at lines 9-19 did not contain that entry, so the plan's corrected line range is right and
  the earlier 10-20 range was off by one.
- Origin confirmed as the source document: `grep` finds no `AUTO-GENERATED` guard block in this file, and
  `tools/generate_reference_table.py --check` reports no drift, so no generator is modified (`REQ-006`).
- The suspected defect categories were re-checked at this pass: `tools/check_docs_quality.py` reports no
  finding over `docs/`, so joined links, block spacing, and table column counts are recorded as not
  present at the source and nothing was edited for them.
- Gate expectation correction: `tools/check_docs_content_policy.py --strict` exits 1 on one pre-existing
  warning at `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85`, in a file this procedure does not edit
  and unchanged at HEAD; the expectation reads "no findings for the files this procedure edits". The
  non-strict run exits 0.
- Post-edit line drift: after the `related:` insertion the fixed reference is at line 54 and the new
  entry at line 20. The positions recorded in this procedure are the pre-change positions, which is why
  `tools/detect_stale_references.py` reports no finding for an archived procedure.

## Compatibility considerations

N/A: `tests/docs/test_command_docs_sync.py` and `tests/tools/test_check_command_contracts.py` read this file's content and pass unchanged.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` — no findings; every inbound link to `agent_04_03` resolves.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings for the files this procedure edits. `--strict` exits 1 on one pre-existing warning in `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85`, outside the target rows (see Verification findings); the non-strict run exits 0.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-103830 | 20261202-103944 | Gated: plans/done/20261201-192410_dbdocs001_db-canonical-responsibility-model.md phase all - the link points to a document whose canonical-responsibility wording that Plan writes, so this row runs after it. executed at this pass: line 53 converted to the link form used at line 77 and agent_04_03 added to related:; the gate condition was satisfied by the archived dbdocs001 plan (tool reports ready), so the marker records the order the owner chose |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Completed | 20261202-103830 | 20261202-103944 | Gated: plans/done/20261201-192410_dbdocs001_db-canonical-responsibility-model.md phase all - the gates run against the vocabulary that Plan defines. executed at this pass: structure, quality, metadata field policy, reference-table check, the two chapter tests, and the fast gate set plus drift pass; the pre-existing content-policy warning is outside the target rows |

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
