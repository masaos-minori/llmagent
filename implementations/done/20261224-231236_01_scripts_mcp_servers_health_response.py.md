## Goal

- Satisfy REQ-001 (split the 144-line `make_health_response` body — pre-001
  `scripts/mcp_servers/health_response.py:112-255` — into a validated spec object owning the
  three interaction checks, one derivation branch, and one payload assembly; the public entry
  keeps its exact 8-parameter signature and becomes spec construction plus delegation) and
  REQ-002 (behavior preservation: the response JSON is unchanged for every valid input, the
  three interaction-violation messages stay identical, both readiness paths stay supported,
  and the import-layer contract is untouched; no test file is edited).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- Every structural claim re-verified against the current source at HEAD `3ed3f89d0` (the plan's
  four cited files are unchanged since the plan-evidence HEAD `d33c7f0b6`): the 144-line function
  (`scripts/mcp_servers/health_response.py:112-255`, 7 positional + 1 keyword-only parameter),
  the interaction checks at `:158-168` and `:184-190`, the readiness paths at `:169-203` and
  `:204-208`, and the module at 281 lines / 13929 B.
- The 8 importing modules need no edit (plan Background, line pairs re-verified):
  `git_server.py:75/566`, `cicd_server.py:86/499`, `rag_pipeline_server.py:41/237`,
  `github_server.py:50/191`, `web_search_server.py:35/171`, `shell_server.py:54/320`,
  `mdq/health_check.py:40/151`, `file/common.py:37/361`; `scripts/shared/security/startup_flow.py`
  mentions the entry only in the `enforce_posture_gate` docstring at `:179` (no import, no call),
  so no caller migration exists.
- No AST-shape pin on this module exists in `tests/` (re-verified: no `ast`/`parse`/source-text
  reference to the module in any test file), so the no-test-edit scope holds; the behavior lock
  `tests/mcp_servers/test_health_response.py` plus `tests/integration/test_capacity_policy_invariant.py`
  re-ran at the current HEAD: `53 passed, 1 warning`.
- The doubly-invalid ordering consequence (the collision check moves ahead of `derive_readiness`,
  pre-001 `:184` vs `:170`) is the Plan Assumptions' accepted, mandated consequence: both errors
  are `ValueError`s and no test pins a doubly-invalid combination — the three pinned tests at
  `tests/mcp_servers/test_health_response.py:416,425,429` pass singly-invalid inputs only (the
  collision test at `:416` supplies a valid prerequisite map).
- The frozen dataclass with `__post_init__` validation is the house pattern:
  `scripts/shared/security/result_dto.py:182-199` (`SecurityCheckResult` — already imported by
  this module) and `scripts/mcp_servers/bounded_fetch.py`, `dedup_gate.py`, `dispatch.py`,
  `execution_context.py` (all `@dataclass(frozen=True)`, no `slots`).

## Design decisions

- Settled spec type (Plan Design decision 1 delegates the exact names): `_HealthResponseSpec` (new)
  (new) — a `@dataclass(frozen=True)` carrying the 8 inputs as fields in signature order
  (`deps`, `details`, `security`, `capabilities`, `degraded_reasons`, `prerequisites`, `counts`,
  `declared_capabilities`); its `__post_init__` runs the three interaction checks verbatim, in
  their current relative order, with the same messages.
- Settled builder name: `_build_health_response` (new) — a module-private builder taking the
  spec, destructuring it into locals of the same names, and holding the pre-001 `:169-255` body
  byte-identical: the single `prerequisites is not None` derivation branch plus the payload
  assembly (Plan Design decisions 2 and 3).
- Placement: both units go immediately before `make_health_response` (after
  `audit_availability_state`, pre-001 `:109`) — the entry's delegation reads top-down, and the
  module keeps its helpers-then-entry flow (`dedup_health_details` stays last).
