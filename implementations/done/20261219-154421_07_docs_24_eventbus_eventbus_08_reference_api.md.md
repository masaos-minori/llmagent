## Goal

Refresh the guarded `eventbus-class-function-reference` block so it reflects the replaced helper
(`REQ-001`, `REQ-009`, `AC-009`).

## Scope
**Release unit**: window-semantics-contract

- In scope: `docs/24_eventbus/eventbus_08_reference_api.md` — the guarded block, written by the
  generator only.
- Out of scope: the manifest entry (row 8), which the same generator run writes first.

## Assumptions

- The block is rendered from `registry/manifests/eventbus_api.yaml`, so this file is never edited by
  hand: `tools/check_docs_structure.py` and the generated-block gate fail on a hand-edited block.
- The generator takes the entries in source definition order, so the row at line 139 is replaced by
  the row for `get_window_avg` (new) and a row for `reset_window_state` (new) is added before
  `get_counter_value` at line 140.

## Design decisions

N/A: regeneration, no editorial choice.

## Alternatives considered

N/A: hand-editing is not allowed inside the guard comments.

## Implementation
### Target file
`docs/24_eventbus/eventbus_08_reference_api.md`

### Procedure
1. After rows 1 and 8 are in the working tree, run
   `uv run python tools/generate_reference_table.py --type eventbus --manifests`, which rewrites the
   guarded block (`docs/24_eventbus/eventbus_08_reference_api.md` lines 45-150) from the regenerated
   manifest.

### Method
Expected change inside the guard comments, at line 139:
```
| `scripts/eventbus/route_helpers.py` | `get_window_avg` | `def get_window_avg(hist) -> float \| None` | Return the average observation added since the previous read of `hist`. |
|  | `reset_window_state` | `def reset_window_state() -> None` | Clear every window baseline. |
```
The signature pipe is escaped by `escape_table_cell` (`tools/_contract_manifests.py` line 274), so
the committed row reads `-> float \| None`. The summary text comes from the docstrings written by
row 1, so the block is the generator's output, not the wording above; run the generator and commit
what it writes.

### Details
- Keep the guard comment lines 45 and 150 and the intro line 46 unchanged.
- Corrected in the execution cycle: the generator writes the summary from the first docstring line, so
  the landed row for `reset_window_state` reads "Clear every window baseline so the next read starts a
  new window." rather than the wording above, and `hist` appears as ``hist`` because that is how the
  docstring quotes it. Both are the generator's output, which is what the row must commit.

## Compatibility considerations

The block is the only content change; the rest of the document is not touched, and the file stays
well inside the 65536 B `check_docs_structure.py` limit (18242 B plus two rows).

## Security considerations

N/A: generated table content.

## Rollback considerations

N/A: revert the commit together with the release unit, including the manifest row.

## Validation plan

- `uv run python tools/generate_reference_table.py --check` — no drift for the eventbus domain after
  regeneration (`AC-009`).
- `uv run python tools/check_docs_structure.py docs/24_eventbus/*.md` and
  `uv run python tools/check_docs_quality.py` — pass.
- `tests/tools/test_generate_reference_table.py` — pass (the row this document is covered by).

## Completion criteria

- `AC-008` and `AC-009` hold: the block matches the regenerated manifest, which matches the code.

## Out of Scope

- The manifest (row 8); the helper implementation (row 1); the health document (row 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the guarded block with the generator | Completed | 2026-12-19 | 2026-12-19 | `REQ-001`, `REQ-009`; ran `uv run python tools/generate_reference_table.py --type eventbus --manifests` after rows 1 and 8; landed rows 139 (`get_window_avg`) and 140 (`reset_window_state`), before `get_counter_value` at 141; guard comments 45 and 150 and intro line 46 unchanged |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-19 | 2026-12-19 | `generate_reference_table.py --check` no drift; `check_docs_structure.py docs/24_eventbus/*.md` pass; `check_docs_quality.py` pass; `tests/tools/test_generate_reference_table.py` 34 passed; file 18384 B against the 65536 B limit |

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
- **Requirement ID**: `REQ-001`, `REQ-009`, `AC-008`, `AC-009` (the generated reference row reflects the replaced helper; no hand-editing of the guarded block)
- **Source issue**: issues/done/20261219-100836_hbthr001_eventbus-health-uses-lifetime.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-154421
- **Related target files**: `docs/24_eventbus/eventbus_08_reference_api.md`
