## Goal
- Make the agent-side audit record's `args_hash` the same digest as `tool_call_state.args_hash` for every argument shape, by computing both through `agent.tool_preparation._canonical_args_hash`, and record in the docs which hashing rule each store uses.

## Priority
High

## Scope
- **In-Scope**: point `build_event` in `scripts/agent/tool_audit.py` at `_canonical_args_hash` (widened to `Mapping`); correct the one existing test that pins the audit-side orjson rule; add tests for non-ASCII, tiny-float, `NaN`, and 64-bit-overflow arguments; correct the three chapters that describe `args_hash`.
- **Out-of-Scope**: the MCP-server ledger rule `scripts/mcp_servers/dispatch.py::_normalize_args_hash` and the integration test that pins its difference, adding `args_hash` to the MCP-side builder, `tool_hash_key` (MD5), `args_preview_hash`, the logical call id, the dedup ledger schema, and any migration or rewrite of stored digests.
- **Dependencies**: Sequencing-only: land after the Plan that renames the call-id generator in `scripts/agent/tool_preparation.py` so the hash change does not move around the rename. The cross-side decision about the MCP-server rule is deferred to the owner (UNK-01) and does not block this Plan. No blocking dependency.

## Background
`args_hash` is produced by three rules. Rule 1 `_canonical_args_hash` (`scripts/agent/tool_preparation.py:105-112`, stdlib `json.dumps(sort_keys, compact separators)`, ASCII-escaping) feeds the execution context, the approval grant, the grant comparison in `scripts/agent/repository_gateway.py:131`, the replay-directive match, and `tool_call_state.args_hash`. Rule 2 (`scripts/agent/tool_audit.py:200-203`, `shared.json_utils.dumps`, orjson) feeds `audit_events.args_hash`. Rule 3 (`scripts/mcp_servers/dispatch.py:108-112`) feeds the dedup ledger.

## Problem
The same call stores two different digests in `tool_call_state` and `audit_events`. Verification reproduced the Issue's non-ASCII divergence (`dc63143f...` vs `c056dd8f...`) and found it is wider than the Issue states: a tiny float diverges (`{"f": 1e-07}` is `1e-07` under rule 1 and `1e-7` under rule 2), U+2028 diverges, `NaN` is emitted as `NaN` by rule 1 but as `null` by orjson so a `NaN` argument and a `None` argument share one audit digest, and an integer above 64 bits makes rule 2 raise `TypeError: Integer exceeds 64-bit range` while rule 1 hashes it. Two further findings: (1) `repository_gateway.py:131` is a third consumer of rule 1 at the authorization boundary that the Issue does not list; (2) the existing test `tests/agent/test_dedup_audit_correlation.py:372` computes its expected `args_hash` with the audit-side rule (`hashlib.sha256(_json_dumps(args)...)`), so it pins the divergent rule rather than the documented contract, and only passes because its arguments are ASCII.

## Reason for Change
This is the only demonstrated incorrect output in the batch, and the documented contract in `scripts/agent/context.py:299-302` already says `args_hash` is the value `_canonical_args_hash` produces.

## Implementation Intent
Treat rule 1 as canonical. Evidence for the choice, derived from the repository rather than decided here: the contract docstring in `context.py` names `_canonical_args_hash` as the definition; the approval grant and the gateway compare against it at the authorization boundary; replay directives and the state row store it, and integration tests pin stored constants of it. Rule 2 feeds only audit rows, which no code compares (`rg args_hash scripts/audit_store scripts/agent/commands` shows only column plumbing), so conforming the audit builder changes new audit digests only and touches no stored authorization value. `build_event` calls the existing function; its parameter type widens to `Mapping[str, Any]`. The fail-closed behavior is unchanged because rule 1 is not changed.