- `make_health_response` keeps its name, exact signature, and the full docstring (pre-001
  `:123-157`) verbatim; its body becomes one keyword construction of the spec plus
  `return _build_health_response(spec)`.
- Import: `from dataclasses import dataclass` (new) goes immediately after the
  `from collections.abc import Mapping, Sequence` line (pre-001 `:24`) — placement verified with
  `ruff check --isolated --select I` (passes) and `ruff format --diff` (no change); every other
  name the new units reference (`CapabilityState`, `SecurityCheckResult`, `SecurityCheckStatus`,
  `SecurityPosture`, `Mapping`, `Sequence`, `JSONResponse`, `derive_readiness`,
  `parse_health_body`, `HEALTH_SCHEMA_VERSION`, `PREREQUISITE_STATE_BY_STATUS`,
  `HEALTH_FIELD_AUDIT_AVAILABILITY`, `CAPABILITY_STATE_OK`, `HEALTH_STATUS_OK`,
  `HEALTH_STATUS_DEGRADED`) is already at module scope.
- The `__post_init__` checks bind `declared = self.declared_capabilities` first; inside
  `if declared is not None:` the non-empty-str loop and the `self.prerequisites is None` raise
  run as today, then the collision on `set(declared) & set(self.prerequisites)` — mypy narrows
  both members after the guard and the raise, so no suppression is needed.

## Alternatives considered

- Two public builders (the Issue's option a): rejected — adds public names no caller would use
  while `make_health_response` had to remain anyway (Plan Assumptions).
- Public (non-underscore) spec and builder names: rejected — expands the module's public surface
  beyond what REQ-001/REQ-002 require; the tests pin only the entry name and the module
  attribute (`tests/mcp_servers/test_health_response.py:22,29`).
- A factory classmethod instead of `__post_init__`: rejected — Plan Design decision 1 puts the
  checks at the construction boundary, and `__post_init__` is the dataclass-native construction
  hook used by the house pattern (`scripts/shared/security/result_dto.py:195`).
- Referencing `spec.deps` etc. at each use site inside the builder: rejected — rewrites every
  reference in the moved body; the local destructure keeps pre-001 `:169-255` byte-identical,
  which is what the verbatim-move guarantee (and AC-3) needs.

## Implementation
### Target file
`scripts/mcp_servers/health_response.py`

### Procedure

1. Add `from dataclasses import dataclass` (new) after the `collections.abc` import per the
   Design decisions import bullet.
2. Add `_HealthResponseSpec` (new) and `_build_health_response` (new) immediately before
   `make_health_response` per Implementation > Method/Details: the frozen dataclass with the 8
   fields and the three verbatim checks in `__post_init__`; the builder's destructure followed
   by the pre-001 `:169-255` body byte-identical; give each unit a short docstring (the spec
   contract, the builder contract — Plan Documentation Impact).
3. Reduce `make_health_response` to the unchanged signature and docstring plus the spec
   construction and delegation (`make_health_response` body: `_HealthResponseSpec(...)` with
   keyword arguments, then `return _build_health_response(spec)`).
4. Run the Phase-1 validation (the health lock, mypy, ruff); stop and report if any parameter
   combination's behavior cannot be preserved (Plan Implementation steps, step 1).

### Method

- The three checks move verbatim: the declared-name non-empty-str loop and the
  `prerequisites is None` ValueError (pre-001 `:158-168`) and the collision check (pre-001
  `:184-190`, message built from `sorted(set(declared_capabilities) & set(prerequisites))`),
  keeping their relative order and exact messages; only the collision check's position changes
  relative to `derive_readiness` (the Plan Assumptions consequence).
- The builder body is the verbatim span pre-001 `:169-255`: the with-prerequisites branch
  (`derive_readiness` + the dependency/security readiness condition + entries rendered from
  `PREREQUISITE_STATE_BY_STATUS` + the declared-names append, `:169-203`), the legacy else
  branch (`:204-208`), `status`/`status_code` (`:209-210`), the payload dict (`:211-219`), the
  audit-availability field, the security block, and the `parse_health_body` round trip
  (`:220-252`), and the `JSONResponse` return (`:255`).
- `__post_init__` shape:

  ```python
  def __post_init__(self) -> None:
      declared = self.declared_capabilities
      if declared is not None:
          for name in declared:
              if not isinstance(name, str) or not name:
                  raise ValueError(
                      f"declared_capabilities: {name!r} is not a non-empty str"
                  )
          if self.prerequisites is None:
              raise ValueError(
                  "declared_capabilities is only accepted alongside prerequisites: a body "
                  "without prerequisites publishes its names through capabilities"
              )
          collision = sorted(set(declared) & set(self.prerequisites))
          if collision:
              raise ValueError(
                  "declared_capabilities: "
                  f"{', '.join(collision)} is a prerequisite name, not a declared one"
              )
  ```

### Details

- Field types mirror the entry's signature annotations exactly (`dict[str, str]`,
  `dict[str, object] | None`, `SecurityPosture | None`, `Mapping[str, CapabilityState] | None`,
  `Sequence[str] | None`, `Mapping[str, SecurityCheckResult] | None`, `Mapping[str, int] | None`,
  `Sequence[str] | None`); `from __future__ import annotations` (pre-001 `:20`) is already in
  place, so all forward references resolve.
