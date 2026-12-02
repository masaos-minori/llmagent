# Implementation Procedure: scripts/shared/tool_registry.py

## Goal
- Docstring text only: remove the dated implementation-history sentences from the module docstring and replace the
  stale fixed self line-number reference with a symbol reference (`REQ-005`, `REQ-002`, `REQ-007`). No behavior
  change and no `check_docstrings.py` format change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlaps on this file with `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md` and
  `plans/20261202-144241_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md`:
  compatible, sequencing dependencies. The routing-authority plan's row on this file already removes dated history,
  deprecation, and zero-caller commentary from the docstring, so the history wording here is likely already gone and
  this row becomes a verification-only no-change. `tooldef001` removes the `description` / `input_schema` fields and
  the class-docstring paragraph that contains the stale `:52` reference; if it lands first, `REQ-002` for this file
  is satisfied by that removal.
- Corrected evidence (re-verified 2026-12-02): the dated sentences are the module docstring's `:13-14`
  (`2026-09-02`) and `:15` (`2026-08-25`), not `:5` and `:18` as the Issue stated; the fixed self line-number
  reference is at `:52` (`see scripts/shared/tool_registry.py:233`), and line 233 is a blank line, so the reference
  points to no construct.
- No behavior target: Path A, so the complexity, dead-code, and security-tool thresholds are `N/A: no Python target`
  (Plan Tests).
  Step 1 re-verification 2026-12-02 against the current file: both defects were already removed by the executed
  preceding plans, so this cycle is a verification-only no-change with no file modified. The module docstring has no
  dated history sentence (`2026-09-02` / `2026-08-25` absent; the routing-authority plan's rewrite replaced them with
  the ADR-003 Decision Detail #15 / INV-04 reference and the drift-detection role wording) and no fixed line-number
  reference (`rg -nE ':[0-9]{2,3}\b'` is empty). The `ToolDefinition` class docstring paragraph that contained the
  stale `:233` self reference no longer exists in that form; the current text cites
  `shared/tool_routing_validation.py` by symbol. Format preserved: first docstring line is the file path
  (`check_docstrings.py` pass). Governance file read only, not modified (`REQ-005`).

## Design decisions
- Replace the stale line-number reference with the symbol name of the construction site rather than a new line
  number, consistent with `REQ-002` for the other target files.

## Alternatives considered
N/A: editorial pass on docstring text; no design alternative.

## Implementation
### Target file
`scripts/shared/tool_registry.py`

### Procedure
- Re-run the Step 2 searches on this file and record which confirmed defects remain (step 1).
- Remove the dated history sentences from the module docstring and replace the `:52` fixed self line-number
  reference with a symbol reference (step 2).

### Method
- Read `docs/00_governance/governance_03_issue-and-uncertainty-management.md` to bound what history wording
  governance requires before removing anything (`REQ-005`); do not modify it.
- Name the construction site by symbol, not by line number; confirm the symbol still exists in the file at
  implementation time before writing the reference.

### Details
- Keep the `check_docstrings.py` format: the module docstring's first line stays the file path and the docstring
  structure is unchanged apart from the removed sentences (`REQ-005`, AC-004).
- No contract term, state code, error code, or classification is altered.

## Compatibility considerations
- The corrected docstring must stay consistent with the routing-authority plan's row on this file (drift-detection
  role wording) and with `docs/22_mcp/mcp_03_02_tool-registry.md`'s field contract.
- Documentation outside this Plan's four target files is not changed; `docs/00_index.md`'s task-scope mapping
  requires no other documentation update (Plan Documentation Impact).

## Security considerations
N/A: docstring text only, no behavior change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py` — pass, docstring format preserved (Validation plan row for this file,
  REQ-005).
- `uv run pytest tests/shared/test_tool_registry.py tests/shared/test_tool_registry_counts.py` — pass unchanged;
  cited as evidence only, no test additions (Plan Tests).
- `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` — pass for the
  changed file (`rules/tool-gates.md`, REQ-007).
- Before/after search: `rg -n ':[0-9]{2,3}\b' scripts/shared/tool_registry.py` — no fixed line-number reference
  remains (REQ-002, AC-002).

## Completion criteria
- The module docstring has no dated history sentence and no fixed line-number reference (AC-002, AC-004).
- No contract term, state code, error code, or classification was altered (AC-004).
- The registry contract tests pass unchanged and all validation commands pass (AC-005).

## Out of Scope
- Any behavior change to `ToolRegistry`, `ToolDefinition`, or `get_server_for_tool()`.
- Removal of `description` / `input_schema` (`tooldef001`).
- The deleted-config-key wording (`stalekeydocs001`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-184500 | 20261202-185000 | Re-verification: dated history sentences and the :52 self line-number reference already removed by the preceding routing-authority plan; verification-only no-change, no file modified. |
| 2 | Add or update tests per Validation plan | N/A | — | — | no new test required; impact-based run of existing tests only |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-185000 | 20261202-185500 | check_docstrings.py pass (no new violations), tests/shared/test_tool_registry.py + test_tool_registry_counts.py 16 passed unchanged, check_docs_content_policy.py pass (pre-existing out-of-scope warning at 22_mcp/mcp_04_03:85), run_validation_gates.py pass. After-search for ':[0-9]{2,3}' empty. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | the documentation change is other rows of the Plan |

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
- **Requirement ID**: `REQ-002` (stale self line-number reference at `:52`), `REQ-005` (dated history sentences),
  `REQ-007` (format preservation and gates)
- **Source issue**: `issues/20261201-180802_editdocs004_docs-editorial-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-143154_editdocs004_docs-editorial-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-155044
- **Related target files**: `scripts/shared/tool_registry.py`
