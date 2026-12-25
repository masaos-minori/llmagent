## Goal
- Extract the repeated rejection shape in the `call_tool` handler of `scripts/mcp_servers/git/git_server.py` into one local `_reject` helper that owns rejection recording, the branch log, and the `CallToolResponse` assembly, so the six entry-rejection branches each become a single helper call while response text, audit values, log content, and the emission structure remain unchanged.

## Priority
Medium

## Scope
- **In-Scope**:
  - Add one local `_reject` helper in `scripts/mcp_servers/git/git_server.py` against the post-mcpsrv001 handler shape (see `Design` decision 1).
  - Migrate the six entry-rejection branches (verified at pre-001 lines 406, 413, 421, 434, 447, 459) onto single helper calls.
  - Keep the pending-write rejection response (verified at line 524) unchanged — its audit context differs (see `Background`).
- **Out-of-Scope**:
  - The audit emission skeleton and the shared span helper (owned by the mcpsrv001 plan of this batch; its frozen `Design` decisions 2-3 define the span API this helper builds on).
  - Error-code vocabulary or response-text changes; unifying the `tool_disabled` custom text into `_rejection_text` (that would change the response text — forbidden by the Issue's Constraints — and diverge from the `Tool disabled:` shape the other servers' tests pin 20 times; a behavior change, not a refactor).
  - Other servers' `call_tool` handlers, the dispatch layer, and the write-protection pipeline.
  - `docs/` changes (the Issue records none).
