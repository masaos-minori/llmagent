## Goal

Regenerate the API manifest so the new public symbols of the retention engine, the registry
write, and the decommission route appear in the committed manifest (REQ-001; AC-8).

## Scope
**Release unit**: retention-core

- Updates `registry/manifests/eventbus_api.yaml` (Plan row 30, generated content).

## Assumptions

- Documents 04, 26, and 27 land before this row runs; the generator reads live source, so a symbol
  that is not implemented yet produces no entry.
- `tools/generate_reference_table.py` maps `eventbus_api` to the whole `scripts/eventbus` package
  (`_MANIFEST_SOURCES`, `:511`, entry `:528`), so no generator change is required.

## Design decisions

- Regenerate only; the manifest is derived from source docstrings and signatures, so the summaries
  of the new symbols must come from well-written docstrings in documents 04, 26, and 27 rather than
  from hand-written manifest text.
- Run with `--type eventbus` so no other domain's manifest changes in this commit.

## Alternatives considered

- Deferring the regeneration to a separate cleanup commit — rejected: `generate_reference_table.py
  --check` is a pre-commit and CI gate, so a code commit without its manifest fails the gate.

## Implementation
### Target file
`registry/manifests/eventbus_api.yaml`

### Procedure

- Run `uv run python tools/generate_reference_table.py --manifests --type eventbus` and commit the
  regenerated file.
- Confirm entries appear for the new public functions of `scripts/eventbus/retention.py` (document
  04), and that the changed signatures of `scripts/eventbus/delivery_repo.py` and
  `scripts/eventbus/admin_route.py` (documents 26-27) are reflected in their existing entries.

### Method

- Generator output only; no manual YAML edits.

### Details

- Entries carry `file`, `kind`, `name`, `signature`, and `summary`; a docstring that omits an Args
  section renders an empty summary and reads as an undocumented symbol in `docs/24_eventbus/eventbus_08_reference_api.md`.

## Compatibility considerations

- Other Frozen Plans regenerate the same file for their own ADR rows (adrr007-adrr009); rebase rather
  than overwrite and re-run the regeneration after each merge (Plan Assumptions).

## Security considerations

- N/A: generated artifact.

## Rollback considerations

- N/A: revert the commit together with documents 04, 26, and 27.

## Validation plan

- `uv run python tools/generate_reference_table.py --check --type eventbus`
- `uv run python tools/check_docstrings.py`
- `uv run pytest tests/eventbus/test_eventbus_route_registry.py -q`

## Completion criteria

- AC-8: the committed manifest lists every new EventBus public symbol with its real signature and a
  non-empty summary, and reports no drift against the live package.

## Out of Scope

- The route-role manifest (document 29) and the rendered reference table (document 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the API manifest with the eventbus-scoped generator run | Completed | 20261129-103411 | 20261129-103411 | Implemented and validated 2026-11-29: targeted eventbus pytest plus ruff/mypy/bandit/module-size/lint-imports and manifest parity checks. |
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
- **Requirement ID**: `REQ-001` (approved registry and its write and decommission paths)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `registry/manifests/eventbus_api.yaml`