## Requirements
- `REQ-001`: `build_event` computes `args_hash` with `_canonical_args_hash` (no inline `hashlib.sha256(_json_dumps(...))`), and the function accepts `Mapping[str, Any]`; rule 1's serialization is unchanged.
- `REQ-002`: For arguments containing non-ASCII text, a tiny float, `NaN`, U+2028, or an integer above 64 bits, the audit record's `args_hash` equals `_canonical_args_hash(args)` and `tool_call_state.args_hash`.
- `REQ-003`: Correct `tests/agent/test_dedup_audit_correlation.py` so its expected digest comes from `_canonical_args_hash`, and add a non-ASCII variant of the intent/completion correlation assertion.
- `REQ-004`: State in the three chapters which rule each store uses (agent state row and audit record share rule 1; the ledger uses its own normalized hash; the MCP-side audit builder carries none) and which field is safe to join on, without declaring a decision about the MCP-server rule.
- `REQ-005`: No change to the approval-grant, gateway, replay, or state-row digests, to the MCP-server rule, to the integration test that pins the cross-side difference, or to stored rows; no `default=str` is introduced.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_tool_audit.py` | Modify | Add `build_event`-level tests asserting `args_hash == _canonical_args_hash(args)` for the five divergent argument shapes | REQ-002, REQ-005; AC-2 | `tests/agent/test_tool_audit.py:223-262` hosts the `build_event` and `audit_tool_exec` tests; none covers non-ASCII or the other shapes (checked in Step 2) | itself | Verified |
| `tests/agent/test_dedup_audit_correlation.py` | Modify | Compute the expected digest with `_canonical_args_hash` and add a non-ASCII intent/completion case | REQ-003; AC-2, AC-3 | `tests/agent/test_dedup_audit_correlation.py:372` expects `hashlib.sha256(_json_dumps(args)...)` and `:239` already uses `_canonical_args_hash` for the state side (checked in Step 2) | itself | Verified |
| `scripts/agent/tool_preparation.py` | Modify | Widen `_canonical_args_hash` to `Mapping[str, Any]` and state in its docstring that it is the single agent-side `args_hash` rule | REQ-001, REQ-005; AC-1 | `scripts/agent/tool_preparation.py:105-112` defines it; importers `tool_approval.py:49,335` and `repository_gateway.py:33,131` read it (checked in Step 3) | `tests/agent/test_tool_preparation.py`, `tests/agent/test_tool_approval_preflight.py` | Verified |
| `scripts/agent/tool_audit.py` | Modify | Replace the inline orjson hash with `_canonical_args_hash` and drop nothing else | REQ-001, REQ-002; AC-1, AC-2 | `scripts/agent/tool_audit.py:200-203` is the inline rule; `_json_dumps` stays imported for `:137,149`; `agent.tool_preparation` does not import `tool_audit`, so no cycle (checked in Step 3) | `tests/agent/test_tool_audit.py`, `tests/agent/test_dedup_audit_correlation.py` | Verified |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | State the rule behind `args_hash` for the agent-side writer and that the MCP-side builder carries none | REQ-004; AC-4 | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:63` describes the contract fields and the empty MCP-side value (checked in Step 2) | N/A: documentation | Verified |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | State that the ledger's normalized argument hash is its own rule and not the audit `args_hash` | REQ-004; AC-4 | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md:78` calls it "a normalized hash of the arguments" (checked in Step 2) | N/A: documentation | Verified |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify | State which stores share the `args_hash` rule and which join key is safe | REQ-004; AC-4 | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md:48` says two records join on `args_hash` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repository_gateway.py` | Third consumer of rule 1: compares the grant hash with `_canonical_args_hash(args)` at the authorization boundary (`:131`) | REQ-005 |
| `scripts/agent/context.py` | States the contract that `args_hash` equals what `_canonical_args_hash` produces (`:299-302`); becomes true for every shape | REQ-001 |
| `scripts/mcp_servers/dispatch.py` | Holds rule 3, untouched; read to describe it accurately in the docs | REQ-004 |
| `tests/integration/test_shell_audit_correlation.py` | Pins that the agent and ledger hashes differ; stays valid and untouched until the owner decides the cross-side rule | REQ-005 |
| `scripts/shared/json_utils.py` | Source of the orjson rule being removed from the audit builder | REQ-001 |
| `scripts/audit_store/integrity.py` | Confirms `args_hash` is stored per row and the integrity chain is recomputed from stored values, so old rows stay verifiable | REQ-005 |