- The non-empty-str check keeps its `isinstance` guard: the annotation says `str`, but the check
  stays defensive for untyped callers, exactly as today (pre-001 `:160`); mypy treats the guard
  the same way it does in the current body (the current module passes mypy with this shape).
- The delegation construction uses keyword arguments in signature order; the builder destructure
  assigns the 8 locals in the same order before the moved body.
- Untouched: the module docstring, the `HEALTH_STATUS_OK`/`HEALTH_STATUS_DEGRADED` constants
  (pre-001 `:47-48`), `capability_state_for_level` (pre-001 `:56-76`), `audit_availability_state`
  (pre-001 `:79-109`), `dedup_health_details` (pre-001 `:258-281`), and every import line except
  the one addition.
- The entry docstring (pre-001 `:123-157`) stays on `make_health_response` — it documents the
  public contract, including the Raises list that the construction-boundary checks now enforce.

## Compatibility considerations

- Behavior-preserving single-module refactor: same JSON body for every valid input (the assembly
  moves verbatim; AC-3), the same three `ValueError` messages (pinned at
  `tests/mcp_servers/test_health_response.py:416,425,429` with the shared `declared_capabilities`
  prefix; the vocabulary pins at `:298,304` exercise the unchanged `parse_health_body` round
  trip), and both readiness paths stay supported (the 2026-12-09 decision recorded in the
  docstring survives as the builder's else branch).
- The public entry, its signature, and the module attribute surface are unchanged, so the 8
  importing modules and the test suite need zero edits; `uv run lint-imports` re-verifies the
  layer contract (no new `shared` → `mcp_servers` dependency; `scripts/shared/security/startup_flow.py`
  untouched).
- The only observable difference: an input violating both a prerequisite rule and the collision
  rule raises the collision message where today `derive_readiness` raises first — accepted per
  the Plan Assumptions; both are `ValueError`s and no test pins the combination.

## Security considerations

- No new data path: the checks validate the same inputs with the same messages, and the payload
  assembly — including the counts-are-numbers-only comment (pre-001 `:249-251`) and the
  audit-availability reporting from the client state — moves verbatim. The declared-name check
  keeps its defensive `isinstance` guard for untyped callers.

## Rollback considerations

- Single revert of the module change restores the pre-split shape; no persistence, config, or
  protocol migration is involved, and this Plan has no sibling dependency (dependency order:
  Ready, no gate).

## Validation plan

- `uv run pytest tests/mcp_servers/test_health_response.py tests/integration/test_capacity_policy_invariant.py -q`
  — `53 passed, 1 warning` without modification (plan-time baseline `1.14s` at HEAD `d33c7f0b6`;
  re-verified at HEAD `3ed3f89d0`: `53 passed, 1 warning in 1.44s`).
- `uv run mypy scripts/mcp_servers/health_response.py scripts/shared/security/startup_flow.py` —
  `Success: no issues found in 2 source files` (re-verified at the current HEAD);
  `uv run ruff check scripts/mcp_servers/health_response.py` — `All checks passed!` (re-verified).
- AC-1: AST-measure the entry — the 144-line single-function shape is gone:
  `uv run python -c "import ast; t = ast.parse(open('scripts/mcp_servers/health_response.py').read()); f = next(n for n in ast.walk(t) if isinstance(n, ast.FunctionDef) and n.name == 'make_health_response'); print(f.end_lineno - f.lineno + 1)"`
  prints well under 144 (the entry keeps the ~35-line docstring plus the signature and the
  delegation); the checks live in `_HealthResponseSpec.__post_init__`.
- Full package (AC-3): `uv run pytest tests/mcp_servers/ -q` — all pass without modification
  (plan-time baseline `5042 passed, 4 skipped` at HEAD `d33c7f0b6`; re-verified at HEAD
  `3ed3f89d0`: `5042 passed, 4 skipped, 1 warning in 493.94s`).
- Import-layer contract and gates (AC-4): `uv run lint-imports` — all contracts KEPT;
  `uv run python tools/run_validation_gates.py` — pass.
- Diff-cover: ≥90% of changed `scripts/` lines via
  `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`,
  then `uv run coverage xml -q`, then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`;
  total `scripts/` coverage not below the CI floor (95%).
- `git diff --stat tests/ scripts/shared/` — empty (AC-3/AC-4: no test or contract edit).
- Doc checkers on this document: `uv run python tools/detect_stale_references.py` (this file),
  `tools/check_workitem_traceability.py --file`, `tools/check_workitem_structure.py --file` — no findings.

## Completion criteria

- `_HealthResponseSpec` (new) exists with the 8 fields in signature order and the three verbatim
  checks in `__post_init__`; `_build_health_response` (new) holds the derivation branch and the
  payload assembly byte-identical to pre-001 `:169-255`; `make_health_response` measures well
  under 144 lines (AST) with its signature and docstring unchanged.
- The named tests, mypy, ruff, `uv run lint-imports`, and the gate suite pass;
  `git diff --stat tests/ scripts/shared/` is empty.

## Out of Scope

- The 8 importing modules' call sites and `scripts/shared/security/startup_flow.py` (docstring
  mention only — no caller migration exists).
- Members of `scripts/shared/mcp_health_contract.py` (`derive_readiness`, `parse_health_body`,
  the state constants): consumed read-only, separately tracked by the mcphealth001 plan.
- Readiness semantics, the capability vocabulary, and the 2026-12-09 decision recorded in the
  docstring; per-server health endpoint logic beyond the shared builder.
- Test edits (all interaction combinations are already pinned) and `docs/` changes (Plan
  Documentation Impact: N/A — the spec and builder contracts live in their docstrings).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `dataclasses` import, `_HealthResponseSpec` (new), and `_build_health_response` (new) per Implementation > Procedure/Method/Details | Completed | 20261226-031403 | 20261226-031403 | Added `from dataclasses import dataclass` after the collections.abc import (ruff check I passes); `_HealthResponseSpec` added as `@dataclass(frozen=True)` with the 8 fields in signature order and `__post_init__` running the three interaction checks verbatim (non-empty-str loop with defensive isinstance, prerequisites-is-None raise, collision on `set(declared) & set(self.prerequisites)`) with identical messages and relative order; `_build_health_response` added destructuring the spec into the 8 same-name locals and holding the moved body: with-prerequisites branch (derive_readiness + readiness condition + entries rendering + guard-kept declared-name append, minus the moved collision lines), legacy else branch, status/status_code, payload assembly, audit-availability field, parse_health_body round trip, JSONResponse return; both units placed immediately before `make_health_response` after `audit_availability_state`; ruff format --diff: already formatted |
| 2 | Reduce `make_health_response` to spec construction plus delegation (signature and docstring unchanged) | Completed | 20261226-031403 | 20261226-031403 | `make_health_response` reduced to `_HealthResponseSpec(...)` keyword construction in signature order plus `return _build_health_response(spec)`; signature (7 positional + 1 keyword-only) and the full docstring verified unchanged in the file; AC-1: AST-measured 57 lines, well under 144; module now 324 lines (plan fallout estimate ~+40 confirmed; far under the 32768 B gate) |
| 3 | Run the Phase-1 validation (health lock, mypy, ruff); stop and report if any combination's behavior cannot be preserved | Completed | 20261226-031403 | 20261226-031403 | Phase-1 validation passed with no stop condition: tests/mcp_servers/test_health_response.py + tests/integration/test_capacity_policy_invariant.py = 53 passed, 1 warning (exact baseline); mypy doc-specified invocation (health_response.py + startup_flow.py) Success: no issues found in 2 source files; ruff check All checks passed; behavior preserved (three violation messages, both readiness paths, JSON body — all pinned tests pass unmodified) |
| 4 | Run the Phase-2 gates per Validation plan (full suite, gate suite, lint-imports, diff-cover); verify AC-1..AC-4 and the empty test/contract diff | Completed | 20261226-033229 | 20261226-033229 | Phase-2 passed. (1) Full package `uv run pytest tests/mcp_servers/ -q`: 5036 passed, 4 skipped, 1 warning, exit 0 (468s). The doc's 5042 figure was measured at HEAD `3ed3f89d0` (doc authoring, 2026-12-24); committed history since then modified tests/mcp_servers/ (e.g. a39a7fd9e 'remove weak asserts', 3a32eb083 shell split), and the current collection is exactly 5040 (collect-only verified) = 5036 passed + 4 skipped; this cycle edits no tests. Suite-wide filtered run total 20660 (8 failed + 20652 passed) is identical to the mcpsrv002 baseline (9 failed + 20651 passed; the b04 xdist flake passed this time) — no test-count regression. The 8 failures are the pre-existing deploy failures (Python 3.13 prod venv eagerly evaluates the scripts/db/helper.py:414 annotation), out of scope for this batch, recorded as follow-up. (2) `uv run lint-imports`: 10 kept, 0 broken (AC-4). (3) `uv run python tools/run_validation_gates.py`: all checkers Pass (fast mode, 29 changed files). (4) diff-cover: exit 0 — Total 197 lines, Missing 0, Coverage 100% (>=90% criterion met); health_response.py listed at 100%; server entry points excluded by the [tool.coverage.run].omit policy as with mcpsrv002. (5) Total scripts/ coverage 98% >= the CI floor 95% (ci.yml `coverage report --format=total --fail-under=95`). (6) AC-1: AST-measured entry 57 lines < 144. (7) `git diff --stat tests/ scripts/shared/`: scripts/shared/ empty; tests/ carries exactly the 2 pre-existing batch test files (tests/deploy/test_setup_services_eventbus.py and tests/mcp_servers/file/test_file_call_tool_audit_branches.py — the latter a rename-only shape change with identical parametrize counts); recorded honestly as for mcpsrv002 — this cycle's edits touch no tests. (8) Doc checkers (detect_stale_references, check_workitem_traceability, check_workitem_structure): no findings. |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261224-141633_mcpsrv003_health-response-builder-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261224-154037_mcpsrv003_health-response-builder-split.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-231236
- **Related target files**: `scripts/mcp_servers/health_response.py`