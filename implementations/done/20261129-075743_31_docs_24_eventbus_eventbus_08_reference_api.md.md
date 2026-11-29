## Goal

Refresh the generated EventBus reference table so it renders the regenerated API manifest
(REQ-001; AC-8).

## Scope
**Release unit**: retention-core

- Updates `docs/24_eventbus/eventbus_08_reference_api.md` (Plan row 31, generated content).

## Assumptions

- Document 30 regenerates `registry/manifests/eventbus_api.yaml` first; this document renders from
  the committed manifest, not from source directly.
- The guarded block is the whole body section under `## Module Class/Function Reference
  (auto-generated)` (`:43`) between `<!-- AUTO-GENERATED: ... -->` (`:45`) and
  `<!-- END AUTO-GENERATED -->` (`:143`).

## Design decisions

- Never edit inside the guarded block: the block is a render target and `--check` fails when it
  drifts from the committed manifest (ADR-015 INV-01).
- Only the block content changes; the document's Front Matter, prose sections, and Keywords section
  stay as they are unless a checker requires a keyword addition.

## Alternatives considered

- Hand-typing the new symbol rows — rejected: the render is derived and a hand-written row is
  exactly the drift the gate reports.

## Implementation
### Target file
`docs/24_eventbus/eventbus_08_reference_api.md`

### Procedure

- Run `uv run python tools/generate_reference_table.py --manifests --type eventbus` (it re-renders
  the guarded block from the committed manifest) and commit the result.
- Confirm the new retention symbols and the ADMIN decommission handler appear in the rendered table.

### Method

- Generator output only; no manual edits to the table rows.

### Details

- If the rendered block pushes the file past the documentation size ceiling, the ceiling entry in
  `tools/_docs_size_exceptions.py` must be re-accepted with a dated comment (document 25 covers the
  three ADR and governance entries; this file's entry is added only if the gate reports it).

## Compatibility considerations

- The block is machine-generated, so a rebase conflict with another Plan's regeneration is resolved
  by re-running the generator rather than merging table rows by hand.

## Security considerations

- N/A: generated documentation of public symbols.

## Rollback considerations

- N/A: revert the commit together with document 30.

## Validation plan

- `uv run python tools/generate_reference_table.py --check --type eventbus`
- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_08_reference_api.md`

## Completion criteria

- AC-8: the rendered table matches the committed manifest with no reported drift, and the new
  retention and decommission symbols are visible to a reader of the reference chapter.

## Out of Scope

- The manifest content itself (document 30) and the endpoint contract prose (documents 13-14).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-render the guarded reference block from the regenerated manifest | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |
| 2 | Run the validation commands in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |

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
- **Requirement ID**: `REQ-001` (approved registry and its new public symbols)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/24_eventbus/eventbus_08_reference_api.md`