- **Dependencies**: The mcpsrv001 issue of this batch (audit-skeleton-unification) lands first: both restructure the same `call_tool` handler, and mcpsrv001 moves the audit-variable assignment into the shared emission helper, so this Plan's helper is specified against that post-migration shape.
  - **Depends on**: plans/done/20261224-144430_mcpsrv001_audit-skeleton-unification.md | phase all | both Plans restructure the same `call_tool` handler; this Plan's helper records rejections through the span API that Plan ships and MUST NOT be implemented before that Plan's implementation completes

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-2 (`Confirmed by repository evidence`, `checked in Step 2`).
- `call_tool` spans lines 368-549 = 182 lines, AST-measured (`uv run python -c "ast..."` reports `call_tool lines 368 - 549 = 182`) (`Confirmed by repository evidence`, `checked in Step 2`).
- `grep -n 'outcome, error_code = "rejected"' scripts/mcp_servers/git/git_server.py` shows exactly six assignments at lines 406, 413, 421, 434, 447, 459 with codes `tool_disabled`, two `validation_error`, typed `reason.code` twice, and `deny.code` (`Confirmed by repository evidence`, `checked in Step 2`).
- The Issue's Background claim "each followed by a log call and a `return CallToolResponse(result=_rejection_text(...), is_error=True)`" is inaccurate; the verified branch shapes (source read of lines 400-470) are: branch 1 (line 406, `tool_disabled`) has NO log call and returns the custom text `f"Tool disabled: {disabled_reason}"`, not `_rejection_text(...)`; branches 2-3 (lines 413, 421, both `validation_error`) have no log call; branches 4-6 (lines 434, 447, 459) log BEFORE the assignment via `logger.info(fmt_kvlog("call_tool", tool=req.name, ms=...))` (lines 429, 442, 454), and branches 4 and 6 additionally assign `details = {"requested_target": requested}` (`Corrected against repository evidence`, `checked in Step 2`).
- The seventh `_rejection_text` call at line 524 assembles the pending-write (`GitPolicyError`) response on the applied path — after the `with post_state:` block (`:509-512`), inside the `pre_state` snapshot block, and before the `finally` emission (`:531-540`) — and assigns no `outcome`/`error_code` at the assembly site; the `GitPolicyError` handler (`:495-497`) has already assigned `outcome, write_outcome = "rejected", ""`, so the recorded outcome is the handler's rejection, not a dispatch-attributed value (the reporting-order comment sits at `:517-519`) — so its audit context differs from the six entry rejections (exception-handler assignment, post-dispatch, `write_outcome` set); per the Issue's Required Changes it stays separate (resolves the Issue's Unresolved Question 2) (`Corrected against repository evidence`, `checked in Step 2`).
- `_rejection_text(code, detail)` at `scripts/mcp_servers/git/git_server.py:198` is the shared response-text builder and remains the text source for the five branches that use it (`Confirmed by repository evidence`, `checked in Step 2`).
- The Issue's Unresolved Question 1 (shape after mcpsrv001) is resolved by the frozen mcpsrv001 plan: its `Design` decisions 2-3 move the audit-variable assignment into the shared span helper's rejection-recording API, so the duplication that remains in these six branches after that migration is the log plus response assembly (`Derived from confirmed evidence`, `checked in Step 2`).
- Response-text locks: `grep -rn "Tool disabled" tests/ | wc -l` returns 20 pins across `tests/` — all in the other servers' test files (github, web_search, shell, mdq, file), none under `tests/mcp_servers/git/`; the git tests pin the disabled branch's audit record instead (`tests/mcp_servers/git/test_mcp_git.py:978-993`: `outcome == "rejected"`, `error_code == "tool_disabled"`), and rejection codes and texts are pinned in five files under `tests/mcp_servers/git/` (`test_mcp_git.py`, `test_git_call_tool_validation.py`, `test_git_security_validation.py`, `test_git_service_dispatch.py`, `test_git_security_compliance.py`) (`Corrected against repository evidence`, `checked in Step 2`).
- No AST shape pin on the `call_tool` branches exists in `tests/mcp_servers/git/`: `tests/mcp_servers/git/test_git_approval_independence.py` scans only for agent/approval identifiers, not handler shape (`Checked in Step 2`).
- `scripts/mcp_servers/git/git_server.py` is 25832 B; the helper adds roughly 20 lines, staying far under the 32768 B module-size gate (`rules/tool-gates.md` `check_module_size.py`) (`Confirmed by repository evidence`, `checked in Step 2`).

## Problem
Each of the six entry-rejection branches re-implements the same three-step shape (audit-variable assignment, log, response assembly), so a change to the rejection contract (log format, response assembly, error-code vocabulary) must be edited in six places inside one 182-line function. After the mcpsrv001 migration removes the assignments, the log-plus-assembly duplication remains in the six branches.

## Reason for Change
Maintainability only: no wrong behavior observed today (`N/A: no observed defect`). The branch shape is stable, so the extraction is a low-risk, quick win (~50 lines, per the report's estimate).

## Implementation Intent
- Add one local `_reject` helper in `scripts/mcp_servers/git/git_server.py` against the post-mcpsrv001 shape: it records the rejection through the span API mcpsrv001 ships, emits the branch log for the logging branches (exact `fmt_kvlog` shape preserved), and assembles the `CallToolResponse` — `_rejection_text(code, detail)` for the five branches that use it, with a custom-text override for the `tool_disabled` branch.
- The six entry-rejection branches each become a single helper call; branches 4 and 6 keep their `details = {"requested_target": requested}` builder line (the details builder stays handler-owned per the mcpsrv001 scope).
- Keep unchanged: the single-`finally` emission structure and emission ownership (the mcpsrv001 span), `_rejection_text` as the text source, the error-code vocabulary, response text, `is_error` flag, log content, and HTTP status.
- The pending-write rejection response at line 524 stays as it is (verified different audit context).
- Behavior-preserving single-file refactor; `tests/mcp_servers/git/` is the behavior lock and passes without modification.

## Requirements
- `REQ-001`: Add the local `_reject` helper in `scripts/mcp_servers/git/git_server.py` and migrate all six entry-rejection branches onto single helper calls; the helper owns rejection recording (the mcpsrv001 span API), the optional branch log, and the response assembly with a custom-text override for the `tool_disabled` branch.
- `REQ-002`: Behavior preservation: response text, `is_error` flag, audit outcome/error_code values, log content, HTTP status, and the emission structure MUST NOT change; the pending-write rejection stays separate; no test file is edited.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Modify: add the local `_reject` helper and migrate the six entry-rejection branches onto single helper calls; remove the now-duplicated assignment/log/return lines from the migrated branches | The six branches repeat the same rejection shape (verified at pre-001 lines 406-459 with per-branch log/details differences recorded in `Background`); after mcpsrv001 the remaining duplication is the log plus response assembly | `REQ-001`, `REQ-002`, `AC-1`, `AC-2`, `AC-3` | `call_tool` AST-measured at lines 368-549 = 182 lines; six `outcome, error_code = "rejected"` assignments at lines 406, 413, 421, 434, 447, 459; `_rejection_text` def at line 198; pending-write response at line 524 with no assignment (dispatch-attributed outcome stays) (`checked in Step 2`) | `tests/mcp_servers/git/test_mcp_git.py`; `tests/mcp_servers/git/test_git_call_tool_validation.py`; `tests/mcp_servers/git/test_git_security_validation.py`; `tests/mcp_servers/git/test_git_service_dispatch.py`; `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/git/test_mcp_git.py` | Pins rejection responses and audit records (including refusal reporting) end-to-end; the primary behavior lock for the migration and the 588-test package baseline | `scripts/mcp_servers/git/git_server.py`, `REQ-002` |
| `tests/mcp_servers/git/test_git_call_tool_validation.py` | Pins the two `validation_error` branches and their response text; the second behavior lock for the migrated branches | `scripts/mcp_servers/git/git_server.py`, `REQ-002` |
| `plans/done/20261224-144430_mcpsrv001_audit-skeleton-unification.md` | The frozen sibling Plan (archived) whose `Design` decisions 2-3 define the span API this helper builds on; the implemented `call_tool` shape it produces is the shape this helper is written against (`Depends on` bullet) | `scripts/mcp_servers/git/git_server.py`, `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): each of the six entry-rejection branches is a single helper call; the assignment/log/return triple no longer appears scattered through `call_tool` — verifiable by reading the handler; the exact `grep` counts depend on the post-mcpsrv001 shape (the Issue's AC-1 defers them, and `Background` records the verified pre-001 counts).
- `AC-2` (`REQ-001`): `call_tool` in `scripts/mcp_servers/git/git_server.py` is shorter than 182 lines by AST measurement at implementation time, and each rejection branch is a single helper call.
- `AC-3` (`REQ-002`): `uv run pytest tests/mcp_servers/git/ -q` passes without modification (baseline: 588 passed, 1 warning), `uv run python tools/run_validation_gates.py` passes, and `git diff --stat tests/` shows no test edit.

## Tests
- Behavior lock (`REQ-002`): `uv run pytest tests/mcp_servers/git/ -q` passes without modification — baseline at plan time: `588 passed, 1 warning in 24.56s` at HEAD `d33c7f0b6`. The five lock files pin the rejection codes, response texts (including the 20 `Tool disabled` pins across `tests/`), and audit records.
- Shape check (`REQ-001`): AC-1/AC-2 are verified by reading the migrated handler and AST-measuring `call_tool` (< 182 lines); no test file edits, so no shape-test update is needed (verified: no AST pin on the branches exists in `tests/mcp_servers/git/`).
- Type and lint (`REQ-002`): `uv run mypy scripts/mcp_servers/git/git_server.py` and `uv run ruff check scripts/mcp_servers/git/` pass.
- Full gates (`REQ-002`): `uv run python tools/run_validation_gates.py` passes (Issue Testing Expectations).

## Documentation Impact
N/A: internal single-module refactor; the Issue records no `docs/` change.

## Assumptions
- Implementation happens after the mcpsrv001 plan's implementation lands; the helper records rejections through the rejection-recording API mcpsrv001's frozen procedure ships: `span.reject(error_code)` (mcpsrv001 procedure doc 01; its doc 06 maps all six branches onto it). The constraint behind it — no `"rejected"` literal in server modules — is mcpsrv001's frozen `Design` decision 3.
- The handler-local `t0` used by the branch log `ms=` values survives mcpsrv001 — confirmed by its frozen procedure (doc 06: `t0` (`:417`) and `import time` stay, and the four log lines keep reading `time.perf_counter() - t0`): the mcpsrv001 span adds its own entry measurement for the audit record, while the `logger.info(fmt_kvlog(...))` lines are observability logs, not audit records, and no mcpsrv001 requirement removes them; if the landed shape differs, the helper receives the elapsed measurement instead (tracked as `UNK-01`).
- The `tool_disabled` branch keeps its custom text `f"Tool disabled: {disabled_reason}"` via the helper's override parameter: unifying it into `_rejection_text` would change the response text (20 test pins) and violate the Issue's behavior-preservation constraint.
- Overlap judgment (Step 8b): the shared `scripts/mcp_servers/git/git_server.py` target with the frozen mcpsrv001 plan is a **sequencing dependency**, not a conflict — mcpsrv001 owns the emission-skeleton migration and the git wrapper delegate, while this Plan's `_reject` helper is built against the handler shape that migration produces; the structured `Depends on` bullet in `Scope` enforces the order, and no design decision in either Plan contradicts the other on this file.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The exact post-mcpsrv001 shape of `call_tool`: the span's rejection-recording method name and whether the handler-local `t0` survives for the branch log lines | Both answers now exist in mcpsrv001's frozen procedure docs (`span.reject(error_code)` — doc 01; `t0` and the four log lines survive — doc 06), but the landed shape can only be observed once that Plan's implementation completes | Re-read the implemented `call_tool` at implementation time per the Issue's AI Implementation Instruction ("re-read the current `call_tool` shape first"); adapt the helper to the shipped API; stop and report if a branch does not fit the helper without a behavior change | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Modify | Low — single-module change; `call_tool` is reached only through this module's MCP tool dispatch, and the response/audit behavior is locked by the five git test files and the 20 `Tool disabled` text pins | N/A: Path A skipped the historical analysis | N/A: Path A skipped the historical analysis | not applicable (rsynced) |

## Design
1. **Helper responsibilities and shape**: `_reject(span, code, detail, *, t0=None, result=None) -> CallToolResponse` — records the rejection through the mcpsrv001 span API, logs only when `t0` is given (branches 4-6, reproducing the exact `logger.info(fmt_kvlog("call_tool", tool=req.name, ms=...))` shape), and returns `CallToolResponse(result=result if result is not None else _rejection_text(code, detail), is_error=True)`. Branch 1 passes `result=f"Tool disabled: {disabled_reason}"`. Exact naming and signature are settled in the implementation procedure; the responsibilities are fixed by `REQ-001` and the Issue's Implementation Intent.
2. **Log placement**: the helper logs before assembling the response, matching today's log-before-assignment order for branches 4-6; branches 1-3 log nothing, matching their verified no-log shape (`Background`, corrected claim).
3. **Details stay handler-owned**: branches 4 and 6 keep their `details = {"requested_target": requested}` line — the details builder is handler-owned under the mcpsrv001 scope, and the helper does not touch details.
4. **Line-524 pending-write rejection stays**: it assembles on the applied path after emission, assigns no audit variables, and shares only the `_rejection_text` builder — a different audit context, kept separate per the Issue's Required Changes (`Background`).
5. **Predictable fallout check** (recorded per `skills/issue-to-plan/workflow-edge.md` Step 3): module size — 25832 B plus roughly 20 lines, far under the 32768 B gate, no split row; skill size — not affected (no instruction file changes); pinned counts — no test pins this handler's shape (verified in `Background`), so no test edit; tool inventory — not affected (no `tools/*.py` added or removed); generated blocks — not affected (no generated-reference domain changed).

## Implementation steps
1. **Phase 1: Re-read the landed shape and extract the helper**
   - [ ] Re-read the implemented `call_tool` in `scripts/mcp_servers/git/git_server.py` after mcpsrv001's implementation; confirm the span rejection-recording API and whether the handler-local `t0` survives (`UNK-01`) (`REQ-001`; `scripts/mcp_servers/git/git_server.py`)
   - [ ] Add the `_reject` helper per `Design` decision 1 and migrate the six entry-rejection branches onto single helper calls; keep the branches 4/6 details-builder lines and the line-524 pending-write response as they are (`REQ-001`; `scripts/mcp_servers/git/git_server.py`)
   - [ ] Run `uv run pytest tests/mcp_servers/git/ -q`, `uv run mypy scripts/mcp_servers/git/git_server.py`, and `uv run ruff check scripts/mcp_servers/git/`; stop and report if a branch does not fit the helper without a behavior change (`REQ-002`; `scripts/mcp_servers/git/git_server.py`)
2. **Phase 2: Validation and gates**
   - [ ] Run `uv run python tools/run_validation_gates.py` and the diff-cover sequence from the Validation plan; verify AC-1 by reading the handler, AC-2 by AST-measuring `call_tool` (< 182 lines), and AC-3 by confirming `git diff --stat tests/` is empty (`REQ-002`; all rows)

### Release units
N/A: no release unit — Phase 1 lands the complete single-file change with its validation; Phase 2 is validation only.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/git/git_server.py` | Unit (behavior lock) | `uv run pytest tests/mcp_servers/git/ -q` | 588 tests pass without modification | `588 passed, 1 warning in 24.56s` (run at plan time, HEAD `d33c7f0b6`) |
| Changed `scripts/` lines (the single row) | Coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` then `uv run coverage xml -q` then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ≥90% of changed `scripts/` lines covered; total `scripts/` coverage not below the CI floor (95%) | at plan time: no `scripts/` change in the working tree; the recorded diff-cover run reports `No lines with coverage information in this diff`; full-suite coverage total 97% |
| `scripts/mcp_servers/git/git_server.py` (AC-2) | Static check | AST line count of `call_tool` (the `ast.AsyncFunctionDef` scan used in `Background`) | `call_tool` shorter than 182 lines after migration | 182 lines (368-549, AST-measured at plan time) |
| Type and lint gates | Static check | `uv run mypy scripts/mcp_servers/git/git_server.py` and `uv run ruff check scripts/mcp_servers/git/` | pass | `Success: no issues found in 134 source files` and `All checks passed!` for the `scripts/mcp_servers/` scope (run at plan time) |
| Full gate suite (AC-3) | Validation | `uv run python tools/run_validation_gates.py` | pass | Not run on host as a standalone step at plan time: the full-suite coverage run above is its superset evidence (only the 2 known baseline failures in `tools/known_test_failures_baseline.txt` scope); hand off to the implementation phase |

## Risks
- **Risk**: the mcpsrv001 implementation lands a branch shape that the helper assumption does not match (span API name, `t0` survival), so the migration stalls mid-way → **Mitigation**: `UNK-01` plus the Issue's AI Implementation Instruction require re-reading the landed `call_tool` first; the stop-and-report rule in Phase 1 prevents a partial migration.
- **Risk**: unifying the `tool_disabled` custom text into `_rejection_text` would change the response text — forbidden by the Issue's Constraints — and diverge from the cross-server `Tool disabled:` convention (the 20 pins sit in the other servers' tests) → **Mitigation**: `Design` decision 1 keeps a custom-text override; no response text is edited; the git package tests pass unmodified as the lock.
- **Risk**: the helper changes the log placement or content for branches 4-6 (e.g. logging after assembly, or a different `ms` format) → **Mitigation**: `Design` decision 2 reproduces the exact `fmt_kvlog` call and order; branches 1-3 log nothing; the git package tests pass unmodified as the lock.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the post-mcpsrv001 `call_tool` shape; add the `_reject` helper; migrate the six entry-rejection branches; run git tests, mypy, ruff | Completed | — | 20261226-025905 | Gated on the mcpsrv001 plan's implementation (`Depends on`) |
| 2 | Run the full validation gates and the diff-cover sequence; verify AC-1/AC-2/AC-3 | Completed | 20261226-025919 | 20261226-025919 | Phase 2 complete: run_validation_gates.py all Pass; diff-cover Total 164 lines, Missing 0, Coverage 100% (>=90%); AC-1/AC-2/AC-3 verified (AC-3: this cycle edited no tests; tree shows only the two pre-existing batch test files); --plan-steps could not map this step (cites no Implementation Target Files path; validation-only), recorded manually |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-221151_01_scripts_mcp_servers_git_git_server.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-141510_mcpsrv002_git-server-rejection-helper.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-152626
- **Evidence revision**: 3ed3f89d0aee41b82a7b53eb352a4586a6543635
- **Related target files**: `scripts/mcp_servers/git/git_server.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes: add the local rejection helper and migrate the six outcome, error_code = rejected branches | `scripts/mcp_servers/git/git_server.py` | 1 | AC-1, AC-2, AC-3 | `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_call_tool_validation.py`, `tests/mcp_servers/git/test_git_security_validation.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_git_security_compliance.py` | Explicit in issue |
| REQ-002 | Issue Constraints: behavior-preserving refactor — response text, is_error, audit values, log content, HTTP status unchanged | `scripts/mcp_servers/git/git_server.py` | 1 | AC-1, AC-2, AC-3 | `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_call_tool_validation.py`, `tests/mcp_servers/git/test_git_security_validation.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_git_security_compliance.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-221151 -->
