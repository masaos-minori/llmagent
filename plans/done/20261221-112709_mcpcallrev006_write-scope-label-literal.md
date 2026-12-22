## Goal
- Complete the landed mcpcallrev003 single-source criterion in the debug bucket label: replace the hardcoded `("global:write",)` in `_dag_bucket_label` with a reference to the shared fallback constant.

## Priority
Low

## Scope
- **In-Scope**: one substitution in `_dag_bucket_label` in `scripts/agent/tool_run_recorder.py` (`:67`) plus its import from `shared.resource_scope` (new edge `agent.tool_run_recorder → shared.resource_scope`, permitted direction, precedent at `scripts/agent/tool_scheduler.py:37`).
- **Out-of-Scope**: publicizing private cross-module names (`_FALLBACK_WRITE_SCOPE`, `_scopes_conflict`, `mcp_health._probe_mcp_health_detail`) — the Issue's own Out of Scope, an owner decision recorded in the pass 6 review; the public-alias alternative for this site is recorded in Unknowns; test files (no test asserts the label as a module constant; the existing string pins stay green without edit); `docs/`.
- **Dependencies**: `issues/done/20261219-215123_mcpcallrev003_duplicate-write-scope.md` (landed) — the criterion this completes; it is the reason this Issue exists, not an ordering dependency.

## Background
Verified at current source (Step 2):
- `scripts/agent/tool_run_recorder.py:67` reads `scopes = spec.resource_scopes or ("global:write",)` inside `_dag_bucket_label` (function begins `:62`); the Issue's claim is correct. `rg 'global:write' scripts/agent/tool_run_recorder.py` currently returns that line.
- `scripts/shared/resource_scope.py:71` defines `_FALLBACK_WRITE_SCOPE = "global:write"`; `scripts/agent/tool_scheduler.py:37` already imports it (private name) from `shared.resource_scope`, so the private-name import precedent exists inside `agent/` (checked in Step 2).
- Import-graph safety: `scripts/shared/resource_scope.py` imports only from `shared/` (`:22-29`), so a new `agent.tool_run_recorder → shared.resource_scope` edge creates no cycle; `tool_run_recorder` already imports from `shared` (`shared.json_utils` `:20`, `shared.tool_spec` `:21`) and from `agent` (`:23-25`), and the agent→shared direction is within the import-layer contract (`lint-imports` reports 10 contracts KEPT at HEAD) (checked in Step 2).
- Test pins: the only debug-label string pins are `tests/agent/test_tool_runner.py:2382` (`"DAG_BUCKET: delete_file → resource_scope:global:write"`); `tests/agent/test_tool_run_recorder.py` has no label pins (grep confirms zero `label`/`DAG_BUCKET` hits) (checked in Step 2). Because the constant's value equals the pinned string, the substitution produces byte-identical label output and the pins stay green without edit.
- Adversarial correction to the Issue's Testing Expectations: "targeted pytest on the recorder test module if present" — the module is present but does not cover `_dag_bucket_label`; the actual coverage lives in `tests/agent/test_tool_runner.py` (`Test...` bucket-label case `:2378-2385`). Both modules must be run, not just the recorder module.
- Residual-drift note: the pin at `tests/agent/test_tool_runner.py:2382` hardcodes the string. After this change the label derives from the constant, so a future value change would make that test fail — which is the intended detector behavior (label and pin can no longer drift silently), not a defect the plan removes.
- Documentation Impact confirmed as none: `docs/` describes the fallback as a value behavior (`agent_06_01:45` `:122`, `agent_08_03:50`, `mcp_03_01:135` `:184`) and does not cite this source site; behavior is unchanged, so no docs row (checked in Step 2).
- Path A: 1 target row.

## Problem
A settled single-source rule (mcpcallrev003) has one leftover literal in the debug label; today harmless, but it is the exact duplication shape that rule removed elsewhere.

## Reason for Change
Completing a landed acceptance criterion ("`global:write` is defined in exactly one module") with a one-line substitution; no new design work.

## Implementation Intent
Recorded decisions (recommendations; owner may override — see Unknowns):
- Import route: import `_FALLBACK_WRITE_SCOPE` from `shared.resource_scope` as `tool_scheduler.py` already does (`:37`), and use `(*(_FALLBACK_WRITE_SCOPE,),)` or equivalently `(_FALLBACK_WRITE_SCOPE,)` in the fallback branch, keeping the label output byte-identical. Chosen as the smallest change consistent with existing convention in the same package.
- The public-alias alternative (add `FALLBACK_WRITE_SCOPE` in `shared.resource_scope` and import that) is recorded in UNK-01; not chosen here because the Issue scopes the broader publicization question to the owner and the private-import precedent already exists in `agent/`.
- No behavior change, no test edits, no label text change.