## Acceptance Criteria
- AC-1: `rg -n "hashlib.sha256\(_json_dumps" scripts` returns no match, and `rg -n "_canonical_args_hash" scripts/agent/tool_audit.py` matches the one call (REQ-001).
- AC-2: for each of the five argument shapes, `build_event(...).args_hash == _canonical_args_hash(args)`, and the new tests fail on the current code and pass after the change (REQ-002).
- AC-3: `uv run pytest tests/agent/test_tool_audit.py tests/agent/test_dedup_audit_correlation.py tests/agent/workflow/test_workflow_state_store.py tests/agent/test_tool_runner.py tests/agent/test_tool_approval_preflight.py tests/agent/test_tool_preparation.py` pass, then `uv run pytest tests/agent` (REQ-002, REQ-003, REQ-005).
- AC-4: the three chapters state the per-store rule and the safe join key, and the doc gates of `rules/tool-gates.md` pass (REQ-004).
- AC-5: `uv run pytest tests/integration/test_shell_audit_correlation.py tests/integration/test_replay_directive_across_restart.py tests/integration/test_call_state_matrix_across_processes.py -m integration` pass unchanged, `uv run mypy scripts` and `uv run ruff check scripts tests` are clean with no new suppression, `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept / 0 broken, and `uv run python tools/check_module_size.py` is ALL OK (REQ-005).

## Tests
- Failing case first: parametrized `build_event` tests for `{"argv": ["git", "commit", "-m", "日本語"], "cwd": "/srv/プロジェクト"}`, `{"f": 1e-07}`, `{"s": "\u2028"}`, `{"nan": float("nan")}`, and `{"n": 2 ** 70}`; confirm they fail before the change (REQ-002).
- `tests/agent/test_dedup_audit_correlation.py`: expected digest from `_canonical_args_hash`; a non-ASCII variant of the intent/completion test (REQ-003).
- Unchanged and must still pass: grant, gateway, replay, state-row, and integration tests that pin rule 1 constants (REQ-005).

## Documentation Impact
Required: three chapters make claims about `args_hash` (REQ-004), located through `docs/00_index.md` task-scope mapping: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, and `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`. Each edit follows `skills/python-documentation/SKILL.md` and the doc gates of `rules/tool-gates.md`; docs stay in English. The docstring claim in `scripts/agent/context.py:299-302` becomes true without an edit.

## Assumptions
- Rule 1 is canonical because the repository already designates it (context contract, authorization boundary, stored constants), not because of a new owner decision; the owner may still choose differently, which would be a separate migration Issue.
- No production code compares an audit record's `args_hash` with another store's value (`rg -n "args_hash" scripts/audit_store scripts/agent/commands` shows column plumbing only), so audit digests for non-ASCII, tiny-float, `NaN`, and U+2028 arguments change going forward without affecting any stored authorization value; rows already written keep verifying because the integrity chain recomputes from stored values.
- A private-name import of `_canonical_args_hash` from `agent.tool_preparation` into `tool_audit.py` matches existing practice (`tool_approval.py` and `repository_gateway.py` do the same) and `agent.tool_preparation` does not import `tool_audit`, so no cycle forms; renaming it public would touch five test modules and is out of scope.
- Overlap on `scripts/agent/tool_preparation.py` with the call-id rename Plan was judged compatible in Step 8b: that Plan changes the generator, this Plan changes `_canonical_args_hash`; the hunks are disjoint and the rename lands first.
- Overlap on `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` with the logical call id ownership Plan was judged compatible in Step 8b: that Plan corrects the module pointer in the paragraph around line 43, this Plan edits the `args_hash` join paragraph around line 48; the hunks are adjacent but disjoint, and whichever lands later re-reads the section.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the MCP-server rule (`dispatch._normalize_args_hash`) should also become the shared rule, and whether `default=str` is acceptable at the authorization boundary | No recorded owner decision; the integration test marks it open | Deferred by the Issue's own instruction: this Plan stops after the agent-side consolidation and leaves rule 3 and its test untouched; the owner may file a follow-up Issue | False |
| UNK-02 | Whether `_canonical_args_hash` should become a public name once three modules import it | No naming convention for cross-module helpers | Left as is to avoid touching five test modules; revisit separately | False |
| UNK-03 | Whether operators have tooling that groups audit rows by `args_hash` for non-ASCII calls | Not traced beyond `scripts/` | Accepted: only new rows change and the previous digests were already inconsistent with the state row | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_tool_audit.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_dedup_audit_correlation.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_preparation.py` | Modify | High | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_audit.py` | Modify | High | 8 | High (91% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Modify | Low | 21 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: seven modification targets on the authorization and audit path.

Architecture: `PYTHONPATH=scripts uv run lint-imports` reports 10 kept, 0 broken at HEAD `ba0a25ccc`. `agent.tool_audit` gains one import of `agent.tool_preparation`; `tool_preparation` imports only `agent.tool_arg_validator` at runtime (stdlib, `jsonschema`) so no cycle forms, and the edge is intra-`agent`, outside every declared contract.

Dependency graph: `rg -n "_canonical_args_hash|args_hash" scripts tests` shows rule 1 consumers (context creation, grant, gateway, replay, state row), the single rule-2 site, and rule 3 only in `mcp_servers`; `build_event` has ten call sites (`tool_audit.py`, `tool_result_audit.py`, `repository_gateway.py`, `audit_event_emitter.py`, `session_title.py`), all of which pass raw argument mappings, so one change reaches every agent audit record.

Consumer scan (change of a computed contract value): every consumer of the stored `args_hash` is a target, a reference, or confirmed read-only (`audit_store/integrity.py` recomputes from stored rows). No schema, column, or DDL changes.

Predictable fallout check: module size - `tool_audit.py` 20278 B and `tool_preparation.py` 14018 B, under 32768 B; skill size, tool inventory: not affected; pinned counts: none; generated blocks: no manifest entry names the hashing rule.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, database, lock, or dependency change, so `ss` and `pip-audit` do not apply. Persisted schema check: no DDL or schema change; the change alters only the value written into an existing column for new rows, recorded under Risks.

Validation quality baseline (HEAD `ba0a25ccc`, 2026-12-15): `radon cc -s` `build_event` B (7), `_canonical_args_hash` A (1); `vulture --min-confidence 80` exit 0 with targets scanned; `bandit -c pyproject.toml` no issues. diff-cover: the changed `scripts/` lines are one call replacement and a type widening, covered by the new and existing audit tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Prove the divergence**
   - [ ] Add the failing `build_event` tests and the non-ASCII correlation case, and correct the expected-digest computation in the existing correlation test; confirm the new cases fail on the current code (REQ-002, REQ-003; `tests/agent/test_tool_audit.py`, `tests/agent/test_dedup_audit_correlation.py`)
2. **Phase 2: Use one rule on the agent side**
   - [ ] Widen `_canonical_args_hash` to `Mapping[str, Any]`, document it as the single agent-side rule, and call it from `build_event`; the Phase 1 tests now pass (REQ-001, REQ-002, REQ-005; `scripts/agent/tool_preparation.py`, `scripts/agent/tool_audit.py`)
3. **Phase 3: Record the per-store rules**
   - [ ] Update the three chapters to state which rule each store uses and which field is safe to join on, then run the doc gates (REQ-004; `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`)
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the validation plan; the source change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-005; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/tool_audit.py`, `scripts/agent/tool_preparation.py` | Unit | `uv run pytest tests/agent/test_tool_audit.py tests/agent/test_dedup_audit_correlation.py tests/agent/test_tool_preparation.py tests/agent/test_tool_approval_preflight.py` | New shape tests fail before Phase 2 and pass after |
| `scripts/agent/` | Unit, authorization and replay | `uv run pytest tests/agent/workflow/test_workflow_state_store.py tests/agent/test_tool_runner.py tests/agent/test_tool_approval_paths.py` | Pass unchanged |
| `scripts/agent/`, `scripts/mcp_servers/` | Integration | `uv run pytest tests/integration/test_shell_audit_correlation.py tests/integration/test_replay_directive_across_restart.py tests/integration/test_call_state_matrix_across_processes.py -m integration` | Pass unchanged |
| `scripts/` | Static and contract | `uv run mypy scripts`; `uv run ruff check scripts tests`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py` | Clean; 10 kept, 0 broken; ALL OK |
| `docs/` | Doc gates | `uv run python tools/run_validation_gates.py` | All applicable doc checkers pass |
| `scripts/agent/` | Suite and coverage | `uv run pytest tests/agent`; `rules/toolchain.md` section 7 sequence | Pass; at or above 90% |

## Risks
- **Risk**: new audit digests for non-ASCII, tiny-float, `NaN`, and U+2028 arguments differ from older audit rows of the same arguments → **Mitigation**: nothing compares them, old rows verify from stored values, and the old digests were already inconsistent with the state row; recorded in Assumptions.
- **Risk**: the audit builder now raises for a value that rule 2 handled, or vice versa → **Mitigation**: rule 1 accepts a strict superset in the cases found (64-bit overflow, `NaN`); non-serializable objects raise `TypeError` under both rules, and the AuditUnavailable policy is unchanged.
- **Risk**: a doc edit overstates a decision about the MCP-server rule → **Mitigation**: the wording states current behavior only; the cross-side decision stays UNK-01.
- **Risk**: the new import creates a cycle between `tool_audit` and `tool_preparation` → **Mitigation**: verified no back-import; `python -c "import agent.tool_audit, agent.tool_preparation"` and `lint-imports` run in Phase 4.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: add the failing shape tests and correct the correlation test (rows 1-2) | Completed | — | 20261215-213710 |  |
| 2 | Phase 2: use `_canonical_args_hash` in `build_event` (rows 3-4) | Completed | — | 20261215-213710 |  |
| 3 | Phase 3: record the per-store rules in three chapters (rows 5-7) | Completed | — | 20261215-213710 |  |
| 4 | Phase 4: verification and deployment hand-off (no target row) | Completed | — | 20261215-213717 | Verification complete: all gates Pass (full suite, diff-cover, pre-commit). Correction to the stale claim: nothing is rsynced for this Plan; /opt/llm/DEPLOYED_REV is 869382f0f (2026-12-02) and tool_preparation.py and tool_audit.py differ there. Deploy stays the user's decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-101937_03_scripts_agent_tool_preparation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-101937_04_scripts_agent_tool_audit.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-101937_05_docs_22_mcp_mcp_02_03_audit-logging-and-errors.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-101937_06_docs_22_mcp_mcp_03_01_dispatch-and-routing.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-101937_07_docs_22_mcp_mcp_06_06_end-to-end-tool-call-tracing.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-141009_mcprev009_single-canonical-args-hash.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-095954
- **Evidence revision**: ba0a25ccc213df3d83b6a88eb6862cbd8de5703d
- **Related target files**: `tests/agent/test_tool_audit.py`, `tests/agent/test_dedup_audit_correlation.py`, `scripts/agent/tool_preparation.py`, `scripts/agent/tool_audit.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`, `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Acceptance Criteria; Step 2 reproduction of five divergent shapes | `tests/agent/test_tool_audit.py` | 1 | AC-2 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints | `tests/agent/test_tool_audit.py` | 1 | AC-2 | `tests/agent/test_tool_audit.py` | Explicit in issue |
| REQ-003 | Step 2: the test computes the expected value with the audit-side rule | `tests/agent/test_dedup_audit_correlation.py` | 1 | AC-2, AC-3 | `tests/agent/test_dedup_audit_correlation.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; `tool_audit.py:200-203`, `tool_preparation.py:105-112` | `scripts/agent/tool_preparation.py` | 2 | AC-1 | `tests/agent/test_tool_preparation.py`, `tests/agent/test_tool_approval_preflight.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints | `scripts/agent/tool_preparation.py` | 2 | AC-1 | `tests/agent/test_tool_preparation.py`, `tests/agent/test_tool_approval_preflight.py` | Explicit in issue |
| REQ-001 | Issue Required Changes; `tool_audit.py:200-203`, `tool_preparation.py:105-112` | `scripts/agent/tool_audit.py` | 2 | AC-1, AC-2 | `tests/agent/test_tool_audit.py`, `tests/agent/test_dedup_audit_correlation.py` | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria; Step 2 reproduction of five divergent shapes | `scripts/agent/tool_audit.py` | 2 | AC-1, AC-2 | `tests/agent/test_tool_audit.py`, `tests/agent/test_dedup_audit_correlation.py` | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact | `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | 3 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact | `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` | 3 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact | `docs/22_mcp/mcp_06_06_end-to-end-tool-call-tracing.md` | 3 | AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-101937 -->
