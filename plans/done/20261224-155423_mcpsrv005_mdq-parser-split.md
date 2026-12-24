## Goal
- Decompose `parse_markdown`'s single scan loop in `scripts/mcp_servers/mdq/parser.py` into a fence-scan generator and a section accumulator, delete the redundant `heading_match` flag, and keep the `async def` signature, the return tuple shape, and the parsed output identical for every input the existing tests cover.

## Priority
Low

## Scope
- **In-Scope**:
  - Extract the fence scan (verified lines 95-111: open/close rule plus content skip) into a generator so the main loop no longer tracks `in_fence`/`fence_char` (see `Design` decision 1).
  - Extract the section accumulation (the `current_section`/`heading_stack`/`ordinal_counter` state plus the per-heading `heading_path`/`parent_heading`/`ordinal_key` locals, verified at lines 137-186) into a small accumulator owning that state.
  - Delete `heading_match` (verified assignments at lines 130/134, test at 137) and test `heading_info is None` directly.
  - Add one unit test pinning the non-nesting fence rule the extraction touches (the Issue's Testing Expectations conditional triggers — see `Tests`).
- **Out-of-Scope**:
  - Async I/O: the blocking `path.read_text(encoding="utf-8")` at line 78 stays blocking (the Issue's UQ1 is deferred — see `Assumptions`).
  - Frontmatter parsing (`_try_parse_frontmatter`), tag normalization, and the section dict schema.
  - The indexer (`index_decision.py`), search, and any mdq tool contract.
  - The `_parse_atx_heading` helper (already a focused unit; the loop's heading branch shrinks around it).
- **Dependencies**: N/A: none — no open Issue or in-flight Frozen Plan targets `scripts/mcp_servers/mdq/parser.py` (verified against the batch's plans: mcpsrv001-004 and mcphealth001 target other files).

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-6 (`Confirmed by repository evidence`, `checked in Step 2`).
- AST scan: `parse_markdown` spans lines 54-193 = 140 lines, `async def` with 0 `await` expressions (`Confirmed by repository evidence`, `checked in Step 2`).
- Assignment analysis lists the mutable scan state among 24 assigned names: `in_fence`, `fence_char`, `heading_info`, `heading_match`, `current_section`, `heading_path`, `ordinal_key`, `parent_heading`, plus loop/bookkeeping names (`Confirmed by repository evidence`, `checked in Step 2`).
- `heading_match` is redundant: line 130 sets it `True` exactly when `heading_info is not None`, line 134 `False` otherwise, and line 137 tests `if not heading_match` — equivalent to `heading_info is None` (source read of lines 127-137) (`Confirmed by repository evidence`, `checked in Step 2`).
- The fence rule (lines 95-111): a line whose `stripped` form starts with ```` ``` ```` or `~~~` opens a fence when none is open (recording the 3-char prefix), and a fence closes only on a line starting with the same recorded prefix; fence content is skipped — so fences never nest by design, and `~~~` does not close ```` ``` ```` (`Confirmed by repository evidence`, `checked in Step 2`).
- Blocking read confirmed: `path.read_text(encoding="utf-8")` at line 78 inside the `async def` with 0 awaits (`Confirmed by repository evidence`, `checked in Step 2`).
- Callers: `scripts/mcp_servers/mdq/index_decision.py` awaits it; four test modules call `parse_markdown` — `tests/mcp_servers/mdq/test_parser.py`, `test_mdq_service.py`, `test_mdq_content_hash_semantics.py`, `test_mdq_dry_run.py` (`Confirmed by repository evidence`, `checked in Step 2`).
- Coverage of the state the extraction touches: the 4 fence tests in `test_parser.py` (lines 143-211: python/json/shell fences plus the tilde form at line 185) pin fence content exclusion and heading suppression inside fences; the heading-stack state is pinned in `test_mdq_service.py` — `test_repeated_headings_have_distinct_ordinals` (line 357: two `## API` headings produce `ordinal` 1 and 2) and `test_nested_heading_path` (line 374: `heading_path == "A > B"`, `parent_heading == "B"`) (`Confirmed by repository evidence`, `checked in Step 2`).
- Coverage gap the Issue's conditional names: no test pins the non-nesting fence rule (a fence closes only on a line starting with the same recorded 3-char prefix — so a `~~~` line inside an open ```` ``` ```` fence, and a ```` ``` ```` line inside an open `~~~` fence, stay inside the open fence as fence content instead of closing or nesting it; rule verified at `:96-111`) and none pins indented lines being treated as content (`stripped`-based matching, `:93`/`:273`) — grep for nested/indented fence pins in `tests/mcp_servers/mdq/` returns only frontmatter-YAML mentions (re-verified at HEAD `3ed3f89d0`: the only `nested`/`~~~` hits are the `nested: - bad` YAML fixtures and __pycache__ glob pins) (`Checked in Step 2`).
- `scripts/mcp_servers/mdq/parser.py` is 284 lines / 11288 B, far under the 32768 B module-size gate; the extraction moves existing lines and adds a generator plus an accumulator (~40 lines) (`Confirmed by repository evidence`, `checked in Step 2`).

## Problem
One function mixes four concerns — frontmatter handling, fence scanning, heading-stack tracking, and section accumulation — through shared mutable locals in a 140-line scan loop, so a change to one concern requires re-reading all of them. The redundant `heading_match` flag adds a second source of truth for "was this line a heading".

## Reason for Change
Low priority / opportunistic: no behavior defect today (`N/A: no observed defect`). The parser is stable and its tests pin the output; the extraction improves readability when the file is next touched, per the report's recommendation.

## Implementation Intent
- Extract the fence scan into a generator (e.g. `_iter_content_lines(...)`) that yields logical lines with their fence state resolved, so the main loop no longer tracks `in_fence`/`fence_char`.
- Extract the section accumulation into a small accumulator (helper object or function) owning `current_section`, `heading_path`, `ordinal_key`, and `parent_heading`.
- Delete `heading_match`; test `heading_info is None` directly at line 137's position.
- Keep the `async def` signature and the `(sections, tags, frontmatter_warning)` return tuple unchanged — the caller awaits the function, and the tool contract depends on the shape.
- Do not convert the blocking `path.read_text` to an async read in this issue (resolves the Issue's UQ1 — see `Assumptions`).

## Requirements
- `REQ-001`: Add the fence-scan generator and the section accumulator in `scripts/mcp_servers/mdq/parser.py`; move the corresponding scan state into them; remove `heading_match` in favor of a direct `heading_info is None` test; keep frontmatter handling and the public signature/return shape untouched.
- `REQ-002`: Behavior preservation: the parsed output (sections list content and keys — `heading`, `heading_level`, `heading_path`, `content`, `start_line`, `end_line`, `ordinal`, `parent_heading` — the tag list, and the `frontmatter_warning` record) is identical for every input the existing tests cover; the `async def` signature stays; the docstring contract at lines 57-72 stays; the existing lock tests pass unmodified.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/parser.py` | Modify: add the fence-scan generator and the section accumulator; move `in_fence`/`fence_char` and the accumulation state into them; delete `heading_match` (lines 130/134/137); keep frontmatter handling, the `async def` signature, and the return tuple verbatim | The 140-line scan loop mixes fence scanning, heading-stack tracking, and section accumulation through shared mutable locals, plus one redundant flag (verified shapes recorded in `Background`) | `REQ-001`, `REQ-002`, `AC-1`, `AC-2`, `AC-3` | AST: 140 lines (54-193), 0 awaits; `heading_match` at 130/134/137; fence rule at 95-111; read_text at 78; module 284 lines / 11288 B (`checked in Step 2`) | `tests/mcp_servers/mdq/test_parser.py`; `tests/mcp_servers/mdq/test_mdq_service.py`; `tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py`; `tests/mcp_servers/mdq/test_mdq_dry_run.py` | Verified |
| `tests/mcp_servers/mdq/test_parser.py` | Modify: add one unit test pinning the non-nesting fence rule the fence-scan extraction touches (a fence closes only on a line starting with the same recorded 3-char prefix — a `~~~` line inside an open ```` ``` ```` fence, and a ```` ``` ```` line inside an open `~~~` fence, stay fence content instead of closing or nesting it); existing tests are not edited | The Issue's Testing Expectations conditional triggers: no existing test pins the fence non-nesting rule the generator extraction must preserve (verified coverage gap in `Background`) | `REQ-002`, `AC-3` | Fence rule verified at `scripts/mcp_servers/mdq/parser.py:95-111`; no nested/indented fence pins in `tests/mcp_servers/mdq/` (grep at plan time) | `tests/mcp_servers/mdq/test_parser.py` (the new test itself); lock suite `tests/mcp_servers/mdq/` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/mdq/test_mdq_service.py` | Pins the accumulator state end-to-end: ordinal counters (line 357) and heading path/parent (line 374) — the accumulation extraction must keep these passing unmodified | `scripts/mcp_servers/mdq/parser.py`, `REQ-002` |
| `tests/mcp_servers/mdq/test_parser.py` | The 9 existing tests pin frontmatter fallback/warning and the 4 fence forms; the new non-nesting test joins this module | `scripts/mcp_servers/mdq/parser.py`, `REQ-001`, `REQ-002` |
| `scripts/mcp_servers/mdq/index_decision.py` | Read-only context: the sole production caller that awaits `parse_markdown`; proves the `async def` signature and return tuple are contract | `scripts/mcp_servers/mdq/parser.py`, `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): `parse_markdown` is shorter than 140 lines (AST-measured at implementation time) and its body no longer assigns `in_fence`, `fence_char`, or `heading_match`; the accumulation state lives in one place (the accumulator/helper), not spread across the scan loop.
- `AC-2` (`REQ-002`): the docstring contract (return shape, warning codes) at lines 57-72 is unchanged, and the parsed output is identical for every input the existing tests cover — proven by the lock suite passing with only the one added test present.
- `AC-3` (`REQ-002`): `uv run pytest tests/mcp_servers/mdq/ -q` passes — the existing tests unmodified plus the one added fence-rule test — and `uv run python tools/run_validation_gates.py` passes.

## Tests
- Behavior lock (`REQ-002`): `uv run pytest tests/mcp_servers/mdq/ -q` passes with the existing tests unmodified — baseline at plan time: `745 passed, 1 warning in 345.08s` at HEAD `d33c7f0b6`.
- Added test (`REQ-002`): one unit test in `tests/mcp_servers/mdq/test_parser.py` pinning the non-nesting fence rule the extraction touches (a fence closes only on a line starting with the same recorded 3-char prefix — a `~~~` line inside an open ```` ``` ```` fence and a ```` ``` ```` line inside an open `~~~` fence stay fence content; rule verified at `scripts/mcp_servers/mdq/parser.py:96-111`), following the existing fence-test pattern (asyncio.run + `parse_markdown` + token assertions); this is the Issue's Testing Expectations conditional, which triggers because the gap is verified in `Background`.
- Type and lint (`REQ-002`): `uv run mypy scripts/mcp_servers/mdq/parser.py` (baseline: `Success: no issues found in 1 source file`) and `uv run ruff check scripts/mcp_servers/mdq/parser.py` (baseline: `All checks passed!`) pass.
- Full gates (`REQ-002`): `uv run python tools/run_validation_gates.py` passes (Issue Testing Expectations).

## Documentation Impact
N/A: internal refactor; the Issue records no `docs/` change. The docstring contract (return shape, warning codes) stays in the code.

## Assumptions
- Blocking read (resolves the Issue's UQ1): `path.read_text` stays blocking; converting to async I/O is a tool-contract-visible change (the `async def` with 0 awaits is the current contract, and the caller simply awaits), out of scope here — the Issue itself defers it, and no future issue is filed from this Plan.
- Generator shape (resolves the Issue's UQ2, which delegated it to "which keeps the line-number bookkeeping simplest"): a generator function. Rationale: the main loop keeps owning the line index `i` and every `start_line`/`end_line` computation; the generator only needs to yield the fence-resolved logical lines (with their indices), so the bookkeeping stays in one place — an iterator class would move the index into object state without simplifying anything. Exact yield shape is settled in the implementation procedure.
- The fence generator must reproduce the frontmatter interaction at lines 113-124: the frontmatter delimiter check runs only when the first line rstrips to `---`, and the frontmatter parse consumes lines via its own index. The extraction keeps the check in `parse_markdown` ahead of the scan loop, and the generator takes a start index: after a successful frontmatter parse the generator starts past the closing delimiter (it never fence-processes the frontmatter block), and when the parse returns `None` (unclosed) the check falls through and the generator starts at 0, yielding the `---` line as ordinary content. The implementation procedure verifies the boundary cases (file starting with `---`, unclosed `---`, fence opener at line 0).
- The added fence-rule test is additive, not a lock-suite modification: AC-3's "passes without modification" is read as the existing tests passing unmodified, while the Issue's Testing Expectations explicitly directs adding a test when a touched edge case is uncovered — both readings are satisfied.
- Overlap judgment: no Frozen Plan targets `scripts/mcp_servers/mdq/parser.py` or `tests/mcp_servers/mdq/test_parser.py` (verified against the batch plans), so no overlap finding is expected at the post-freeze check.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/mdq/parser.py` | Modify | Low — one production caller (`index_decision.py`) and four test modules; the parsed output is locked by the mdq suite's 745-test baseline including ordinal and heading-path pins, and the return contract by the awaiting caller | N/A: Path A skipped the historical analysis | N/A: Path A skipped the historical analysis | not applicable (rsynced) |
| `tests/mcp_servers/mdq/test_parser.py` | Modify (additive test only) | Low — the new test joins an existing module; no existing test is edited | N/A: Path A skipped the historical analysis | N/A: Path A skipped the historical analysis | not applicable (rsynced) |

## Design
1. **Fence-scan generator**: `_iter_content_lines(lines)` (exact name/signature settled in the implementation procedure) consumes the raw lines and yields only fence-resolved logical lines (non-fence content plus the heading/delimiter lines the main loop needs), reproducing the verified open/close rule: a `stripped` line starting with ```` ``` ```` or `~~~` opens a fence when none is open, and closes only on a line starting with the same recorded 3-char prefix; fence content is never yielded. The main loop drops `in_fence`/`fence_char` and the two `continue` branches (lines 95-111).
2. **Section accumulator**: a small accumulator (dataclass or closure — settled in the implementation procedure) owning the persistent accumulation state — `current_section` (line 86), `heading_stack` (line 87), and `ordinal_counter` (line 88) — with methods for "append content line" and "start heading section" that reproduce lines 137-186 verbatim (content branch 137-150, heading branch 152-182, post-loop final save 184-186); the per-heading `heading_path`/`parent_heading`/`ordinal_key` (lines 161-167) become the heading method's locals. The main loop calls it instead of mutating the locals. The `<root>` section bootstrap (lines 138-147) moves into the accumulator unchanged.
3. **Flag deletion**: lines 127-137 collapse to `heading_info = _parse_atx_heading(stripped)` plus a direct `if heading_info is None:` branch; `heading_level_val`/`heading_text_val` stay as the branch's locals feeding the accumulator call.
4. **Predictable fallout check** (recorded per `skills/issue-to-plan/workflow-edge.md` Step 3): module size — 11288 B plus roughly 40 lines, far under the 32768 B gate, no split row; skill size — not affected; pinned counts — no test pins this module's shape or the deleted flag (the deleted name is function-internal, verified by grep); tool inventory — not affected; generated blocks — not affected.

## Implementation steps
1. **Phase 1: Extract the generator and the accumulator**
   - [ ] Add the fence-scan generator per `Design` decision 1, reproducing the open/close rule and the frontmatter boundary; drop `in_fence`/`fence_char` from the main loop (`REQ-001`; `scripts/mcp_servers/mdq/parser.py`)
   - [ ] Add the section accumulator per `Design` decision 2 and move the accumulation state into it; delete `heading_match` per decision 3 (`REQ-001`; `scripts/mcp_servers/mdq/parser.py`)
   - [ ] Run `uv run pytest tests/mcp_servers/mdq/ -q` after each extraction step (Issue AI Implementation Instruction); stop and report if an edge case (nested fences, indented blocks) changes behavior (`REQ-002`; `scripts/mcp_servers/mdq/parser.py`)
2. **Phase 2: Added test, validation, and gates**
   - [ ] Add the non-nesting fence-rule test to `tests/mcp_servers/mdq/test_parser.py` per the existing fence-test pattern (`REQ-002`; `tests/mcp_servers/mdq/test_parser.py`)
   - [ ] Run `uv run python tools/run_validation_gates.py`, mypy, ruff, and the diff-cover sequence from the Validation plan; verify AC-1 by AST-measuring `parse_markdown` (< 140 lines, no `in_fence`/`fence_char`/`heading_match` assignments) and AC-2/AC-3 by the lock suite result (`REQ-002`; all rows)

### Release units
N/A: no release unit — Phase 1 lands the complete extraction, Phase 2 lands the added test plus validation; both are one logical change.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/mdq/parser.py` (behavior lock) | Unit | `uv run pytest tests/mcp_servers/mdq/ -q` | all tests pass; existing tests unmodified plus the one added test | `745 passed, 1 warning in 345.08s` (run at plan time, HEAD `d33c7f0b6`) |
| `tests/mcp_servers/mdq/test_parser.py` (added test) | Unit | `uv run pytest tests/mcp_servers/mdq/test_parser.py -q` | the new fence-rule test passes alongside the 9 existing tests | 9 existing tests in the module (5 frontmatter tests at `:45-131`, 4 fence tests at `:143-211`) |
| Changed `scripts/` lines (the parser row) | Coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` then `uv run coverage xml -q` then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ≥90% of changed `scripts/` lines covered; total `scripts/` coverage not below the CI floor (95%) | at plan time: no `scripts/` change in the working tree; the recorded diff-cover run reports `No lines with coverage information in this diff`; full-suite coverage total 97% |
| `scripts/mcp_servers/mdq/parser.py` (AC-1) | Static check | AST scan of `parse_markdown` (line count plus assigned-name analysis, the scans used in `Background`) | < 140 lines; no `in_fence`, `fence_char`, or `heading_match` assignments in the body | 140 lines (54-193) with all three names assigned in the body (AST-measured at plan time) |
| Type and lint gates | Static check | `uv run mypy scripts/mcp_servers/mdq/parser.py` and `uv run ruff check scripts/mcp_servers/mdq/parser.py tests/mcp_servers/mdq/test_parser.py` | pass | `Success: no issues found in 1 source file` and `All checks passed!` (run at plan time) |
| Full gate suite (AC-3) | Validation | `uv run python tools/run_validation_gates.py` | pass | Not run on host as a standalone step at plan time: the full-suite coverage run above is its superset evidence (only the 2 known baseline failures in `tools/known_test_failures_baseline.txt` scope); hand off to the implementation phase |

## Risks
- **Risk**: the fence generator changes the frontmatter interaction (the first-line delimiter check or the frontmatter line consumption) → **Mitigation**: the `Assumptions` frontmatter-boundary bullet keeps the check in `parse_markdown` ahead of the scan loop, with the generator taking a start index past the closing delimiter; the unclosed-frontmatter and invalid-YAML tests (`test_parser.py:45-113`) lock the boundary; Phase 1 runs the suite after each extraction step.
- **Risk**: the accumulator changes ordinal or heading-path derivation for repeated or nested headings → **Mitigation**: the accumulation code moves verbatim (`Design` decision 2); `test_mdq_service.py:357,374` pin ordinals and heading path/parent; the lock suite runs unmodified.
- **Risk**: line-number bookkeeping drifts (`start_line`/`end_line` off by one) because the generator changes the index ownership → **Mitigation**: the generator yields lines with their original indices and the main loop keeps `i` (`Assumptions` UQ2 resolution); the section-dict keys are contract-pinned per the docstring and the lock suite.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the fence-scan generator and the section accumulator; delete `heading_match`; run the mdq suite after each extraction step | In Progress | — | — |  |
| 2 | Add the non-nesting fence-rule test; run the full validation gates, mypy, ruff, and diff-cover; verify AC-1/AC-2/AC-3 | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-004904_01_scripts_mcp_servers_mdq_parser.py.md | 1 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-141904_mcpsrv005_mdq-parser-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-155423
- **Evidence revision**: 3ed3f89d0aee41b82a7b53eb352a4586a6543635
- **Related target files**: `scripts/mcp_servers/mdq/parser.py`, `tests/mcp_servers/mdq/test_parser.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes: extract the fence-scan generator and the section accumulator, remove the redundant heading_match flag, keep frontmatter and the public signature untouched | `scripts/mcp_servers/mdq/parser.py` | 1 | AC-1, AC-2, AC-3 | `tests/mcp_servers/mdq/test_parser.py`, `tests/mcp_servers/mdq/test_mdq_service.py`, `tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py`, `tests/mcp_servers/mdq/test_mdq_dry_run.py` | Explicit in issue |
| REQ-002 | Issue Constraints: identical parsed output, async def signature and return tuple shape unchanged, section dict keys and warning record shape unchanged, no async I/O conversion | `scripts/mcp_servers/mdq/parser.py` | 1 | AC-1, AC-2, AC-3 | `tests/mcp_servers/mdq/test_parser.py`, `tests/mcp_servers/mdq/test_mdq_service.py`, `tests/mcp_servers/mdq/test_mdq_content_hash_semantics.py`, `tests/mcp_servers/mdq/test_mdq_dry_run.py` | Explicit in issue |
| REQ-002 | Issue Constraints: identical parsed output, async def signature and return tuple shape unchanged, section dict keys and warning record shape unchanged, no async I/O conversion | `tests/mcp_servers/mdq/test_parser.py` | 2 | AC-3 | `tests/mcp_servers/mdq/test_parser.py`, `tests/mcp_servers/mdq/test_parser.py`, `tests/mcp_servers/mdq/` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-004904 -->