## Requirements
- `REQ-001`: `scripts/agent/tool_run_recorder.py` contains no `global:write` literal; `_dag_bucket_label` reads the fallback from `shared.resource_scope`.
- `REQ-002`: Label output text is byte-identical; the existing string pin at `tests/agent/test_tool_runner.py:2382` stays green without edit.
- `REQ-003`: No scheduler behavior change; no new module; no public API change; the new import edge stays within the import-layer contract.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_run_recorder.py` | Modify: replace the `("global:write",)` literal in `_dag_bucket_label` with the shared `_FALLBACK_WRITE_SCOPE` reference and add the import | REQ-001; the leftover literal is the issue's target | REQ-001; REQ-003 | `scripts/agent/tool_run_recorder.py:67`; constant at `scripts/shared/resource_scope.py:71`; import precedent at `scripts/agent/tool_scheduler.py:37` (checked in Step 2) | `tests/agent/test_tool_runner.py` (`:2382` pin), `tests/agent/test_tool_run_recorder.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/resource_scope.py` | The single-source constant (`:71`); not modified unless the owner selects the UNK-01 alias route | REQ-001 |
| `scripts/agent/tool_scheduler.py` | Establishes the private-name import convention inside `agent/` (`:37`) this plan follows | REQ-001; Implementation Intent |
| `tests/agent/test_tool_runner.py` | Holds the only label string pin (`:2382` `:2378-2385`); must stay green without edit | REQ-002 |
| `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md` | Confirms docs describe the fallback as behavior (`:45` `:122`) and need no edit | Documentation Impact |

## Acceptance Criteria
- AC-1 (REQ-001): `rg 'global:write' scripts/agent/tool_run_recorder.py` returns nothing; the label derives from `_FALLBACK_WRITE_SCOPE`.
- AC-2 (REQ-002): `tests/agent/test_tool_runner.py` bucket-label pin and `tests/agent/test_tool_run_recorder.py` pass without edit; output strings unchanged.
- AC-3 (REQ-003): `lint-imports` reports no new violation; no scheduler or scheduling behavior changes.

## Tests
- REQ-002: targeted pytest on `tests/agent/test_tool_runner.py` (the bucket-label case at `:2378-2385`, which is the actual coverage of `_dag_bucket_label`) and `tests/agent/test_tool_run_recorder.py` (module present but has no label pins — run to confirm its existing pins stay green; adversarial correction recorded in Background). No full-suite run.
- REQ-003: `lint-imports` (import-graph check per the Issue's Testing Expectations fallback).
- diff-cover: a `scripts/` Python file changes, so the gate runs per `rules/toolchain.md` section 7; the changed lines (import and the fallback branch line) are executed by the bucket-label test at `tests/agent/test_tool_runner.py:2378-2385`, so they are expected to stay covered.

## Documentation Impact
None: `docs/` describes the synthetic `global:write` fallback as behavior (`agent_06_01:45` `:122`, `agent_08_03:50`, `mcp_03_01:135` `:184`), none of which cites the changed source line; behavior is unchanged. No test pins the wording.

## Assumptions
- Private-name import is the recorded decision (recorded decision, UNK-01); it matches the existing convention inside `agent/` and the Issue's smallest-change instruction.
- Label output equality assumes the constant's value equals the pinned string, which Step 2 confirms (`resource_scope.py:71` `= "global:write"`).
- The broader private-name publicization question stays with the owner per the Issue's Out of Scope; this plan does not resolve it.
- Alternative considered at Step 3a and not chosen: reuse `_effective_scopes` from `agent.tool_scheduler` (`scripts/agent/tool_scheduler.py:111`), which already applies the "write with no scopes gets the fallback" rule and is equivalent to the label's branch, so the recorder would carry no fallback logic at all and add no `shared` edge. It reaches into the scheduler's private helper and rewrites three lines instead of one literal, beyond the Issue's "reference the shared fallback constant" scope, so the recorded route stays; the owner may select it with UNK-01's alias override.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether this site imports the private `_FALLBACK_WRITE_SCOPE` (current convention) or the owner publicizes it as an alias in `shared.resource_scope` | The pass 6 review recorded the private-name cross-module import question as an owner decision; no recorded preference for this site | Owner decision. Recommended: private import (this Plan's choice), smallest change consistent with `tool_scheduler.py:37`; override: add a public alias in `scripts/shared/resource_scope.py` (would make that file a second target row) and import it in both consumers | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_run_recorder.py` | Modify | Low: debug-only label helper, one new intra-package import edge | 1 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A direct verification (1 row): one substitution plus one import; no new module, no public API change, no scheduler behavior change.
- Import edge: new `agent.tool_run_recorder → shared.resource_scope` edge. Permitted direction (shared must not import agent; `resource_scope.py` imports only `shared/`, verified `:22-29`), and `tool_run_recorder` already depends on `shared` (`:20` `:21`); no cycle, no contract change beyond adding the edge; `lint-imports` reports 10 contracts KEPT at HEAD.
- Consumer scan (`rg`, Step 2): `_dag_bucket_label` is read only by `_log_dag_buckets` (`:77`) inside the same module and by the bucket-label test through captured debug records; no symbol renamed or removed.
- Predictable fallout: none. The `Test...` bucket-label pin at `tests/agent/test_tool_runner.py:2382` stays green because output text is unchanged; no docs pins.
- Post-freeze overlap judgment (Step 8b): `scripts/agent/tool_run_recorder.py` is not targeted by any other Frozen Plan at this run; no overlap to judge. (The `tool_runner.py` cluster — plans `20261221-110131`/`20261221-111017`/`20261221-111717`/`20261221-112226` — does not touch `_dag_bucket_label` or its module.)

