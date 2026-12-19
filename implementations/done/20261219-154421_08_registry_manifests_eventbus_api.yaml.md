## Goal

Regenerate the committed eventbus manifest entry for the replaced helper, because the committed
manifest is the source the guarded doc block is rendered from and `--check` exits 1 when it drifts
from live sources (`REQ-001`, `REQ-009`, `AC-009`).

## Scope
**Release unit**: window-semantics-contract

- In scope: `registry/manifests/eventbus_api.yaml` — the `route_helpers.py` entries, written by the
  generator.
- Out of scope: `docs/24_eventbus/eventbus_08_reference_api.md` (row 7), which the same run
  re-renders; the helper itself (row 1).

## Assumptions

- The generator reads live sources, so the run must happen after `get_window_avg` (new) and
  `reset_window_state` (new) exist in `scripts/eventbus/route_helpers.py`; the private
  `_histogram_totals` (new) is not a public top-level function and is not entered.
- The manifest is byte-stable with no `generated_at` (`tools/_contract_manifests.py`), so the diff is
  the entry change only.
- Entries are grouped by file in source definition order, so the changed entry keeps the position of
  the replaced function and `reset_window_state` (new) follows it.

## Design decisions

N/A: regeneration, no editorial choice.

## Alternatives considered

- Hand-editing the entry: rejected, the generated-block gate compares the committed manifest with
  live sources and the doc block with the manifest.

## Implementation
### Target file
`registry/manifests/eventbus_api.yaml`

### Procedure
1. After row 1 is in the working tree, run
   `uv run python tools/generate_reference_table.py --type eventbus --manifests`, which writes
   `registry/manifests/eventbus_api.yaml` and then re-renders the guarded doc block (row 7).

### Method
Current entry, `registry/manifests/eventbus_api.yaml` lines 476-480:
```
- file: scripts/eventbus/route_helpers.py
  kind: function
  name: get_histogram_avg
  signature: def get_histogram_avg(hist) -> float
  summary: Return the average observation for a Histogram via the public API.
```
Regenerated shape:
```
- file: scripts/eventbus/route_helpers.py
  kind: function
  name: get_window_avg
  signature: def get_window_avg(hist) -> float | None
  summary: Return the average observation added since the previous read of `hist`.
- file: scripts/eventbus/route_helpers.py
  kind: function
  name: reset_window_state
  signature: def reset_window_state() -> None
  summary: Clear every window baseline.
```
Run the generator and commit what it writes; the summary text comes from row 1's docstrings.

### Details
- `kind: function` is unchanged for both entries; nothing else in the file changes.

## Compatibility considerations

No test pins the row count of the eventbus reference table, and no runtime file reads this manifest
(Plan's affected-areas row), so the change is reference-only. `tests/tools/test_generate_reference_table.py`
covers the generator's behaviour.

## Security considerations

N/A: a committed reference data file.

## Rollback considerations

N/A: revert the commit together with the release unit, including the doc block.

## Validation plan

- `uv run python tools/generate_reference_table.py --check` — no drift for the eventbus domain
  (`AC-009`).
- `uv run pytest tests/tools/test_generate_reference_table.py -q` — pass.
- `uv run python tools/check_skills_references.py` — not applicable unless a `rules/` or `skills/`
  reference changes; the generator run touches no instruction file.

## Completion criteria

- `AC-009` holds: the committed manifest matches live sources, and the doc block matches the
  manifest.

## Out of Scope

- The doc block (row 7); the helper implementation (row 1); the health document (row 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest entries with the generator | Completed | 2026-12-19 | 2026-12-19 | `REQ-001`, `REQ-009`; ran `uv run python tools/generate_reference_table.py --type eventbus --manifests` after row 1; in `registry/manifests/eventbus_api.yaml` the replaced entry keeps its position as the first `route_helpers.py` entry, followed by the added `reset_window_state` entry before `get_counter_value`; the same run re-rendered row 7. `registry/manifests/eventbus_route_roles.yaml` was rewritten with no content change. Summary text differs from the Method wording only in the `reset_window_state` row, which is the generator's output from row 1's docstring first line (see row 1 Details correction) |
| 2 | Run the generated-block check named in `rules/tool-gates.md` | Completed | 2026-12-19 | 2026-12-19 | `generate_reference_table.py --check` reports no drift (`AC-009`); `tests/tools/test_generate_reference_table.py` 34 passed; `check_skills_references.py` not applicable, no instruction file touched by the run |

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
- **Requirement ID**: `REQ-001`, `REQ-009`, `AC-009` (the committed eventbus manifest entry is regenerated for the replaced helper; the doc block is re-rendered from it)
- **Source issue**: issues/done/20261219-100836_hbthr001_eventbus-health-uses-lifetime.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-154421
- **Related target files**: `registry/manifests/eventbus_api.yaml`
