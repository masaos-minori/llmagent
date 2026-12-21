## Goal
- Make `RuntimeToolRegistry.diagnostics()` stop reinterpreting server-declared lifecycle labels as disablement reasons: the status-string fallback applies only to a closed disablement vocabulary, so `status="production"` entries render `disabled_reason == ""` / `enabled=True` (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The registry diagnostics boundary owns the vocabulary (Plan Design boundary decision); servers keep sending maturity literals and `mcp_tool_discovery_registry.py:89`'s verbatim copy stays unedited (REQ-006).
- `inactive` is the only genuinely disabling status the registry understands; no shipped server sends it (search record), so the retained fallback is registry-legacy coverage (Plan Assumptions).
- Re-verification 2026-12-21 at HEAD `7a742b4be`: the fallback expression, the `enabled = not disabled_reason` derivation, the docstring (including the stale `docs/04_*` reference), the pinned tests (`:282-317`), the discovery copy (`:89`), and the cmd_mcp display lines (`:196`, `:203`, `:289-291`) are unchanged at the quoted lines.
- The file has no other module-level constants, so the new constant follows the Plan's proposed name and annotation style.

## Design decisions
- Add `_DISABLEMENT_STATUSES: frozenset[str] = frozenset({"inactive"})` at module level (after the imports, before the class) and rewrite the fallback as `"" if tool.status not in _DISABLEMENT_STATUSES else tool.status` — chosen over an enablement allowlist because a closed disablement vocabulary keeps the docs' sentence "A status value is never a disabled reason" literally true for future maturity labels (Plan Design).
- Preserve byte-identical: explicit-reason preference (`str(raw_reason) if isinstance(raw_reason, str) and raw_reason`), `enabled = not disabled_reason`, row keys/order, `sorted(..., key=lambda t: t.name)`, `config_dependent` and `enabled_for_llm` reads.

## Alternatives considered
- `{"active", "production"}` enablement allowlist: rejected by the Plan's Design — re-breaks when any server ships a new maturity label.

## Implementation
### Target file
`scripts/shared/runtime_tool_registry.py`

### Procedure
1. Add the module-level constant `_DISABLEMENT_STATUSES: frozenset[str] = frozenset({"inactive"})` after the import block with a short comment naming it the disablement vocabulary the fallback understands (REQ-003).
2. In `diagnostics()` (`:325-362`): replace the fallback expression `("" if tool.status == "active" else tool.status)` with `("" if tool.status not in _DISABLEMENT_STATUSES else tool.status)`.
3. Update the `diagnostics()` docstring: state the fallback rule as "status-derived value only for the disablement vocabulary (`_DISABLEMENT_STATUSES` (new)); a maturity label is never a reason", and correct the stale citation `docs/04_mcp_03_06_tool-runtime-availability-metadata.md` to `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` (REQ-003; AC-003 `grep -rn "docs/04_mcp_03_06" scripts/ tests/ tools/` empty afterwards).

### Method
- Surgical edit of one expression, one docstring, and one added constant; no signature, row-shape, or sorting change.

### Details
- The `enabled` line `not disabled_reason` stays unedited (REQ-006 invariant; AC-005).
- Explicit server-sent reasons (including `"unavailable"`, which `cmd_mcp.py:289-291` counts) keep their current behavior because the fallback branch is reached only when `raw_definition` lacks a non-empty `disabled_reason`.

### Companion test files
- `tests/shared/test_runtime_tool_registry.py`
  - Procedure: add two diagnostics cases to the existing `TestRuntimeToolRegistry` class (where the three pinned fallback tests at `:282-317` live; the Plan's proposed class name does not exist in the file — recorded as a Plan wording drift, cases go into the existing class) reusing `build_fixture_runtime_tool` / `_registry_with` with `raw_definition={}`: `status="production"` and an unknown label (`experimental`), each asserting `row["disabled_reason"] == ""`, `row["enabled"] is True`, and `enabled_for_llm` unchanged from the entry (REQ-004). Keep the three existing fallback tests (`:282-317`) unmodified (REQ-002).
  - Validation: `uv run pytest tests/shared/test_runtime_tool_registry.py -v` — new rows enabled with empty reason; three pinned tests pass unmodified.

## Compatibility considerations
- `.status` is read for diagnostics purposes only at this fallback (Plan Step 3 search record); `cmd_mcp.py` display and summary counts derive from row fields and need no edit (REQ-005; AC-004: `tests/agent/commands/test_cmd_mcp.py` passes unchanged).
- Correction during implementation (disconfirms a Plan search record): the mdq metadata test case test_status_string_fallback_reports_disabled_reason DID pin the old fallback for the 7 `production` entries (its docstring named the registry-vs-server disagreement; the Plan's `status="production"` whole-word search missed it because the status comes from `TOOL_LIST`). Proceeded per the owner-confirmation policy with the recommended resolution: the pin was updated to the corrected contract (empty reason / enabled / agreement with the server rule) and renamed `test_production_status_rows_align_with_server_availability`; the server literals and the rest of the file stay untouched (REQ-006 preserved).
- Docs side is the sibling procedure document `20261221-203846_03` (deviation paragraph rewrite in the same change).

## Security considerations
- N/A: display/diagnostics logic only; no secrets or validation semantics.

## Rollback considerations
- Revert the single commit; no persisted state or schema is touched.

## Validation plan
- `uv run pytest tests/shared/test_runtime_tool_registry.py tests/agent/commands/test_cmd_mcp.py tests/mcp_servers/mdq/test_mdq_metadata_consistency.py -v` — new tests pass; pinned and unchanged suites pass (AC-001, AC-002, AC-004, AC-005).
- `grep -rn "docs/04_mcp_03_06" scripts/ tests/ tools/` returns nothing (AC-003).
- `uv run python tools/check_module_size.py` — exit 0 (16918 B, well under the 32768 default ceiling; no baseline entry).
- Full filtered suite: `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` once at the end of the plan batch (REQ-007; AC-006).

## Completion criteria
- `_DISABLEMENT_STATUSES` (new) exists at module level and the fallback references it; `production` and unknown-label rows yield `disabled_reason == ""` / `enabled=True`; the three legacy fallback tests pass unmodified; the docstring cites the real docs path and no `docs/04_mcp_03_06` reference remains in `scripts/ tests/ tools/`; the diff touches only the two target files; targeted suites, `check_module_size.py`, and the batch-end filtered suite pass (AC-001..AC-006).
- The rebuild/deploy/live-`/mcp status` check (REQ-008) is recorded as owner-gated deploy hand-off, not a repository test.

## Out of Scope
- Server-side tool-entry metadata under `scripts/mcp_servers/`, `scripts/agent/services/mcp_tool_discovery_registry.py`, `scripts/agent/commands/cmd_mcp.py` (Plan Out of Scope; REQ-005/REQ-006).
- `config_dependent` and `exclusion_reason()` reporting, `enabled_for_llm` semantics.
- Binary rebuild, deploy, and the live `/mcp status` re-check (REQ-008 deploy hand-off, owner approval).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-21 21:05 | 2026-12-21 21:08 | Files: `scripts/shared/runtime_tool_registry.py` (module-level `_DISABLEMENT_STATUSES` constant after `logger`, fallback expression rewritten to the vocabulary check, docstring fallback rule + `docs/04_*` citation corrected) |
| 2 | Add or update tests per Validation plan (companion test file) | Completed | 2026-12-21 21:08 | 2026-12-21 21:20 | `tests/shared/test_runtime_tool_registry.py`: two new cases in the existing `TestRuntimeToolRegistry` class (production label, unknown label — both `disabled_reason == ""` / `enabled is True`); three legacy fallback tests unmodified. Deviation: `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py` pinned the old fallback (Plan search record disconfirmed); its docstring/assertions updated to the corrected contract and renamed `test_production_status_rows_align_with_server_availability` per the recommended resolution (see Compatibility) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-21 21:20 | 2026-12-21 21:25 | ruff format/check pass (after reformatting the new test block); mypy (`scripts/shared/runtime_tool_registry.py`) clean; `grep -rn docs/04_mcp_03_06 scripts/ tests/ tools/` empty in text sources; targeted suites `test_runtime_tool_registry.py` + `test_cmd_mcp.py` + `test_mdq_metadata_consistency.py`: 117 passed, 0 failed; `run_validation_gates.py` fast: all gates pass incl. `check_module_size.py`; batch-end filtered full suite + diff-cover scheduled in the batch close-out |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-007 (code row); REQ-004, REQ-005, REQ-006 via companion and verification steps
- **Source issue**: `issues/20261220-133550_mcpstat001_mcp-status-disabled-mislabel.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261221-084035_mcpstat001_mcp-status-disabled-mislabel.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-203846
- **Related target files**: `scripts/shared/runtime_tool_registry.py`, `tests/shared/test_runtime_tool_registry.py`
