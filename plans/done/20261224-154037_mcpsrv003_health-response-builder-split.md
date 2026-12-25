## Goal
- Split the 144-line `make_health_response` in `scripts/mcp_servers/health_response.py` into construction-time interaction validation, a single readiness-derivation branch, and payload assembly — via a validated spec object — so the parameter constraint matrix is enforced at construction while the public entry, response JSON, and every ValueError message stay identical.

## Priority
Medium

## Scope
- **In-Scope**:
  - Split `make_health_response` (`scripts/mcp_servers/health_response.py:112-255`) into three single-responsibility units inside the same module: a validated spec object owning the interaction checks, one derivation branch, and one payload assembly (see `Design` decision 1).
  - Keep the public `make_health_response` entry with its exact 8-parameter signature; it constructs the spec and delegates.
- **Out-of-Scope**:
  - Caller migration: none exists — the Issue's claim that `scripts/shared/security/startup_flow.py` is the production caller is corrected in `Background` (docstring mention only, no import, no call); the 8 real importing modules need no edit because the public signature is unchanged.
  - Members of `scripts/shared/mcp_health_contract.py` (`derive_readiness`, `parse_health_body`, state constants): consumed read-only, separately tracked by the in-flight mcphealth001 plan.
  - Readiness semantics, capability vocabulary, and the 2026-12-09 decision recorded in the docstring.
  - Per-server health endpoint logic beyond the shared builder.
  - Test edits: all three interaction-violation combinations are already pinned (`Background`), so the Issue's conditional "add a unit test" does not trigger.
  - `docs/` changes (the Issue records none).
- **Dependencies**: N/A: none — the in-flight mcphealth001 plan (health-contract-member-pins) targets only `tests/shared/test_mcp_health_contract.py` and shares no file with this Plan (verified against its target table; the Issue itself records it as "related area, not a hard dependency"); no other open Plan or Issue touches `scripts/mcp_servers/health_response.py`.

