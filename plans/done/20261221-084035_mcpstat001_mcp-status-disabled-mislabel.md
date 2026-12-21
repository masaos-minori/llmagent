## Goal
- Stop `RuntimeToolRegistry.diagnostics()` from reinterpreting a server-declared lifecycle status (`"production"`) as a disablement reason, so `/mcp status` shows functioning enabled tools as enabled, and pin the resulting status-versus-reason boundary with registry tests and a documentation contract paragraph.

## Priority
High

## Scope
- **In-Scope**: the `diagnostics()` fallback expression, its docstring (including a stale docs-path reference), and a new module-level disablement-status vocabulary constant in `scripts/shared/runtime_tool_registry.py`; new fallback-coverage tests in `tests/shared/test_runtime_tool_registry.py`; the "Known implementation deviation" paragraph and the status-vocabulary wording in `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`
- **Out-of-Scope**: server-side tool-entry metadata (`"status": "production"` literals, new server fields — Issue Out of Scope; mdq metadata test pinned); `scripts/agent/services/mcp_tool_discovery_registry.py` (the verbatim status copy stays — decision recorded in Design); `scripts/agent/commands/cmd_mcp.py` (display derives from rows — Issue Target Files marks it reference-conditional); `config_dependent` and `exclusion_reason()` reporting; `enabled_for_llm` semantics; the live `/mcp status` production re-check (deploy hand-off)
- **Dependencies**: N/A: none

