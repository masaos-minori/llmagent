## Goal

Register `tools/check_contract_drift.py` in `tools/TOOL_DESCRIPTIONS.md`, which is the tool inventory the
repository's sync gate checks against the `tools/` directory (REQ-008).

## Scope
**Release unit**: N/A: not part of a release unit

- `tools/TOOL_DESCRIPTIONS.md`: one row in the `## Index` table, and one row in the `## Invocation forms` table
  because the new checker takes flags (`--root`, `--sub-check`).
- No other row is added, edited, or reordered.

## Assumptions
- Row 23 lands first: `uv run python tools/check_tool_descriptions_sync.py` fails when a tool file exists with
  no description row, and when a description names a file that no longer exists, so the row and the file must
  land in the same change.
- The Index table (`tools/TOOL_DESCRIPTIONS.md:61` heading, rows such as `:109` and `:116`) has the shape
  `` | `file.py` | Category | Description | ``; the closest existing categories are "Consistency checker"
  (used by `check_auto_check_inventory.py` at `:109`, `check_component_mandatoriness.py`, and
  `check_docs_consistency.py` at `:116`).
- The `## Invocation forms` table (`:236` heading; the per-domain checker row at `:263`) records flags and
  argument values for tools that take them.
- The plan records a live overlap risk: `tools/TOOL_DESCRIPTIONS.md` is targeted by three Frozen Plans at once
  (this Plan, `plans/20261208-110540_memc006_memory-docs-gate-regen.md`, and
  `plans/20261209-194613_test001_conftest-manifest-coverage.md`). This row appends exactly one row and its text
  depends on no other Plan's row.
- Frozen row 25 cites "`tools/TOOL_DESCRIPTIONS.md` tool table" only, so no stale line citation is inherited.

## Design decisions
- Category "Consistency checker": the tool compares two source-of-truth definitions, which is what that
  category already groups (`check_component_mandatoriness.py` is a three-way drift check).
- One sentence that names all three sub-checks and the blocking behavior, matching the terse style of the
  neighbouring rows; the flag semantics live in the Invocation forms row rather than being repeated here.
- Insert alphabetically among the `check_*` rows (after `check_compat_shims.py`-style entries and before
  `check_docs_*`), following the existing ordering of the Index table rather than appending at the end.

## Alternatives considered
- Add only the Index row and omit the Invocation forms row — rejected: `check_docs_consistency.py` and
  `check_compat_shims.py` each carry an Invocation forms row for their flags, and a checker with two flags
  hidden in a one-line description is the drift `tools/check_tool_descriptions_sync.py` is meant to prevent.
- Create a new "Contract drift" category — rejected: the Index categories are coarse groupings, and a
  single-tool category fragments the table.
- Document the tool only in `docs/` — rejected: `tools/TOOL_DESCRIPTIONS.md` is the inventory the sync gate
  reads; `docs/` is not a substitute (rows 26-28 cover the other registration tables).

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`
### Procedure
- Add one Index row: `` | `check_contract_drift.py` | Consistency checker | Three deterministic drift
  sub-checks: `config/tool_catalog.toml` `owned_tools` versus each server's `TOOL_LIST`, `config/*.toml` keys
  versus DTO fields, and artifact writer payload keys versus reader key sets; names the mismatched key and both
  source files, exits 1 on drift, and runs in the CI `lint` job (mapping source:
  `tools/_contract_manifests.py`) | ``.
- Add one Invocation forms row recording `--root <dir>` (fixture tree, default the repository root) and
  `--sub-check tool_registry|config_dto|artifact_pairs`.
- Run `uv run python tools/check_tool_descriptions_sync.py` and confirm it reports no missing-row or
  stale-description finding.
### Method
Two table rows inserted; no prose section is added and no existing row is edited.
### Details
- Keep every cell on one physical line: the Index table is parsed by other tools, and a wrapped cell breaks the
  row shape.
- Escape any `|` inside a cell (the union-style separator) with `\|`.
- The row must name the tool exactly as its filename, `check_contract_drift.py`, because
  `tools/check_tool_descriptions_sync.py` matches on basename.

## Compatibility considerations
- Documentation-only change to a 198 KB inventory file; it is not size-gated by
  `tools/check_skill_size.py` (that gate covers `skills/`, `rules/`, `prompts/`, `templates/`, `routing.md`,
  `AGENTS.md`) nor by `tools/check_module_size.py` (which measures `.py` files).
- The row must not be added before row 23 exists, or the sync gate reports a description with no tool file.
- `docs/20_deployment/deploy.sh`-based deployment syncs `tools/` and its docs; the doc row and the tool land in
  the same commit.

## Security considerations
N/A: documentation-only change.

## Rollback considerations
N/A: remove the two rows together with the tool file (row 23) and the gate rows (rows 26-28, 34), so no table
advertises a tool that is absent.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Tool inventory sync | `uv run python tools/check_tool_descriptions_sync.py` | no finding for `check_contract_drift.py` |
| Inventory lookup | `uv run python tools/find_tool.py contract drift` | prints the new row's line |
| Table shape | `uv run python tools/check_docs_quality.py` (docs gate) is not applicable; confirm the rows are single-line with the column count matching the header | clean |
| Auto-check inventory | `uv run python tools/check_auto_check_inventory.py` | no documented-but-absent finding |

## Completion criteria
- `tools/check_tool_descriptions_sync.py` reports no drift for the new tool.
- The Index row names all three sub-checks and the exit-1 behavior, and the Invocation forms row records both
  flags (AC-008).
- Exactly two rows are added.

## Out of Scope
- `tools/check_contract_drift.py` (row 23).
- `rules/tool-gates.md` (row 26), `docs/00_governance/governance_04_documentation-checks.md` (row 27),
  `routing.md` (row 28), `.github/workflows/ci.yml` (row 29), and `tools/_validation_gate_defs.py` (row 34).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the Index row | Completed | 20261210-015418 | 20261210-015418 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; all six registration edits green (sync, inventory, gate drift 54 mapped, docs gates); Invocation forms row placed in the Domain Documentation Consistency Checkers table per the procedure citation; ROUTING_GATES patterns widened to scripts/mcp_servers/** because the Phase 4 mapping covers all ten catalog servers; tool-gates trimmed by comparable size to stay under the 20480 B ceiling |
| 2 | Add the Invocation forms row | Completed | 20261210-015418 | 20261210-015418 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; all six registration edits green (sync, inventory, gate drift 54 mapped, docs gates); Invocation forms row placed in the Domain Documentation Consistency Checkers table per the procedure citation; ROUTING_GATES patterns widened to scripts/mcp_servers/** because the Phase 4 mapping covers all ten catalog servers; tool-gates trimmed by comparable size to stay under the 20480 B ceiling |
| 3 | Run the sync and inventory gates | Completed | 20261210-015418 | 20261210-015418 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; all six registration edits green (sync, inventory, gate drift 54 mapped, docs gates); Invocation forms row placed in the Domain Documentation Consistency Checkers table per the procedure citation; ROUTING_GATES patterns widened to scripts/mcp_servers/** because the Phase 4 mapping covers all ten catalog servers; tool-gates trimmed by comparable size to stay under the 20480 B ceiling |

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
- **Requirement ID**: REQ-008 (register the new checker in the tool tables)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
