## Goal

Delete the unread per-tool schema vocabulary copy (`TOOL_SCHEMA_V2_FIELDS` and its comment
block) from `scripts/mcp_servers/server.py` and reword the one surviving comment line of the
`MCP_TOOL_SCHEMA_VERSION` block to point at the real field-set owner, changing no behavior
(mcpsrvrev003 REQ-001).

## Scope
**Release unit**: both deletions
Commit together with the `models.py` deletion (seq 02): the Issue defines one action ("delete the
two declarations, rewrite the surviving comment"), and a server.py-only commit leaves the second
orphan declaration in the tree (Plan `## Release units`).

- In scope (this document): the `TOOL_SCHEMA_V2_FIELDS` comment + tuple block and the reworded
  pointer line in `scripts/mcp_servers/server.py`.
- Out of this document: `scripts/mcp_servers/models.py` (seq 02); `MCP_TOOL_SCHEMA_VERSION`
  itself (live: `:51` definition, docstring mention, `/v1/tools` payload use);
  `scripts/shared/tool_metadata.py` and `scripts/shared/resource_scope.py` (byte-identical);
  all 13 producer `*_tools.py` modules; `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
  (already names the surviving contract, no docs edit in this Plan); the `_FastAPIApp` protocol
  (`mcpsrvrev011`).

## Assumptions

- Anchors re-derived at HEAD `b511ef438` (post-mcpsrvrev002) per the Plan's sequencing rule — the
  Plan's `377f13fd7` numbers shifted up by 4 after 002's deletions: surviving comment block
  `:48-50` (third line `:50` = "See TOOL_SCHEMA_V2_FIELDS below ...") + constant `:51`; the
  vocabulary block is comment `:53-59` + tuple `:60-72` with blank `:52` before it and blanks
  `:73-74` before `class _FastAPIApp` (`:75`). Deleting `:53-73` leaves exactly the two blank
  lines (`:52`, `:74`) between the constant and the class.
- Zero consumers re-verified at HEAD: `rg -n "TOOL_SCHEMA_V2_FIELDS|McpToolProperty" scripts tests
  docs registry` returns exactly the two `server.py` sites (comment `:50`, definition `:60`) and
  the `models.py` class line; a dynamic-string sweep (`"TOOL_SCHEMA_V2_FIELDS"` /
  `'TOOL_SCHEMA_V2_FIELDS'` literals) and a star-import sweep (`from (.*)models import \*`) are
  empty. No importer, no test reference (Plan Background re-run).
- The live contract stays single-owner: `shared/tool_metadata.py:75` `TOOL_FIELD_SET_VERSION` and
  `shared/resource_scope.py::validate_tool_schema_v2` (anchors `:185`/`:235`/`:263` verified by
  the Plan at freeze; these files are byte-identical proof paths, AC-3).

## Design decisions

- Delete, do not wire or document the tuple: the repository already declares the single-owner rule
  (`mcp_07:43`, `tool_metadata.py:13`) and the enforcement path (`validate_tool_schema_v2`) is
  what discovery actually uses; the tuple is the drift hazard the Issue targets (Plan Design
  decision 1; UNK-01 proceeded on the recommended deletion).
- Reword, not delete, the comment pointer, splitting the new pointer across two comment lines to
  respect the repository's 88-column comment style (the Plan's single-line wording exceeds it;
  E501 is ignored repo-wide but the surrounding comments wrap at ~80-88).

## Alternatives considered

- Delete the whole `:48-50` comment block with the tuple: rejected — lines `:48-49` document the
  envelope-version bump rule for the surviving constant and must stay (REQ-001).
- Point the comment at the `mcp_07` doc instead of the code owner: rejected — the Plan's wording
  names the two code symbols (`TOOL_FIELD_SET_VERSION`, `validate_tool_schema_v2`) that
  `mcp_07:43` itself names; code-to-code pointing is shorter-lived.

## Implementation
### Target file
`scripts/mcp_servers/server.py`
### Procedure
1. Replace the third comment line `:50` with the two-line pointer:
   ```python
   # The per-tool field set is owned by shared/tool_metadata.TOOL_FIELD_SET_VERSION
   # and enforced by shared/resource_scope.validate_tool_schema_v2().
   ```
2. Delete the vocabulary block `:53-72` (comment `:53-59` + tuple `:60-72`) together with one of
   the two following blank lines (`:73`), leaving exactly two blank lines before
   `class _FastAPIApp` (blank `:52` + blank `:74` after the deletion).
3. Run `uv run ruff format --check` and `uv run ruff check` on the file; blank-line correctness is
   proven there, not hand-adjusted.
### Method
Token-anchored edits: locate `# See TOOL_SCHEMA_V2_FIELDS below` and `TOOL_SCHEMA_V2_FIELDS: tuple[`
(`class _FastAPIApp` as the region end anchor); line numbers above are Details for the current HEAD.
### Details

- `MCP_TOOL_SCHEMA_VERSION` (`:51`), its comment lines `:48-49`, the `ToolArgs` region above, and
  everything from `_FastAPIApp` down stay byte-identical, including the constant's own uses at the
  docstring mention and the `/v1/tools` payload (`"schema_version": MCP_TOOL_SCHEMA_VERSION`).
- The AC-3 producer census changes in exactly one way: `rg -c "agent_safety_tier"
  scripts/mcp_servers` loses the `server.py` tuple match (`:65`) and keeps the 13 producer matches
  plus the `models.py` field declaration (seq 02 deletes the `McpToolProperty` class, not the
  `McpTool` field rows).

## Compatibility considerations

- Runtime behavior changes zero: nothing imports the tuple; the `/v1/tools` payload shape is
  unchanged.
- deploy.sh: rsync of a modified existing file; no config key, no service-behavior change.
- No manifest, generated doc, or baseline row names the deleted symbol
  (`tools/check_docstrings_baseline.txt` has only the file-level row for `mcp_servers/server.py`);
  `generate_reference_table.py --manifests` regeneration is expected empty-diff.

## Security considerations

- N/A: deletion of an unread declaration; the enforcement layer (`resource_scope`) is untouched and
  remains the single validation point.

## Rollback considerations

- Revert the single 003 commit restores both declarations (this file and seq 02); the tuple content
  is recoverable from git history if a future owner decision reserves it.

## Validation plan

- First (live contract, per the Plan's Issue-mandated order): `uv run pytest
  tests/agent/services/test_mcp_tool_discovery.py -q` — 109 collected, all pass; `uv run pytest
  tests/shared -k "resource_scope or tool_schema" -q` — 67 collected, all pass.
- Scoped statics after the edit: `uv run ruff check scripts/mcp_servers/server.py`, `uv run mypy
  scripts/mcp_servers/server.py`.
- AC-1/AC-2 greps (run once after both rows land): `rg -n "TOOL_SCHEMA_V2_FIELDS|McpToolProperty"
  scripts tests docs registry` empty; `rg -n "MCP_TOOL_SCHEMA_VERSION" scripts` still reports the
  `server.py` definition + payload use and the `mcp_tool_discovery_fetch.py` import/comparisons.
- Batch gates after all rows land (release unit): `uv run pytest tests/mcp_servers -q` (expected
  4770 passed 4 skipped, unchanged from post-002 HEAD), the AC-3 `git diff` emptiness checks, then
  `uv run python tools/run_validation_gates.py --full` (Plan Phase 3: filtered full suite,
  coverage, diff-cover).

## Completion criteria

- `server.py` contains no `TOOL_SCHEMA_V2_FIELDS` (AC-1); the `MCP_TOOL_SCHEMA_VERSION` constant
  line and its uses are byte-identical (`git diff` shows only the comment reword and the block
  deletion) (AC-2).
- `tool_metadata.py`, `resource_scope.py`, the discovery modules, `mcp_07`, and the 13 producer
  files are outside the diff (AC-3).
- ruff/mypy clean, no new suppression (AC-4).

## Out of Scope

- `scripts/mcp_servers/models.py` (document seq 02).
- `MCP_TOOL_SCHEMA_VERSION` itself; merging envelope and field-set versions; typing `TOOL_LIST`
  entries with a replacement model; the `_FastAPIApp` protocol (plans 004/011/012).
- All docs files (Documentation Impact: none).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-133755 | 20261217-133755 | comment :50 reworded to the two-line pointer; TOOL_SCHEMA_V2_FIELDS comment+tuple block deleted (:53-73); changed files: scripts/mcp_servers/server.py |
| 2 | Add or update tests per Validation plan | N/A | — | — | N/A: no new tests (REQ-005); regression proof is the existing discovery/validator suites |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-133755 | 20261217-133755 | batch gates: discovery 109 + validator 67 pass before/after (176 total); tests/mcp_servers 4770 passed 4 skipped unchanged; AC-1 grep empty; AC-2 constant live at server.py + discovery_fetch sites; AC-3 diff empty; run_validation_gates --full Pass |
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
- **Requirement ID**: REQ-001 (deletion + comment reword), REQ-004 (statics), REQ-005 (regression runs)
- **Source issue**: issues/20261214-174003_mcpsrvrev003_delete-unused-schema-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-073131_mcpsrvrev003_delete-unused-schema-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-131111
- **Related target files**: `scripts/mcp_servers/server.py`