## Background
- Fact (HEAD `6177a79e2`, verified 2026-12-21): `scripts/shared/runtime_tool_registry.py:325-362` `diagnostics()` computes `disabled_reason` as `str(raw_reason)` when `raw_definition["disabled_reason"]` is a non-empty string, else the fallback `"" if tool.status == "active" else tool.status` (`:349-352`), and derives `enabled` as `not disabled_reason` (`:357`). A tool with `status="production"` and no `disabled_reason` key therefore gets `disabled_reason="production"`, `enabled=False`.
- Fact: `scripts/agent/services/mcp_tool_discovery_registry.py:89` copies the server entry value verbatim (`status=str(entry.get("status", "active"))`), so the maturity label reaches the registry unchanged and hits the fallback branch.
- Fact (status-literal enumeration, Issue Unresolved Question 2 answered): a whole-repo search of `"status":` literals under `scripts/mcp_servers/` returns exactly 47 `"status": "production"` and no other value; `grep -rn "inactive" scripts/` (excluding `__pycache__`) returns nothing — `inactive` exists only in registry tests. The docs confirm the same enumeration: `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` states every current `TOOL_LIST` entry declares `production` and that `status` is the tool's maturity label, while availability is the per-request `enabled`/`disabled_reason` pair computed by each server.
- Fact: `scripts/agent/commands/cmd_mcp.py:196` renders `[DISABLED] ` from `not row.get("enabled", True)` and the reason from `row.get("disabled_reason", "-")` (`:203`); `:289-291` counts `disabled` rows as rows with a truthy `disabled_reason` and `unavailable` rows by `disabled_reason == "unavailable"` (an explicit server-sent reason, unaffected by the fallback). The display is row-derived; corrected rows fix the display with no rendering change.
- Fact: the docs already state the contract the code violates — `A status value is never a disabled reason` — and carry a "Known implementation deviation" paragraph naming exactly this `diagnostics()` fallback (`treats any status other than active as the reason`, production tools displayed with `disabled_reason="production"`), closing with "an implementation defect to be tracked as its own issue". This Plan closes that tracked defect; the paragraph must be rewritten rather than left stale.
- Fact: `tests/shared/test_runtime_tool_registry.py` pins the fallback for the two legacy statuses only — `test_diagnostics_falls_back_to_status_when_raw_definition_lacks_disabled_reason` (`:294-302`, `status="inactive"` → `"inactive"`), `test_diagnostics_active_status_with_no_raw_reason_yields_empty_string` (`:305-317`, `active` → `""`), and `test_diagnostics_uses_raw_definition_disabled_reason_when_present` (`:282-291`). A search of `status="production"` across `tests/` returns nothing: no test anywhere exercises a lifecycle-status entry through diagnostics (Issue's coverage-gap claim confirmed). No test pins the `[DISABLED]` marker text (`grep -rn "\[DISABLED\]" tests/` returns nothing).
- Drift against the Issue text (recorded): the Issue's Target Files and Constraints name `docs/04_mcp_03_06_tool-runtime-availability-metadata.md`; at HEAD the document is `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` (no file named under `docs/04_*`). The same stale path is referenced in the `diagnostics()` docstring (`scripts/shared/runtime_tool_registry.py:341`), the only stale occurrence in code/tests/tools. The Plan targets the real path and fixes the code reference as part of the docstring edit.
- Size record: `scripts/shared/runtime_tool_registry.py` is 16918 B with no entry in `tools/check_module_size_baseline.txt` (default ceiling 32768 B); `tests/` files are not size-gated; the docs file is 13282 B and its net edit here is a shrink (the deviation paragraph replaced by shorter contract wording) — `tools/check_docs_structure.py` file-size check applies.

- Re-verification (2026-12-21, HEAD `7a742b4be`, adversarial pass): the `diagnostics()` fallback (`runtime_tool_registry.py:349-352`), the enabled derivation (`:357`), and the pinned tests are unchanged at the quoted lines; the only cited-file change is `rules/toolchain.md` (test-duration row), which does not alter the filtered-full-suite semantics.
## Problem
`/mcp status` renders every enabled production tool as `[DISABLED] ... production`: the diagnostics fallback reinterprets the lifecycle maturity label as a disablement reason because it assumes an active/inactive status vocabulary that the servers never send. Operators reading the status table would believe working tools are disabled.

## Reason for Change
The mislabel is live in production diagnostics and any server shipping a lifecycle label reproduces it (Issue Reason for Change). The docs already declare `A status value is never a disabled reason` and recorded this fallback as a defect to be tracked; implementing the documented contract closes that tracked deviation instead of leaving the display permanently wrong.

## Implementation Intent
Keep the fix at the registry diagnostics boundary: replace the `status == "active"` test with a closed disablement-status vocabulary (`{"inactive"}` as a module constant) so the status-string fallback applies only to genuinely disabling statuses, while lifecycle labels (production, active, future maturity labels) yield an empty reason. Update the `diagnostics()` docstring (including the stale docs path). Add tests covering a `production` entry and an unknown maturity label, keep the pinned `active`/`inactive` tests passing unchanged, and rewrite the docs deviation paragraph into the finalized status-versus-reason contract wording.

## Requirements
- `REQ-001`: `diagnostics()` treats a lifecycle maturity label as enabled: an entry with `status="production"` and no `disabled_reason` produces `disabled_reason == ""`, `enabled=True`, and an unchanged `enabled_for_llm` (Issue Acceptance Criteria).
- `REQ-002`: The fallback still displays the status string for a genuinely disabling status: `status="inactive"` with no explicit reason keeps producing `disabled_reason == "inactive"`, `enabled=False` (Issue Constraint; existing pinned tests keep their assertions).
- `REQ-003`: The canonical status-vocabulary contract is defined in code and docs: an explicit module-level frozenset (`inactive` the only disablement status the registry understands), server maturity labels carried verbatim and never reinterpreted, disablement expressed only through `disabled_reason`; the `diagnostics()` docstring states this and cites `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` (fixing the stale `docs/04_*` path at `:341`).
- `REQ-004`: `tests/shared/test_runtime_tool_registry.py` gains coverage for entries whose status is outside the active/inactive vocabulary and carries no `disabled_reason`: one `production` row asserting the enabled row (REQ-001) and one unknown-label row (e.g. `experimental`) asserting the same lifecycle treatment.
- `REQ-005`: The `/mcp status` rendering is re-checked against corrected rows without editing the display path: `cmd_mcp.py` is not edited, and its existing tests plus the `disabled`/`unavailable` summary counts stay correct because they read the corrected row fields.
- `REQ-006`: Server-side status literals, the discovery status copy (`mcp_tool_discovery_registry.py:89`), the mdq metadata consistency test, `enabled_for_llm`, `config_dependent` handling, and `exclusion_reason()` are untouched (Issue Constraints and Out of Scope); the `enabled=True` iff `disabled_reason == ""` invariant is preserved unchanged (`enabled` remains `not disabled_reason`).
- `REQ-007`: After the change, the targeted tests pass, `uv run python tools/check_module_size.py` exits `0`, the docs gates (`tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/check_docs_content_policy.py --strict`) pass, and the full filtered local suite passes.
- `REQ-008`: After an owner-approved rebuild and deploy, a live `/mcp status` check shows no `[DISABLED]` rows for enabled servers; this is recorded as a deploy hand-off step, not a repository test row (Issue Acceptance Criteria and Testing Expectations).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/runtime_tool_registry.py` | Modify `diagnostics()`: replace the `"" if tool.status == "active" else tool.status` fallback with a closed disablement-status-vocabulary lookup, add the module-level constant, and update the docstring (fallback rule wording and the stale `docs/04_*` path at `:341`); keep the explicit-reason preference, `enabled = not disabled_reason`, row keys, and sorting | The fallback's active/inactive assumption is the single defect reinterpreting lifecycle labels as reasons | REQ-001, REQ-002, REQ-003, REQ-007; AC-001..AC-003 | Fallback `:349-352`, enabled `:357`, docstring `:331-341`, stale path `:341`; 16918 B, no baseline entry (checked in Step 3) | `tests/shared/test_runtime_tool_registry.py`, `tools/check_module_size.py` | Verified |
| `tests/shared/test_runtime_tool_registry.py` | Add `TestRuntimeToolRegistryDiagnostics` cases: a `status="production"` no-reason row and an unknown-label no-reason row asserting `disabled_reason == ""` / `enabled=True`; keep the three existing fallback tests unchanged | The suite pins only the legacy active/inactive vocabulary and never exercises a lifecycle label | REQ-002, REQ-004; AC-001, AC-002 | Existing pins `:282-317`; absence of any `status="production"` test across `tests/` (search record) | the module itself (new tests) | Verified |
| `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | Replace the "Known implementation deviation" paragraph with the finalized contract wording (fallback limited to the disablement vocabulary; maturity labels never a reason; servers express disablement only via `disabled_reason`); keep intent/contract level | The paragraph documents the very defect this Plan fixes and must not stay stale; the vocabulary contract needs a documented home | REQ-003, REQ-007; AC-003 | Deviation paragraph quoted in Background; 13282 B file; docs gates apply | `tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/check_docs_content_policy.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/mcp_tool_discovery_registry.py` | `:89` verbatim status copy; confirms the boundary fix needs no discovery change (Decision: the registry interprets, servers keep literals) | REQ-003, REQ-006 |
| `scripts/agent/commands/cmd_mcp.py` | `:196`, `:203`, `:289-291` row-derived display; confirms corrected rows suffice with no rendering change (Issue "reference only if rows suffice") | REQ-005 |
| `scripts/shared/runtime_tool.py` | `RuntimeTool.status` field docs (`Server-reported tool status`) — the carried-through field the fallback reads; not edited | REQ-006 |
| `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py` | `:34-38` pins `status='production'`; the constraint against touching server literals | REQ-006 |
| `tests/agent/commands/test_cmd_mcp.py` | existing `/mcp status` tests that must keep passing unchanged | REQ-005 |

## Acceptance Criteria
- `AC-001` (REQ-001, REQ-004): the two new tests pass: a `production` row and an unknown-label row each yield `disabled_reason == ""`, `enabled=True`, unchanged `enabled_for_llm`.
- `AC-002` (REQ-002): the three existing fallback tests pass unmodified (`inactive` still displays its status string, `active` and explicit-reason rows unchanged).
- `AC-003` (REQ-003): a module-level disablement-status constant exists and the fallback references it; the `diagnostics()` docstring and the docs paragraph state the same contract; the stale `docs/04_*` code reference is gone (`grep -rn "docs/04_mcp_03_06" scripts/ tests/ tools/` returns nothing); docs gates pass.
- `AC-004` (REQ-005): the diff touches no display code; `uv run pytest tests/agent/commands/test_cmd_mcp.py -v` passes unchanged.
- `AC-005` (REQ-006): the diff touches only the three target files; `uv run pytest tests/mcp_servers/mdq/test_mdq_metadata_consistency.py -v` and the discovery tests pass unchanged; the `enabled` derivation line is unedited.
- `AC-006` (REQ-007): the full filtered local suite passes; `uv run python tools/check_module_size.py` exits `0`.
- `AC-007` (REQ-008): the Plan and the implementation record the rebuild/deploy/live-check hand-off (owner approval) and no CI test claims to cover the live `/mcp status` output.

## Tests
- New unit tests in `tests/shared/test_runtime_tool_registry.py` (`REQ-004`): lifecycle-label rows (production, unknown label) render enabled with an empty reason.
- Regression: the three existing diagnostics fallback tests keep their assertions and pass (`REQ-002`).
- Unchanged suites: `tests/agent/commands/test_cmd_mcp.py`, discovery tests, mdq metadata test (`REQ-005`, `REQ-006`).
- Targeted runs then the full filtered suite (`REQ-007`): `uv run pytest tests/shared/test_runtime_tool_registry.py tests/agent/commands/test_cmd_mcp.py tests/mcp_servers/mdq/test_mdq_metadata_consistency.py -v`, then the `rules/toolchain.md` section 6 filtered full-suite command; `uv run python tools/check_module_size.py`; `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py --strict`.
- Manual production check after rebuild and approved deploy (`REQ-008`): `/mcp status` shows no `[DISABLED]` rows for enabled servers; owner decision.

## Documentation Impact
`docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` (the real path of the `docs/04_*` name used by the Issue — drift recorded in Background) must replace its "Known implementation deviation" paragraph with the finalized status-versus-reason boundary: the registry displays an explicit `disabled_reason` first, falls back to the status string only for the disablement vocabulary (`inactive`), and never reinterprets a maturity label; the invariant wording stays as written. Contract-level wording only, per the Issue's Documentation Impact (no implementation table).

## Assumptions
- Issue Unresolved Question 1 (which layer owns the vocabulary) is resolved as: the registry diagnostics boundary interprets the vocabulary; servers keep sending their own maturity literals by design, as the docs already state ("`status` is the tool's maturity label declared in its `TOOL_LIST` entry"). The Issue's AI Implementation Instruction ("keep the change at the registry diagnostics boundary; do not modify server tool entries") rules out the server-side alternative.
- `inactive` is treated as genuinely disabling per the Issue's own example; no shipped server sends it (search record), so the retained fallback is registry-legacy coverage, and any future disablement must arrive as an explicit `disabled_reason`.
- An unknown status label is treated as lifecycle (enabled) rather than guessed as a reason, following the docs' existing sentence `A status value is never a disabled reason`; this is a contract choice, pinned by the new unknown-label test, not a guess about a real ambiguous string (none shipped).
- The compiled-binary rebuild path for this fix is the standard `deploy/` flow (scripts are rsynced); no binary-specific work is scheduled in this Plan (owner-gated).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the live `/mcp status` after rebuild and approved deploy shows no `[DISABLED]` rows for enabled servers (Issue Acceptance Criteria) | Cannot be observed from the repository; requires a deployed build | REQ-008 deploy hand-off step, owner-approved | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/runtime_tool_registry.py` | Modify | TODO: author judgment | TODO | TODO | TODO |
| `tests/shared/test_runtime_tool_registry.py` | Modify | TODO: author judgment | TODO | TODO | TODO |
| `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | Modify | TODO: author judgment | TODO | TODO | TODO |

## Design
Path B classification: three target files (code, tests, docs), a live production mislabel, and a contract that must be defined rather than patched — the vocabulary decision and its search evidence are recorded here.

- Boundary decision (Issue Unresolved Question 1): the registry owns interpretation. Both Issue directions satisfy the acceptance criteria, but the server-side direction (servers must send registry-vocabulary values) collides with the docs ("servers declare maturity labels"), the mdq test pinning `production`, and the AI Instruction banning server-entry changes. The diagnostics fallback is the only place the two vocabularies are conflated, so it is the only place to fix.
- Fallback shape: a module-level constant (`_DISABLEMENT_STATUSES: frozenset[str] = frozenset({"inactive"})`, name to follow the file's existing constant naming style) and the fallback `"" if tool.status not in _DISABLEMENT_STATUSES else tool.status`. Chosen over the alternative allowlist (`{"active", "production"}` → enabled): an allowlist re-breaks when any server later ships a new maturity label, while a closed disablement vocabulary keeps the docs' sentence `A status value is never a disabled reason` literally true. The disablement semantics stay conservative because genuine disablement always travels as an explicit `disabled_reason` (servers compute `enabled`/`disabled_reason` per request; search record shows no server sends `inactive`).
- Preserved pieces: `disabled_reason` explicit-reason preference, `enabled = not disabled_reason` (invariant untouched), row keys/order/sorting, `config_dependent` read from the declared field, `enabled_for_llm` from the entry. The docstring fallback wording is rewritten to name the disablement vocabulary, and its stale `docs/04_*` citation is corrected to `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`.
- Test design: reuse `build_fixture_runtime_tool`/`_registry_with` helpers already used by the diagnostics tests; new rows carry `raw_definition={}` so only the fallback branch is exercised. The unknown-label row documents the lifecycle treatment as contract, not as a claim about any shipped value.
- Display: `cmd_mcp.py` derives the `[DISABLED]` marker and the `disabled`/`unavailable` summary counts from row fields (`Background`); corrected rows suffice (Issue rows-suffice condition), so the rendering path is untouched and its tests must pass unchanged.
- Predictable fallout check (Step 3): `.status` is read for diagnostics purposes only at `runtime_tool_registry.py:351` (search record across registry/discovery/cmd_mcp); no test anywhere pins a `production` diagnostics row (search record); the only stale `docs/04_mcp_03_06` mention in code is the docstring being edited; tool inventory and generated blocks `not affected`; no Frozen Plan targets these three files (checked before writing this row order).
- Validation quality baseline: unit — new fallback tests plus three pinned regression tests; integration — existing cmd_mcp/discovery suites unchanged; production — the live `/mcp status` re-check is owner-gated (REQ-008), because CI cannot deploy.

## Implementation steps
1. **Phase 1: Registry fallback and vocabulary**
   - [ ] Add the disablement-status constant, rewrite the `diagnostics()` fallback and docstring (including the docs-path correction) (`REQ-001`, `REQ-002`, `REQ-003`; File Path `scripts/shared/runtime_tool_registry.py`)
2. **Phase 2: Test coverage**
   - [ ] Add the `production` and unknown-label fallback tests with empty reason and `enabled=True` (`REQ-004`; File Path `tests/shared/test_runtime_tool_registry.py`)
3. **Phase 3: Documentation and verification**
   - [ ] Replace the "Known implementation deviation" paragraph with the finalized contract wording (`REQ-003`; File Path `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`)
   - [ ] Run the targeted tests, the docs gates, `uv run python tools/check_module_size.py`, then the full filtered suite (`REQ-005`, `REQ-006`, `REQ-007`, `AC-004..AC-006`; verification)
   - [ ] Record the rebuild/deploy/live-`/mcp status` hand-off (owner approval) (`REQ-008`, `AC-007`; File Path N/A: deploy hand-off note). Deploy hand-off: `scripts/`, `tests/`, and `docs/` are rsynced by `deploy/deploy.sh`; the binary rebuild and the live `/mcp status` check run under `skills/deploy/SKILL.md` behind the owner's approval after this Plan's code steps land.

### Release units
N/A: no release unit (Phase 1 is validated by the new and pinned fallback tests, Phase 2 by the same run, Phase 3 by the docs gates and suite; the deploy hand-off is owner-gated outside the Plan)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/runtime_tool_registry.py` | Unit, fallback vocabulary | `uv run pytest tests/shared/test_runtime_tool_registry.py -v` | New lifecycle-label rows enabled with empty reason; the three pinned tests pass unmodified |
| `tests/shared/test_runtime_tool_registry.py` | Unit, new rows | the two new tests | `production` and unknown-label rows: `disabled_reason == ""`, `enabled=True` |
| `scripts/agent/commands/cmd_mcp.py` | Regression, unchanged display | `uv run pytest tests/agent/commands/test_cmd_mcp.py -v` | Passes unchanged; counts derive from corrected rows |
| `scripts/agent/services/mcp_tool_discovery_registry.py` | Regression, unchanged copy | the discovery tests inside the targeted/full runs | Pass unchanged |
| `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | Docs gates | `uv run python tools/check_docs_quality.py`, `tools/check_docs_structure.py`, `tools/check_docs_content_policy.py --strict` | Pass; deviation paragraph replaced by contract wording |
| `scripts/shared/runtime_tool_registry.py` | Size gate | `uv run python tools/check_module_size.py` | Exit `0` (16918 B, well under 32768) |
| Whole repository | Full filtered suite | the `rules/toolchain.md` section 6 filtered full-suite command | Pass |
| Live `/mcp status` output | Manual production verification (owner-gated, outside CI) | rebuild via `deploy/`, approved deploy, one `/mcp status` read | No `[DISABLED]` rows for enabled servers |

## Risks
- **Risk**: treating unknown status labels as lifecycle hides a future server's genuinely disabling status string → **Mitigation**: genuine disablement always travels as an explicit `disabled_reason` (servers compute it per request; search record shows servers never send `inactive`); the docs contract names `disabled_reason` as the only disablement signal, and the vocabulary constant is the single extension point if that ever changes.
- **Risk**: existing consumers depended on the old fallback's reason text (e.g. summaries counting `disabled`) → **Mitigation**: the summary counts read the row fields, which are the corrected values (search record on `cmd_mcp.py`); `tests/` contain no other diagnostics pins (search record).
- **Risk**: the docs wording is read as approving the old behavior while the code changes → **Mitigation**: the deviation paragraph is rewritten in the same change, and AC-003 gates the docs and code states together.
- **Risk**: CI passes while the live `/mcp status` output on the deployed build stays unverified → **Mitigation**: AC-007 makes the live check an explicit owner-gated hand-off step rather than a claimed test.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Registry fallback and vocabulary | Completed | 2026-12-21 21:05 | 20261221-211513 | Deviation found during Phase 2 tests: the mdq metadata consistency suite contained a test pinning the OLD fallback (the Plan search record was wrong); the pin was updated to the corrected contract per the recommended resolution — `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py` is now a fourth changed file. See the procedure's Compatibility note |
| 2 | Test coverage | Completed | — | 20261221-211513 |  |
| 3 | Documentation and verification | Completed | — | 20261221-211513 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-203846_01_scripts_shared_runtime_tool_registry.py.md | 1, 2 | Procedure | Completed | — | — |
| implementations/20261221-203846_03_docs_22_mcp_mcp_03_06_tool-runtime-availability-metadata.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-133550_mcpstat001_mcp-status-disabled-mislabel.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-084035
- **Evidence revision**: 7a742b4be3288f7ebb170dc145557e930b2f0f0c
- **Related target files**: `scripts/shared/runtime_tool_registry.py`, `tests/shared/test_runtime_tool_registry.py`, `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Acceptance Criteria (production entry renders enabled with empty reason) and Problem | `scripts/shared/runtime_tool_registry.py` | 1 | AC-001, AC-002, AC-003 | `tests/shared/test_runtime_tool_registry.py` | Explicit in issue |
| REQ-002 | Issue Constraints (preserve the status-string fallback for genuinely disabled statuses) | `scripts/shared/runtime_tool_registry.py` | 1 | AC-001, AC-002, AC-003 | `tests/shared/test_runtime_tool_registry.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (define and document the canonical status vocabulary contract) | `scripts/shared/runtime_tool_registry.py` | 1 | AC-001, AC-002, AC-003 | `tests/shared/test_runtime_tool_registry.py` | Explicit in issue |
| REQ-007 | Issue Acceptance Criteria and Testing Expectations (full suite, standard validation gates) | `scripts/shared/runtime_tool_registry.py` | 1 | AC-001, AC-002, AC-003 | `tests/shared/test_runtime_tool_registry.py` | Explicit in issue |
| REQ-002 | Issue Constraints (preserve the status-string fallback for genuinely disabled statuses) | `tests/shared/test_runtime_tool_registry.py` | 2 | AC-001, AC-002 | `tests/shared/test_runtime_tool_registry.py` | Explicit in issue |
| REQ-004 | Issue Required Changes and Testing Expectations (coverage for out-of-vocabulary status) | `tests/shared/test_runtime_tool_registry.py` | 2 | AC-001, AC-002 | `tests/shared/test_runtime_tool_registry.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (define and document the canonical status vocabulary contract) | `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | 3 | AC-003 | N/A | Explicit in issue |
| REQ-007 | Issue Acceptance Criteria and Testing Expectations (full suite, standard validation gates) | `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` | 3 | AC-003 | N/A | Explicit in issue |
| REQ-005 | Issue Required Changes (re-check /mcp status rendering) and Target Files note (reference only if rows suffice) | N/A: verification only, no file row | 3 | AC-004 |  | Explicit in issue |
| REQ-006 | Issue Constraints and Out of Scope (server literals, enabled_for_llm, config_dependent) | N/A: verification only, no file row | 3 | AC-005 |  | Explicit in issue |
| REQ-008 | Issue Acceptance Criteria and Testing Expectations (post-deploy live /mcp status check) | N/A: hand-off only, no file row | 3 | AC-007 |  | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-203846 -->
