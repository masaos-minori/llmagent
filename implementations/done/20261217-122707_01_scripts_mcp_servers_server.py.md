## Goal

Delete the orphaned MCP response-truncation mechanism from `scripts/mcp_servers/server.py`
(`MCP_MAX_RESPONSE_BYTES`, `TruncationResult`, `_truncate_with_meta`, and the orphaned
`import dataclasses`) and delete its 12-test class in the companion test file, so no dead
helper ships with tests guarding it (mcpsrvrev002 REQ-001, REQ-002).

## Scope
**Release unit**: delete + docs rewrite
Commit this change together with the four docs (seq 03-06): a Phase-1-only state would
leave four docs referencing deleted symbols (Plan `## Release units`).
- In scope (this document): the three declarations plus their comment and the orphaned import in
  `scripts/mcp_servers/server.py`; the companion test-file edit in `### Companion test files`.
- Out of this document: the four documents (seq 03-06); `scripts/mcp_servers/dispatch.py` and
  `scripts/mcp_servers/models.py` (byte-identical, AC-4); `scripts/shared/mcp_dedup_rows.py`,
  `scripts/shared/mdq_schema.py`, `scripts/agent/context_budget.py` (Out-of-Scope confirmations).

## Assumptions

- Anchors verified at HEAD `7a5571834` (post-mcpsrvrev001), re-derived from the frozen plan's
  `377f13fd7` claims: `import dataclasses` at `:15`; comment `:49` + constant `:50` (with blank
  `:51`); `TruncationResult` `:87-94` and `_truncate_with_meta` `:97-118` sit contiguously with
  blank separators, so one block deletion `:87-120` (declarations plus the two trailing blank
  lines) is correct and preserves the two-blank-line separator before
  `def attach_auth_middleware` (`:121`).
- `MCP_TOOL_SCHEMA_VERSION` (`:55`) is live — `scripts/agent/services/mcp_tool_discovery_fetch.py`
  imports and enforces it — and stays byte-identical, as do `ToolArgs` (`:45-47`) and the
  schema-vocabulary region below `:57` (later plans 003/004/012 own those regions).
- `import dataclasses` (`:15`) has exactly one use (`:87`, the `TruncationResult` decorator);
  deleting the class without the import produces ruff F401 (Plan Design decision 5).
- Zero consumers verified at HEAD: `rg -n "_truncate_with_meta|TruncationResult|MCP_MAX_RESPONSE_BYTES" scripts/`
  matches only the definition sites; a broader sweep (`tests/`, `docs/`, `registry/`, `config/`)
  adds only the companion test class and the four docs (seq 03-06). No dynamic getattr/star-import
  consumer found (Plan Risks mitigation re-run).

## Design decisions

- Deletion, not wiring: the Plan's frozen Path B (owner-confirmation item proceeded with the
  Issue's recommended default; reversal requires reopening the Plan — Plan UNK-01).
- Single contiguous deletion for the helper region (`:87-120`) rather than two edits: the two
  declarations are adjacent with blank separators, and one deletion keeps the module's blank-line
  structure correct by construction.
- Locate every region by token (`@dataclasses.dataclass(frozen=True)` + `class TruncationResult:`,
  `def _truncate_with_meta(`, `MCP_MAX_RESPONSE_BYTES`, `import dataclasses`), never by remembered
  line numbers — adjacent regions of this file are edited by plans 003/004/012 (Plan Assumptions
  sequencing judgments).

## Alternatives considered

- Keep the helper with a "reserved for future use" comment: rejected — the Issue forbids shipping
  a helper with a comment claiming use, and four docs would still need rewriting anyway.
- Wire truncation into `_to_call_tool_response` (Path A): rejected in the Plan (payload-content
  change for every tool, missing `CallToolResponse` metadata fields, unmeasured 512 KB value).

## Implementation
### Target file
`scripts/mcp_servers/server.py`
### Companion test files
- `tests/mcp_servers/test_mcp_server_base.py` (modify)
  - Procedure: delete `class TestTruncateWithMeta` — the block at `:317-438` plus its two
    separator blank lines (`:439-440`); the next class `TestAuditRecordIdentity` (`:441`) starts
    unchanged. No other line of the file changes; after the deletion the file collects 29 tests
    (41 − 12, verified collect count at HEAD).
  - Method: locate the block by token (`class TestTruncateWithMeta:` up to the blank lines before
    `class TestAuditRecordIdentity:`); the 24 deleted symbol references (12 in-test imports + 12
    calls) all lie inside this class — re-check with `rg -c` after the edit.
### Procedure
1. Delete `import dataclasses` (`:15`).
2. Delete the constant block `:49-51` (comment line + `MCP_MAX_RESPONSE_BYTES` line + the trailing
   blank line), leaving the blank `:48` between `ToolArgs` and the `# Schema version` comment.
3. Delete the contiguous declaration block `:87-120` (`@dataclasses.dataclass(frozen=True)`
   through the end of `_truncate_with_meta` plus the two blank lines that follow), keeping exactly
   the two blank lines before `def attach_auth_middleware`.
4. Apply the companion test-file edit above.
5. Run `ruff format --check` and `ruff check` on both files; the blank-line and import-shape
   correctness is proven there, not hand-adjusted.