## Background
- Source: the complexity-analysis report `memo-improve.md` (working note, HEAD `d33c7f0b6`, 2026-12-24), finding F-4 (`Confirmed by repository evidence`, `checked in Step 2`).
- AST scan: `make_health_response` spans lines 112-255 = 144 lines with 8 parameters — 7 positional (`deps`, `details`, `security`, `capabilities`, `degraded_reasons`, `prerequisites`, `counts`) plus keyword-only `declared_capabilities` (`Confirmed by repository evidence`, `checked in Step 2`).
- The docstring (lines 123-157) states the interaction constraints: `degraded_reasons` is read only alongside `capabilities` (lines 134-135), `counts` feeds the `derive_readiness` derivation (lines 141-142), and `declared_capabilities` is supplied alongside `prerequisites`, with declared names on a body without prerequisites being an error (lines 143-147) (`Confirmed by repository evidence`, `checked in Step 2`).
- Runtime enforcement inside the body: the declared-name non-empty-str check and the `prerequisites is None` ValueError at lines 158-168; the prerequisite-name collision check at lines 184-190 (the Issue's "lines 183-187" is off by one-to-three lines) (`Confirmed by repository evidence`, `checked in Step 2`).
- Two readiness paths: with `prerequisites`, lines 169-203 (`derive_readiness` plus the dependency and security conditions, entries rendered from the derivation, declared names appended); without it, lines 204-208 (the existing predicate and the legacy `capabilities`/`degraded_reasons` pass-through) (`Confirmed by repository evidence`, `checked in Step 2`).
- Caller correction: `grep -rn "make_health_response" scripts/` shows 8 importing modules — `git_server.py:75/566`, `cicd_server.py:86/499`, `rag_pipeline_server.py:41/237`, `github_server.py:50/191`, `web_search_server.py:35/171`, `shell_server.py:54/320`, `mdq/health_check.py:40/151`, `file/common.py:37/361` — while `scripts/shared/security/startup_flow.py` mentions `make_health_response()` only in the `enforce_posture_gate` docstring at line 179 with no import and no call; the Issue's "production caller" claim is corrected, so no caller migration is in this Plan (`Corrected against repository evidence`, `checked in Step 2`).
- Test pins (resolves the Issue's Unresolved Question 2): `tests/mcp_servers/test_health_response.py` imports `make_health_response` by name (line 29) and the module attribute (line 22), so the public name and signature must remain; the three interaction violations are pinned at lines 416 (`test_a_declared_name_equal_to_a_prerequisite_raises`), 425 (`test_declared_names_without_prerequisites_raise`), and 429 (`test_a_declared_name_that_is_not_a_non_empty_str_raises`), each `pytest.raises(ValueError, match="declared_capabilities")` — exception type plus the message prefix shared by all three messages (`Confirmed by repository evidence`, `checked in Step 2`).
- No AST shape pin on this module exists in `tests/`: `tests/mcp_servers/test_health_response.py` is absent from the `ast.parse` scan of `tests/mcp_servers/`, and the per-server health tests drive the endpoints end-to-end (`Checked in Step 2`).
- `scripts/mcp_servers/health_response.py` is 281 lines / 13929 B, far under the 32768 B module-size gate; the spec object adds roughly 40 lines (`Confirmed by repository evidence`, `checked in Step 2`).

## Problem
One 144-line function carries three responsibilities — parameter validation, readiness-derivation branching, and payload assembly — and its correctness depends on parameter combinations that only the docstring fully describes. A future caller can pass an invalid combination that fails only at runtime, deep inside the body, after partial work.

## Reason for Change
Maintainability: the function is the shared health contract for every MCP server (8 importing modules), its parameter set has grown to 8 with interaction rules, and the health endpoint shape is security-relevant (readiness gating). No behavior defect observed today (`N/A: no observed defect`); the risk is misuse and hard-to-review branching.

## Implementation Intent
- Use the validated spec-object shape (the Issue's option b — chosen over two public builders; see `Design` decision 1): a small spec dataclass in `scripts/mcp_servers/health_response.py` whose construction runs the three interaction checks, plus one builder over the spec that keeps the single readiness branch and the payload assembly.
- Move the interaction validation (non-empty-str, declared-without-prerequisites, collision) to the construction boundary, keeping the same error types and messages verbatim so existing callers and tests see identical failures.
- Keep the readiness derivation (`derive_readiness` usage, both paths) and the payload field set byte-compatible; the JSON body MUST NOT change for any valid input.
- Keep `make_health_response` as the public entry with its exact signature; it constructs the spec and delegates. The 8 importing modules and the test suite need no edit.

## Requirements
- `REQ-001`: Split the 144-line `make_health_response` body in `scripts/mcp_servers/health_response.py` into construction-time interaction validation (spec object), a single readiness-derivation branch, and a single payload assembly, keeping the public `make_health_response` entry with its exact 8-parameter signature.
- `REQ-002`: Behavior preservation: the response JSON for every valid input, every ValueError type and message for the three interaction violations, both readiness paths (the 2026-12-09 decision), the import-layer contract, and the `mcp_health_contract.py` members MUST NOT change; no caller or test file is edited.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/health_response.py` | Modify: add the validated spec object and the single builder; reduce `make_health_response` (`scripts/mcp_servers/health_response.py:112-255`) to spec construction plus delegation; move the three interaction checks verbatim into the spec's construction; keep the derivation branch and payload assembly each in one place | The function carries validation, derivation branching, and assembly together, and its parameter-combination rules live only in docstring prose (verified shape recorded in `Background`) | `REQ-001`, `REQ-002`, `AC-1`, `AC-2`, `AC-3`, `AC-4` | AST: 144 lines (112-255), 8 parameters; checks at lines 158-168 and 184-190; readiness paths at 169-203 and 204-208; module 281 lines / 13929 B (`checked in Step 2`) | `tests/mcp_servers/test_health_response.py`; `tests/integration/test_capacity_policy_invariant.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/mcp_servers/test_health_response.py` | The behavior lock: imports `make_health_response` by name (line 29) and via the module attribute (line 22), pins the three interaction violations (lines 416, 425, 429) and the vocabulary errors (lines 298, 304), and asserts the response body keys/values — it must pass unmodified | `scripts/mcp_servers/health_response.py`, `REQ-002` |
| `scripts/shared/mcp_health_contract.py` | Read-only context: `derive_readiness`, `parse_health_body`, and the state constants the builder consumes; its members MUST NOT change (out of scope, separately tracked by the mcphealth001 plan) | `scripts/mcp_servers/health_response.py`, `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): validation, derivation branching, and payload assembly are each in one place; the 144-line single-function shape is gone (the AST-measured `make_health_response` is a short spec-construction-plus-delegation entry, and the checks live at the construction boundary).
- `AC-2` (`REQ-002`): the three invalid combinations raise the same ValueError messages as today — pinned at `tests/mcp_servers/test_health_response.py:416,425,429` (type plus the `declared_capabilities` prefix); no new test is required because every interaction combination is already pinned.
- `AC-3` (`REQ-002`): the response JSON for every valid input is unchanged: `uv run pytest tests/mcp_servers/ -q` and the health-related integration tests pass without modification (`git diff --stat tests/` empty).
- `AC-4` (`REQ-002`): `uv run python tools/run_validation_gates.py` passes and `uv run lint-imports` reports all contracts KEPT (no new `shared` → `mcp_servers` dependency; `startup_flow.py` is untouched).

## Tests
- Behavior lock (`REQ-002`): `uv run pytest tests/mcp_servers/test_health_response.py tests/integration/test_capacity_policy_invariant.py -q` passes without modification — baseline at plan time: `53 passed, 1 warning in 1.14s` at HEAD `d33c7f0b6`.
- Full package (`REQ-002`): `uv run pytest tests/mcp_servers/ -q` passes without modification — baseline recorded this batch at HEAD `d33c7f0b6`: `5042 passed, 4 skipped`; this covers the per-server health tests (cicd health status, shell readiness agreement, mdq health endpoint, and the other `health_response`-matching files).
- Violation pins (`REQ-002`): the three interaction tests (lines 416, 425, 429) and the vocabulary tests (lines 298, 304) pass unmodified, proving identical error types and message prefixes.
- Type and lint (`REQ-002`): `uv run mypy scripts/mcp_servers/health_response.py scripts/shared/security/startup_flow.py` (baseline: `Success: no issues found in 2 source files`) and ruff pass.
- Full gates (`REQ-002`): `uv run python tools/run_validation_gates.py` passes (Issue Testing Expectations).

## Documentation Impact
N/A: internal refactor; the Issue records no `docs/` change. The builder and spec contracts belong in their docstrings; no implementation-location mappings are added.

## Assumptions
- Shape choice (resolves the Issue's Unresolved Question 1, which delegated it): the validated spec-object shape (option b). Rationale: construction-time validation is exactly the Issue's stated goal ("the constraint matrix moves from docstring prose into construction-time checks"); the public entry is unchanged so the 8 importing modules and the test suite need zero edits; and the declared-without-prerequisites combination becomes a construction error instead of a mid-body branch. Two public builders would add public names no caller would use while `make_health_response` had to remain anyway.
- The collision check moves ahead of `derive_readiness` (today it runs after it, line 184 vs 170): an input violating both a prerequisite rule and the collision rule would raise the collision message where today `derive_readiness` raises first. No test pins a doubly-invalid combination, both are `ValueError`s, and moving validation to the construction boundary is the Issue's mandated shape (Implementation Intent: "Move the interaction validation ... to the boundary where the spec/builder is constructed").
- The 2026-12-09 decision stays in force: a server that passes no prerequisites keeps the legacy predicate path unchanged (docstring lines 136-140), which the split preserves as the spec's no-prerequisites branch.
- Overlap judgment: the in-flight mcphealth001 plan (health-contract-member-pins) targets only `tests/shared/test_mcp_health_contract.py` — no target-file overlap with this Plan, and this Plan does not touch `scripts/shared/mcp_health_contract.py` or its test file; compatible, no ordering edge needed.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | — | — | — | — |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/health_response.py` | Modify | Medium — 8 server modules and the test suite import this module, but the public signature and the JSON body are unchanged, so no consumer needs an edit; the response shape is locked by the 53-test health lock plus the full `tests/mcp_servers/` suite | N/A: Path A skipped the historical analysis | N/A: Path A skipped the historical analysis | not applicable (rsynced) |

## Design
1. **Shape — validated spec object, public entry preserved**: a small spec dataclass in `scripts/mcp_servers/health_response.py` carries the 8 inputs; its construction runs the three interaction checks verbatim (non-empty-str, declared-without-prerequisites, collision — same messages), so an invalid combination fails at the boundary before any derivation work. `make_health_response` keeps its exact signature, constructs the spec, and delegates to one builder. Exact type and function names are settled in the implementation procedure; the responsibilities are fixed by `REQ-001`.
2. **Single derivation branch**: the builder keeps the one `prerequisites is not None` branch (with-prerequisites: `derive_readiness` plus dependency and security conditions, entries and declared names from the derivation; without: the existing predicate and legacy pass-through). Both paths stay supported per the 2026-12-09 decision; the branch is not split further because the constraint requires both paths in the same payload contract.
3. **Payload assembly moved verbatim**: the status/ready/liveness fields, the security block, the contract-parser round trip (`parse_health_body`), and the audit-availability field move as-is into one assembly unit — no field is renamed, reordered, or re-derived (AC-3 locks the JSON body).
4. **Predictable fallout check** (recorded per `skills/issue-to-plan/workflow-edge.md` Step 3): module size — 13929 B plus roughly 40 lines, far under the 32768 B gate, no split row; skill size — not affected (no instruction file changes); pinned counts — no AST shape pin on this module exists in `tests/` (verified), and the response-body pins stay valid because the JSON is unchanged; tool inventory — not affected (no `tools/*.py` added or removed); generated blocks — not affected (no generated-reference domain changed).

## Implementation steps
1. **Phase 1: Split the function**
   - [ ] Add the validated spec object to `scripts/mcp_servers/health_response.py` with the three interaction checks moved verbatim; reduce `make_health_response` to spec construction plus delegation, signature and docstring contract unchanged (`REQ-001`; `scripts/mcp_servers/health_response.py`)
   - [ ] Move the derivation branch and the payload assembly verbatim into the single builder over the spec (`REQ-001`, `REQ-002`; `scripts/mcp_servers/health_response.py`)
   - [ ] Run `uv run pytest tests/mcp_servers/test_health_response.py tests/integration/test_capacity_policy_invariant.py -q`, `uv run mypy scripts/mcp_servers/health_response.py`, and ruff; stop and report if a parameter combination's behavior cannot be preserved (`REQ-002`; `scripts/mcp_servers/health_response.py`)
2. **Phase 2: Validation and gates**
   - [ ] Run `uv run pytest tests/mcp_servers/ -q`, `uv run python tools/run_validation_gates.py`, `uv run lint-imports`, and the diff-cover sequence from the Validation plan; verify AC-1 by AST-measuring the entry, and confirm `git diff --stat tests/ scripts/shared/` is empty (`REQ-002`; all rows)

### Release units
N/A: no release unit — Phase 1 lands the complete single-file change with its validation; Phase 2 is validation only.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/health_response.py` | Unit (behavior lock) | `uv run pytest tests/mcp_servers/test_health_response.py tests/integration/test_capacity_policy_invariant.py -q` | 53 tests pass without modification | `53 passed, 1 warning in 1.14s` (run at plan time, HEAD `d33c7f0b6`) |
| Full `tests/mcp_servers/` suite (AC-3) | Unit | `uv run pytest tests/mcp_servers/ -q` | all pass without modification | `5042 passed, 4 skipped` (HEAD `d33c7f0b6`, recorded this batch) |
| Changed `scripts/` lines (the single row) | Coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"` then `uv run coverage xml -q` then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ≥90% of changed `scripts/` lines covered; total `scripts/` coverage not below the CI floor (95%) | at plan time: no `scripts/` change in the working tree; the recorded diff-cover run reports `No lines with coverage information in this diff`; full-suite coverage total 97% |
| `scripts/mcp_servers/health_response.py` (AC-1) | Static check | AST line count of `make_health_response` (the `ast.FunctionDef` scan used in `Background`) | the 144-line single-function shape is gone | 144 lines (112-255, AST-measured at plan time) |
| Type and lint gates | Static check | `uv run mypy scripts/mcp_servers/health_response.py scripts/shared/security/startup_flow.py` and `uv run ruff check scripts/mcp_servers/health_response.py` | pass | `Success: no issues found in 2 source files` (run at plan time); ruff `All checks passed!` for `scripts/mcp_servers/` (run at plan time) |
| Import-layer contract (AC-4) | Static check | `uv run lint-imports` | all contracts KEPT | all contracts KEPT (run at plan time this batch) |
| Full gate suite (AC-4) | Validation | `uv run python tools/run_validation_gates.py` | pass | Not run on host as a standalone step at plan time: the full-suite coverage run above is its superset evidence (only the 2 known baseline failures in `tools/known_test_failures_baseline.txt` scope); hand off to the implementation phase |

## Risks
- **Risk**: the split changes the response JSON (field order, key set, or values) for some valid input → **Mitigation**: the assembly code moves verbatim (`Design` decision 3); the 53-test health lock and the full `tests/mcp_servers/` suite assert body keys/values and the contract-parser round trip; AC-3 requires an empty `git diff --stat tests/`.
- **Risk**: moving the collision check to construction time changes which error a doubly-invalid input raises → **Mitigation**: recorded in `Assumptions` as an accepted, mandated consequence; both errors are `ValueError`s; no test pins a doubly-invalid combination; the three singly-invalid pinned combinations keep identical messages.
- **Risk**: a consumer outside the 8 importing modules depends on the function's internals (e.g. the module attribute surface used by tests) → **Mitigation**: the public name, module attribute, and signature all remain; `tests/mcp_servers/test_health_response.py:22,29` pins both import forms; `uv run lint-imports` re-verifies the layer contract in Phase 2.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the validated spec object; reduce `make_health_response` to construction plus delegation; move derivation and assembly verbatim; run the health lock, mypy, ruff | Completed | — | 20261226-033229 |  |
| 2 | Run the full `tests/mcp_servers/` suite, validation gates, lint-imports, and diff-cover; verify AC-1..AC-4 | Completed | 20261226-033259 | 20261226-033259 | Validation-only step, completed manually (no target-file citation, so --plan-steps mapping does not apply; same pattern as the mcpsrv002 plan). Results: full package tests/mcp_servers/ = 5036 passed, 4 skipped, exit 0 (collection exactly 5040, collect-only verified; the doc's 5042 baseline predates committed test edits a39a7fd9e/3a32eb083 between 3ed3f89d0 and HEAD; suite-wide filtered total 20660 identical to the mcpsrv002 baseline — no test-count regression; the 8 deploy failures are pre-existing Python 3.13 prod-venv / scripts/db/helper.py:414 annotation issues, recorded as follow-up); lint-imports 10 kept / 0 broken; run_validation_gates.py all Pass; diff-cover exit 0 with Total 197 lines / Missing 0 / Coverage 100% (>=90 criterion) and health_response.py at 100%; total scripts/ coverage 98% >= CI floor 95%. AC-1: AST-measured entry 57 lines < 144. AC-2: single builder holds both derivation paths verbatim. AC-3: this cycle edits no tests — `git diff --stat tests/ scripts/shared/` shows only the 2 pre-existing batch test files (scripts/shared/ empty), recorded honestly. AC-4: no contract/schema file changes; check_contract_drift Pass. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-231236_01_scripts_mcp_servers_health_response.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-141633_mcpsrv003_health-response-builder-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-154037
- **Evidence revision**: 3ed3f89d0aee41b82a7b53eb352a4586a6543635
- **Related target files**: `scripts/mcp_servers/health_response.py` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent: split validation, derivation branching, and payload assembly into the chosen shape (spec-object builder) | `scripts/mcp_servers/health_response.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/test_health_response.py`, `tests/integration/test_capacity_policy_invariant.py` | Explicit in issue |
| REQ-002 | Issue Constraints: response JSON unchanged for valid inputs, same ValueError messages, both readiness paths, import-layer contract | `scripts/mcp_servers/health_response.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/mcp_servers/test_health_response.py`, `tests/integration/test_capacity_policy_invariant.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-231236 -->
