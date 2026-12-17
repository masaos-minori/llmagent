## Goal

Delete the zero-consumer `McpToolProperty` TypedDict (the tail of `scripts/mcp_servers/models.py`)
and drop the `NotRequired` name it orphans from the typing import, so the type layer has no
look-authoritative tool-property shape that contradicts the live model (mcpsrvrev003 REQ-002).

## Scope
**Release unit**: both deletions
Commit together with the `server.py` deletion (seq 01): the Issue defines one action, and a
models.py-only commit leaves the first orphan declaration in the tree (Plan `## Release units`).

- In scope (this document): `class McpToolProperty` and the typing-import name `NotRequired` in
  `scripts/mcp_servers/models.py`.
- Out of this document: `scripts/mcp_servers/server.py` (seq 01); `McpTool` and every other model;
  the `SideEffectClass`/policy type aliases it sits next to; `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
  (unchanged); mcpsrvrev004's future `ToolArgs` alias region (executes after this Plan, per the
  Plan's Step 8b sequencing judgment).

## Assumptions

- Anchors verified at HEAD `b511ef438`: `class McpToolProperty(TypedDict):` at `:278-283` is the
  file tail (283 lines total) with blank separator lines `:276-277` after the end of `McpTool`
  (`:275` = `policy_version: Required[str]`); deleting `:276-283` leaves the file ending at
  `:275`. The typing import `from typing import Any, Literal, NotRequired, Required, TypedDict` is
  `:9`.
- `NotRequired` census re-verified at HEAD (`rg -n "NotRequired"` = 3): the import (`:9`), a
  docstring word at `:257` (prose, not an annotation), and `minItems: NotRequired[int]` (`:283`,
  inside the deleted class). After the class deletion only the import name is unused — ruff F401
  is the post-edit proof (Plan Design decision 3).
- Zero consumers re-verified at HEAD: `rg -n "McpToolProperty" scripts tests docs registry` returns
  only the class line; no `__all__` in `models.py`; star-import and dynamic-string sweeps empty
  (shared sweep with seq 01). The live entry model `McpTool` types `inputSchema` as
  `Required[dict[str, Any]]` and never references the class.

## Design decisions

- Delete, do not export or document: unexported, undocumented, unreferenced, and its shape
  (`type`, `description`, `minItems`) contradicts the JSON Schema fragments `McpTool.inputSchema`
  actually carries; public API would require export + docs first (Plan Assumptions; UNK-02 proceeded
  on the recommended deletion).
- Drop exactly one import name (`NotRequired`), keeping `Any`, `Literal`, `Required`, `TypedDict`
  — they stay used by `McpTool` and the response models (REQ-002).

## Alternatives considered

- Keep the import for future typed tool properties: rejected — an unused import is a standing ruff
  failure or a suppression, both forbidden by AC-4 (no new suppression).
- Replace `McpTool.inputSchema` with a typed property model built on this class: rejected — that is
  a design task out of this Plan's scope (Plan Out-of-Scope: typing `TOOL_LIST` entries with a
  replacement model).

## Implementation
### Target file
`scripts/mcp_servers/models.py`
### Procedure
1. Delete `class McpToolProperty` (`:278-283`) together with the two blank separator lines before
   it (`:276-277`); the file then ends at the `McpTool` last field (`:275`).
2. In the typing import at `:9`, remove `NotRequired`:
   `from typing import Any, Literal, Required, TypedDict`.
3. Run `uv run ruff check scripts/mcp_servers/models.py` (no F401 in either direction) and
   `uv run ruff format --check` on the file.
### Method
Token-anchored edits: `class McpToolProperty(TypedDict):` through end of file; the import line
matched by its exact text. Line numbers are Details for the current HEAD.
### Details

- `McpTool` (through `:275`) and every other model, type alias, and docstring in the file stay
  byte-identical; the docstring word "NotRequired" at `:257` stays (prose, not an import use).
- `tests/mcp_servers/test_models.py` (12 tests) imports the models module without naming the
  deleted class; it is the import-shape regression proof, run after both rows land.

## Compatibility considerations

- Runtime behavior changes zero: TypedDict exists only at type level; nothing imports the class.
- deploy.sh: rsync of a modified existing file; no config key, no service-behavior change.
- No manifest, generated doc, or baseline row names the deleted symbol
  (`tools/check_docstrings_baseline.txt` carries only the file-level row for `mcp_servers/models.py`);
  `generate_reference_table.py --manifests` regeneration is expected empty-diff.

## Security considerations

- N/A: type-layer deletion only.

## Rollback considerations

- Revert the single 003 commit restores the class and the import name together with seq 01's
  deletion; git history holds the class body if a future design needs a starting point (it must be
  redesigned against real `inputSchema` fragments, not restored silently — Plan Risks Residual).

## Validation plan

- After both rows land: `uv run pytest tests/mcp_servers/test_models.py -q` — 12 passed;
  `uv run pytest tests/mcp_servers -q` — 4770 passed 4 skipped, unchanged from post-002 HEAD.
- AC-1 grep: `rg -n "TOOL_SCHEMA_V2_FIELDS|McpToolProperty" scripts tests docs registry` empty;
  `rg -n "NotRequired" scripts/mcp_servers/models.py` reports only the `:257` docstring word.
- Statics: `uv run ruff check scripts`, `uv run mypy scripts/mcp_servers` (scoped, then the full
  `mypy` invocation in the batch gate), `PYTHONPATH=scripts uv run lint-imports` (10 kept),
  `uv run python tools/check_module_size.py` (models.py shrinks), `uv run vulture scripts/
  --min-confidence 80` (no new findings).

## Completion criteria

- The file contains no `McpToolProperty` and no `NotRequired` import name; `rg "NotRequired"` shows
  only the docstring word (AC-1).
- `git diff` shows exactly the class-block removal and the one import line change; `McpTool` and
  the other models are byte-identical (AC-2/AC-4).
- `test_models.py` passes unchanged (12).

## Out of Scope

- `scripts/mcp_servers/server.py` (document seq 01).
- `McpTool` and the policy type aliases above the deleted class.
- All docs files (Documentation Impact: none); mcpsrvrev004's `ToolArgs` alias work (separate plan,
  executes after this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-133755 | 20261217-133755 | McpToolProperty (:276-283 incl. separators) deleted; NotRequired dropped from typing import :9; changed files: scripts/mcp_servers/models.py |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (REQ-005); `test_models.py` is the unchanged regression proof |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-133755 | 20261217-133755 | ruff F401 clean both directions; mypy scripts/mcp_servers clean; test_models.py 12 passed; rg NotRequired = docstring word only; lint-imports 10 kept; module-size OK; vulture 9 findings unchanged; reference tables no drift |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: Documentation Impact is none |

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
- **Requirement ID**: REQ-002 (deletion + import cleanup), REQ-004 (statics), REQ-005 (regression runs)
- **Source issue**: issues/20261214-174003_mcpsrvrev003_delete-unused-schema-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-073131_mcpsrvrev003_delete-unused-schema-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-131111
- **Related target files**: `scripts/mcp_servers/models.py`
