## Goal

- State in the `generate_reference_table.py` row of `tools/TOOL_DESCRIPTIONS.md` which domains `--check` accepts and that a print-only domain such as `rag` is rejected (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one table row of `tools/TOOL_DESCRIPTIONS.md` (`:295`).
- Out of scope: every other row of that table; `rules/tool-gates.md`; any `docs/*.md` file.

## Assumptions

- The row's existing wording ("`--check` (optionally with `--type`)") documents the combination as supported, so it must name the exception rather than restate the whole contract.
- Re-verified in this cycle (Step 3a): the row is at `tools/TOOL_DESCRIPTIONS.md:295`, not `:294` as recorded at the frozen revision; the Plan was corrected. `:294` is the `generate_adr_authority.py` row.
- Rows 2 and 3 of the Plan (`tests/tools/test_generate_reference_table.py`, `tests/tools/test_tool_cli_convention.py`) are companions of row 1 and are not touched by this document.
- Overlap judgment (Plan Assumptions, compatible): `tools/TOOL_DESCRIPTIONS.md` is also a target of the memc006 and test001 Plans, which edit other rows of the same table; this document edits only the `generate_reference_table.py` row, so the edits are disjoint and order-independent.

## Design decisions

- Add one clause to the existing row rather than a new row or a new section: the row is already the documented contract for `--check`, and `tools/check_tool_descriptions_sync.py` reads it.

## Alternatives considered

- `N/A: single-commit, text-only change.`

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure

1. In the `generate_reference_table.py` row at `:295`, extend the `--check` clause to name the accepted domains and the `rag` rejection.

### Method

- Single sentence, using the Plan's wording: `--check` accepts the `--type` domains present in `MANIFESTS_BY_DOMAIN` (eight of the nine domains today, `agent_subpackages` included with its empty tuple), and a print-only domain such as `rag` is rejected with exit 2 (`--type rag has no contract manifests`).

### Details

- Keep the row's existing statements about `--check` (writes nothing, exit 1 on drift, runs in CI) unchanged; only the accepted-domain exception is added.
- No count, inventory row, or generated block is touched; the change is comment-and-prose only inside one table cell.

## Compatibility considerations

- `tools/check_tool_descriptions_sync.py` must still pass after the edit; no tool is added or removed and no tool name changes.

## Security considerations

- `N/A: documentation-only change.`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Sync check | `uv run python tools/check_tool_descriptions_sync.py` | pass |
| Gates | `uv run python tools/run_validation_gates.py` | pass for the changed `tools/` file |

## Completion criteria

- The row names the accepted domains and the `rag` rejection, and the sync check passes (AC-4).

## Out of Scope

- `tools/generate_reference_table.py` itself is not modified here; its guard is row 1's document, and this row describes the behavior that document's change creates.
- `rules/tool-gates.md` is not changed: the gate command (`--check`, no `--type`) and the `--type rag` row are unaffected.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the `generate_reference_table.py` row at `tools/TOOL_DESCRIPTIONS.md:295` | Completed | 20261210-212551 | 20261210-212551 | one clause added to the existing --check cell; the other rows untouched |
| 2 | Run `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py` | Completed | 20261210-212551 | 20261210-212551 | check_tool_descriptions_sync.py pass; fast gates pass for the changed tools/ file; the checker's own tests are repo_scan-marked (8 passed when run without the local deselect filter); coverage gate N/A: no scripts/ file changed in this batch |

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
- **Requirement ID**: `REQ-005` (document which domains `--check` accepts)
- **Source issue**: issues/20261210-070304_ci002_reference-table-check-type-rag-keyerror.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-092043_ci002_reference-table-check-type-rag-keyerror.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-191817
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