## Implementation steps
1. **Phase 1: Substitution**
   - [ ] Import `_FALLBACK_WRITE_SCOPE` from `shared.resource_scope` and replace the literal in `_dag_bucket_label` (REQ-001; `scripts/agent/tool_run_recorder.py`).
2. **Phase 2: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the targeted pytest set in Tests and `lint-imports`, and the fast validation gates for the changed file (REQ-002; REQ-003; `scripts/agent/tool_run_recorder.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_tool_runner.py` | Unit (bucket-label case `:2378-2385`, existing pin `:2382`) | `uv run pytest tests/agent/test_tool_runner.py` | Label strings identical to the pins; green without edit |
| `tests/agent/test_tool_run_recorder.py` | Unit (existing pins, unchanged) | `uv run pytest tests/agent/test_tool_run_recorder.py` | Recorder pins green |
| Import graph | Static check | `uv run lint-imports` | No new violation; the added agent→shared edge keeps contracts KEPT |
| `scripts/agent/tool_run_recorder.py` | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean; `rg 'global:write'` empty on the file; diff-cover reaches `--fail-under=90` on changed lines |

## Risks
- **Risk**: the string pin at `tests/agent/test_tool_runner.py:2382` still hardcodes `global:write`, so a future change to the constant's value breaks the test rather than following silently → **Mitigation**: that failure is the intended drift detector; the plan records it and does not modify the test.
- **Risk**: choosing the private import locks the site to the pre-owner-decision convention; if the owner publicizes the names later, this site must be edited again → **Mitigation**: recorded in Assumptions and UNK-01; the one-line substitution makes the later switch trivial.
- **Risk**: `fill_affected_areas` module-size headroom for `tool_run_recorder.py` is unknown at plan time; adding one import line could approach a module-size limit → **Mitigation**: the tool reports headroom at fill time; a single import line plus one unchanged-length expression is within the reported limit for comparable modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Literal substitution plus import in `_dag_bucket_label` | Completed | — | 20261222-215804 |  |
| 2 | Deploy hand-off and targeted verification | Completed | — | 20261222-215804 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-172031_1_scripts_agent_tool_run_recorder.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-025654_mcpcallrev006_write-scope-label-literal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-112709
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `scripts/agent/tool_run_recorder.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; literal verified at `scripts/agent/tool_run_recorder.py:67`, constant verified at `scripts/shared/resource_scope.py:71`, import precedent at `scripts/agent/tool_scheduler.py:37` | `scripts/agent/tool_run_recorder.py` | Phase 1 | AC-1 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-002 | Required Changes (tests stay green) + Constraints (label text unchanged); pin verified at `tests/agent/test_tool_runner.py:2382`, recorder module verified to have no label pins (adversarial correction) | `scripts/agent/tool_run_recorder.py` | Phase 2 | AC-2 | Validation plan rows 1 and 2 | Confirmed by repository evidence |
| REQ-003 | Constraints (no scheduler behavior change); import-edge safety verified at `scripts/shared/resource_scope.py:22-29` and `scripts/agent/tool_run_recorder.py:20-25` | `scripts/agent/tool_run_recorder.py` | Phase 2 | AC-3 | Validation plan row 3 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-172031 -->