### Method
Token-anchored deletions only; no rewrites, no renames, no formatting of surviving code.
### Details

- Surviving content must stay byte-identical: everything from the module docstring through
  `ToolArgs`, `MCP_TOOL_SCHEMA_VERSION` and its comment (`:52-54`), the schema-vocabulary region
  (`:57+`), and all classes below `attach_auth_middleware`.
- `tests/mcp_servers/test_mcp_dispatch.py` (live `_to_call_tool_response` tests) must pass
  unchanged — it is the regression proof for the untouched response path (Plan `## Tests`).

## Compatibility considerations

- Runtime behavior changes zero: today's shipped behavior (unbounded `/v1/call_tool` responses via
  `dispatch.py::_to_call_tool_response`) is unchanged; the deleted helper has no call sites.
- deploy.sh: rsync of modified files only; no config key, no service-behavior change.
- No manifest or reference table references the deleted names (`rg registry/` empty at HEAD);
  `generate_reference_table.py --manifests` regeneration is expected empty-diff.

## Security considerations

- N/A: deletion of dead code; no auth, path, or limit semantics change. The absence of a
  server-side size bound is documented (not introduced) by seq 03-06.

## Rollback considerations

- Revert the single 002 commit restores the whole mechanism (definitions, tests, docs); git blobs
  from `5fb647e41`-era history are the deeper fallback if a future Path A decision re-enforces it.
- The commit also carries the four docs (release unit); a rollback must take them together or the
  symbol-consistency gate breaks.

## Validation plan

- First (companion order): `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q` — 29
  passed; `uv run pytest tests/mcp_servers/test_mcp_server_base.py -q --collect-only` — 29 collected.
- `uv run pytest tests/mcp_servers -k "call_tool or response" -q` — all pass unchanged.
- AC-1 greps: `rg -n "_truncate_with_meta|TruncationResult|MCP_MAX_RESPONSE_BYTES" scripts` empty;
  `rg -n "dataclasses" scripts/mcp_servers/server.py` empty; `rg -n "MCP_TOOL_SCHEMA_VERSION" scripts/mcp_servers/server.py`
  and `... scripts/agent` still report the constant and its enforcing import.
- AC-2: `rg -n "TestTruncateWithMeta|_truncate_with_meta" tests/` empty.
- Static: `uv run ruff check scripts`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`,
  `PYTHONPATH=scripts uv run lint-imports` (10 kept), `uv run python tools/check_module_size.py`
  (server.py shrinks; baseline file empty), `uv run vulture scripts/ --min-confidence 80`
  (no new findings).
- Batch gates after all rows land (release unit): `uv run pytest tests/mcp_servers -q` (expected
  4774 collected = 4786 at HEAD − 12 deleted), `uv run pytest tests/integration -q`
  (execution-time baseline), AC-4 `git diff -- scripts/mcp_servers/dispatch.py scripts/mcp_servers/models.py`
  empty, then `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `server.py` contains none of `MCP_MAX_RESPONSE_BYTES`, `TruncationResult`, `_truncate_with_meta`,
  `dataclasses`; `MCP_TOOL_SCHEMA_VERSION` and the rest of the module are byte-identical (AC-1).
- The test file has no `TestTruncateWithMeta`, collects 29, and `git diff` shows only the class-block
  removal (AC-2).
- `dispatch.py`/`models.py` diffs are empty (AC-4); static gates clean with no new suppression (AC-5).

## Out of Scope

- The four documents (documents seq 03-06); they ride in the same commit but are edited there.
- `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/models.py` (read, not edited; Path A was
  rejected).
- `scripts/shared/mcp_dedup_rows.py` (`truncated` sentinel), `scripts/shared/mdq_schema.py:51`
  (`is_truncated`), `scripts/agent/context_budget.py` — distinct mechanisms, byte-identical.
- The schema-vocabulary and `ToolArgs` regions of `server.py` (owned by plans 003/004/012; separate
  commits per Plan Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-130603 | 20261217-130603 | deletions applied: server.py :15 import dataclasses, :49-51 constant block, :87-120 TruncationResult + _truncate_with_meta; changed files: scripts/mcp_servers/server.py, tests/mcp_servers/test_mcp_server_base.py |
| 2 | Update the companion test file per Validation plan | Completed | 20261217-130603 | 20261217-130603 | TestTruncateWithMeta deleted (:317-440, 124 lines); 29 passed and 29 collected; -k "call_tool or response" 154 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-130603 | 20261217-130603 | batch gates: tests/mcp_servers 4770 passed 4 skipped (= 4786 at HEAD minus 12 deleted); tests/integration 196 passed 6 skipped; AC-1/AC-2 greps empty; MCP_TOOL_SCHEMA_VERSION live; dispatch/models diff empty; ruff/mypy/lint-imports/module-size/vulture clean; reference tables no drift |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: docs changes are seq 03-06 |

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
- **Requirement ID**: REQ-001 (deletion), REQ-002 (companion test class), REQ-004 (untouched live
  path), REQ-005 (static gates)
- **Source issue**: issues/20261214-174002_mcpsrvrev002_resolve-response-truncation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-071755_mcpsrvrev002_resolve-response-truncation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-122707
- **Related target files**: `scripts/mcp_servers/server.py`, `tests/mcp_servers/test_mcp_server_base.py`
