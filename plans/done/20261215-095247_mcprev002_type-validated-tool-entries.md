## Goal
- Give the MCP tool discovery fetch layer a validated entry type so `_build_runtime_tools` no longer needs twelve `# type: ignore[arg-type]` suppressions, with one documented narrowing boundary at the place where validation happens.

## Priority
Medium

## Scope
- **In-Scope**: declare a `ValidatedToolEntry` TypedDict in `scripts/agent/services/mcp_tool_discovery_fetch.py`; make `_validate_entry` return it after validation; change `_RawEntry` to carry it; delete the twelve suppressions in `scripts/agent/services/mcp_tool_discovery_registry.py`; add one test that pins `raw_definition` carrying producer extras.
- **Out-of-Scope**: `validate_tool_schema_v2` and its checks, `build_runtime_tool` parameter types and `None` rejection, the server-side `McpTool` TypedDict, the filtering semantics of `_build_runtime_tools`, `RuntimeTool` fields, and adding an element check for `capabilities`.
- **Dependencies**: N/A: none. Sequencing-only: the `cfg` typing Plan for the status probe touches a different file, so order is free.

## Background
`_RawEntry` is `tuple[str, str, dict[str, object]]`. `_validate_entry` proves the concrete type of each field through `_entry_schema_error`, `_entry_optional_field_error`, and `shared.resource_scope.validate_tool_schema_v2`, then returns the same dict, so `_build_runtime_tools` suppresses twelve `arg-type` errors by comment (`scripts/agent/services/mcp_tool_discovery_registry.py:90-112`). `warn_unused_ignores = true` means each suppression can be removed only with a real narrowing.

## Problem
The justification for each suppression lives in another module and is asserted in prose. Verification against the tree and scratch mypy runs found three constraints the Issue's primary approach does not meet: (1) the five closed-set fields (`agent_safety_tier`, `side_effect_class`, `retry_policy`, `reconciliation_policy`, `preview_capability`) and `resource_scope_keys` cannot be narrowed to their `Literal` types by local `isinstance` or `x in frozenset(get_args(...))` checks - a scratch mypy run rejected `E(t=x)` with `Incompatible types (expression has type "str", TypedDict item "t" has type "Literal['a', 'b']")` - so the Issue's documented fallback (one boundary `cast`) is the only workable form; (2) a TypedDict is not assignable to `dict[str, Any]` (scratch run: `Incompatible return value type (got "E", expected "dict[str, Any]")`), but the registry passes `raw_definition=entry` to `build_runtime_tool(raw_definition: dict[str, Any] | None)`, so that argument needs `dict(entry)`; (3) the list check for `capabilities` does not check element types (`_entry_optional_field_error` and `validate_tool_schema_v2` have no element check), so typing the field as `list[str]` states a property no validator proves.

## Reason for Change
Keeps type claims at the single place that proves them and removes the largest cluster of suppressions in the services package.

## Implementation Intent
Declare `ValidatedToolEntry` (required fields typed like `build_runtime_tool`'s parameters; `status`, `enabled`, `capabilities`, `config_dependent` as `NotRequired`) next to `_RawEntry`. `_validate_entry` keeps all checks and ends with one `cast(ValidatedToolEntry, entry)` whose docstring states which functions establish the facts and that `capabilities` elements are not checked today. `_RawEntry` becomes `tuple[str, str, ValidatedToolEntry]`. The registry reads typed fields and passes `raw_definition=dict(entry)`.

## Requirements
- `REQ-001`: Declare `ValidatedToolEntry` with fields typed to match `build_runtime_tool` (`description: str`, `inputSchema: dict[str, Any]`, `is_write`/`requires_serial`/`idempotency_required: bool`, `resource_scope_kind`/`policy_version: str`, `resource_scope_keys: Mapping[str, ResourceKeyKind]`, the five `Literal` policy fields) plus `NotRequired` `status`, `enabled`, `capabilities`, `config_dependent`.
- `REQ-002`: `_validate_entry` returns `ValidatedToolEntry | None` after the existing checks through one documented boundary `cast`; no check is added, removed, or reordered, and the finding texts are byte-identical.
- `REQ-003`: `_RawEntry` becomes `tuple[str, str, ValidatedToolEntry]` and every unpacking site (`mcp_tool_discovery.py`, `mcp_tool_discovery_registry.py`) type-checks.
- `REQ-004`: Delete all twelve `# type: ignore[arg-type]` markers and their justification comment in `_build_runtime_tools`, with `raw_definition=dict(entry)` as the typed way to pass the verbatim definition.
- `REQ-005`: Behavior is unchanged: the same finding text and status for malformed entries, no registration of rejected entries, `build_runtime_tool` defaults and `None` rejection untouched, `config_dependent` carried only when present (REQ-007 of the schema-2.1 work), and `raw_definition` still holds every producer field including extras.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/services/test_mcp_tool_discovery.py` | Modify | Add one test that a registered tool's `raw_definition` equals the producer entry including extra fields, guarding the `dict(entry)` change | REQ-005; AC-4 | `tests/agent/services/test_mcp_tool_discovery.py:3355-3400` builds entries for `_build_runtime_tools`; no test asserts `raw_definition` content for discovery (rg `raw_definition` finds only `tests/shared`) (checked in Step 3; stale: `rg -l raw_definition tests` also matches `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py` and `tests/agent/` helper/policy modules — the operative claim, that this test file asserts nothing about `raw_definition`, holds) | itself | Verified |
| `scripts/agent/services/mcp_tool_discovery_fetch.py` | Modify | Declare `ValidatedToolEntry`, change `_RawEntry`, and return the typed entry through one documented `cast` in `_validate_entry` | REQ-001, REQ-002, REQ-003, REQ-005; AC-1, AC-2, AC-5 | `scripts/agent/services/mcp_tool_discovery_fetch.py:43` defines `_RawEntry`, `:94-118` `_validate_entry`, `:188-200` `_normalize_entries` (checked in Step 3) | `tests/agent/services/test_mcp_tool_discovery.py` | Verified |
| `scripts/agent/services/mcp_tool_discovery_registry.py` | Modify | Delete the twelve suppressions and pass `raw_definition=dict(entry)` | REQ-003, REQ-004, REQ-005; AC-1, AC-3 | `scripts/agent/services/mcp_tool_discovery_registry.py:87-112` holds the twelve `type: ignore[arg-type]` (`rg -c` = 12) (checked in Step 3) | `tests/agent/services/test_mcp_tool_discovery.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/runtime_tool.py` | Declares `build_runtime_tool` parameter types (`:112-137`) and its `None` rejection that must stay unchanged | REQ-001 |
| `scripts/shared/resource_scope.py` | `validate_tool_schema_v2` is the single schema authority and `get_args`-derived vocabularies (`:89`); it must not be duplicated | REQ-002 |
| `scripts/shared/tool_metadata.py` | Declares the `Literal` aliases the TypedDict reuses | REQ-001 |
| `scripts/agent/services/mcp_tool_discovery.py` | Calls both halves and unpacks `_RawEntry` (`:78,200-227`) | REQ-003 |
| `scripts/mcp_servers/models.py` | Server-side `McpTool` TypedDict; not reused so the agent's validated shape stays decoupled from the response shape | REQ-001 |

## Acceptance Criteria
- AC-1: `rg -c "type: ignore" scripts/agent/services/mcp_tool_discovery_registry.py` reports no match, and `_RawEntry` no longer names `dict[str, object]` (REQ-003, REQ-004).
- AC-2: `_validate_entry`'s docstring names the functions that establish each fact and states that `capabilities` elements are not checked; `rg -c "cast(" scripts/agent/services/mcp_tool_discovery_fetch.py` reports exactly one (REQ-002).
- AC-3: `uv run mypy scripts/agent/services` passes with no new suppression and `uv run ruff check scripts/agent/services` is clean (REQ-004).
- AC-4: the new `raw_definition` test passes before and after the change, and `uv run pytest tests/agent/services` then `uv run pytest tests/agent` pass with the malformed-entry finding assertions unchanged (REQ-005).
- AC-5: `uv run python tools/check_module_size.py` reports ALL OK, `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept / 0 broken, and `uv run python tools/generate_reference_table.py --check` shows no drift (REQ-003).

## Tests
- Characterization first: add the `raw_definition` test (a registered tool's `raw_definition` includes an extra key such as `disabled_reason`) and run it green before touching the source (REQ-005).
- Existing malformed-entry tests in `tests/agent/services/test_mcp_tool_discovery.py` (including `test_malformed_capabilities_produces_warning_not_fatal`) stay unchanged and pass, proving identical findings (REQ-002, REQ-005).
- Typing proof: temporarily change one field in `ValidatedToolEntry` to `object` in a scratch copy and confirm mypy reports the error in the registry (REQ-001, REQ-004).

## Documentation Impact
N/A: `docs/22_mcp/mcp_07_tool_schema_export_policy.md` and `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md` describe the field contract, not the Python shape of `_RawEntry`; the new TypedDict is a private module name (REQ-001). `uv run python tools/generate_reference_table.py --check` confirms no drift.

Correction (2026-12-15, procedure 02 Step 3a): only the first sentence holds. The name `ValidatedToolEntry` is not `_`-prefixed, so `tools/generate_reference_table.py` `_extract_public_top_level_symbols` treats it as a guarded public symbol in the generated-reference `scripts/agent/` domain; `--check` failed on `registry/manifests/agent_api.yaml` after the change (the baseline run before the change was clean). Fixed by running `--manifests`, which added one manifest entry and one row in `docs/23_agent/agent_14_reference-api-subpackages-generated.md`. Keeping the plan's name was chosen over renaming to `_ValidatedToolEntry`, because the target-file row names `ValidatedToolEntry` and the manifest row is the documented remedy for this gate.

## Assumptions
- A TypedDict is a plain `dict` at runtime, so tests that build entries as dict literals keep working; the repository's mypy scope (`pyproject.toml` `files`: `scripts/`, `tests/eventbus`, `tools/`) does not type-check `tests/agent/services`, so the stale `dict[str, object]` annotations in that test file are not a gate failure.
- `dict(entry)` is acceptable for `raw_definition`: `RuntimeTool.raw_definition` is read only through `.get("disabled_reason")` (`scripts/shared/runtime_tool_registry.py:347`) and compared by equality in tests, so a shallow copy preserves every observable value.
- `capabilities` is typed `list[str]` to match `RuntimeTool.capabilities: tuple[str, ...]` while the validators check only that it is a list; adding an element check is a behavior change and is out of scope.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a documented single `cast` at the validation boundary is acceptable to the maintainer | No written rule; `rules/coding.md` governs only `# type: ignore`, `# noqa`, and `# nosec` | Implementer records the choice in `_validate_entry`'s docstring; the Issue itself names this as the fallback | False |
| UNK-02 | Whether `capabilities` elements should be validated as `str` | Neither validator checks elements; the server-side `McpTool` model has no `capabilities` field | File a separate Issue if wanted; this Plan keeps today's behavior | False |
| UNK-03 | Whether the validated type belongs in `agent/services/` or should mirror the server `McpTool` | No document states the intent | Plan chooses `agent/services/` (agent-side shape, no new cross-package edge); revisit only on maintainer objection | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/services/test_mcp_tool_discovery.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/mcp_tool_discovery_fetch.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/mcp_tool_discovery_registry.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |

## Design
Path A (3 files; `_RawEntry`, `_validate_entry`, and the new TypedDict are private module names, no schema change). Evidence from Step 3: importers of `_RawEntry` are `mcp_tool_discovery.py` and `mcp_tool_discovery_registry.py` only; `agent -> shared` and `agent -> mcp_servers` edges are unchanged and the new TypedDict imports only `shared.tool_metadata` and `shared.runtime_tool` names the module already depends on.

Why a single `cast`: scratch mypy runs show (a) `str` is not narrowed to a `Literal` by `isinstance` plus `in frozenset(get_args(...))`, (b) TypedDict is not `dict[str, Any]`. The `cast` is not a `type: ignore`, so `rules/coding.md` suppression governance does not apply, and it replaces twelve distributed suppressions with one at the location of the proof.

Validation quality baseline (HEAD `ba0a25ccc`, 2026-12-15): `radon cc -s` `_validate_entry` B (6), `_normalize_entries` A (4), `_build_runtime_tools` A (4); `vulture --min-confidence 80` exit 0 with both targets scanned; `bandit -c pyproject.toml` no issues. Module sizes 9510 B (fetch) and 8472 B (registry), far below the 32768 B gate. diff-cover: the new lines are type declarations and one `cast`, covered by the existing discovery tests; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Characterize `raw_definition`**
   - [ ] Add the test and run it green on the current code (REQ-005; `tests/agent/services/test_mcp_tool_discovery.py`)
2. **Phase 2: Type the validated entry**
   - [ ] Declare `ValidatedToolEntry`, change `_RawEntry`, and return the typed entry through one documented `cast` (REQ-001, REQ-002, REQ-003; `scripts/agent/services/mcp_tool_discovery_fetch.py`)
3. **Phase 3: Delete the suppressions**
   - [ ] Remove the twelve `type: ignore[arg-type]` markers and pass `raw_definition=dict(entry)` (REQ-003, REQ-004, REQ-005; `scripts/agent/services/mcp_tool_discovery_registry.py`)
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the validation plan; the changes are rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-005; all target rows)

### Release units
**Unit**: validated entry type | **Phases**: 2, 3 | **Reason**: with `warn_unused_ignores` enabled, retyping `_RawEntry` in phase 2 turns the twelve suppressions into unused-ignore errors until phase 3 deletes them, and deleting them first re-raises the `arg-type` errors, so mypy passes only when both land together.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/services/test_mcp_tool_discovery.py` | Unit | `uv run pytest tests/agent/services/test_mcp_tool_discovery.py` | Pass before and after, malformed-entry findings unchanged |
| `scripts/agent/services/` | Static | `uv run mypy scripts/agent/services`; `uv run ruff check scripts/agent/services` | No error, no suppression in the registry |
| `scripts/agent/services/` | Suite | `uv run pytest tests/agent/services` then `uv run pytest tests/agent` | Pass |
| `scripts/agent/services/` | Gate | `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_module_size.py`; `uv run python tools/generate_reference_table.py --check` | 10 kept, 0 broken; ALL OK; no drift |

## Risks
- **Risk**: the boundary `cast` could mask a dropped check in `validate_tool_schema_v2` → **Mitigation**: the cast sits after all validators and its docstring names them; existing malformed-entry tests keep asserting the findings, and the Issue forbids weakening the validators.
- **Risk**: `dict(entry)` changes object identity of `raw_definition` → **Mitigation**: nothing reads identity (reads are `.get` and equality); the Phase 1 test pins the content.
- **Risk**: typing `capabilities` as `list[str]` overstates what is validated → **Mitigation**: the limit is stated in the docstring and recorded as UNK-02 for a separate Issue.
- **Risk**: phases 2 and 3 fail mypy separately → **Mitigation**: declared as a release unit; land them in one commit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: add the `raw_definition` characterization test (row 1) | Completed | — | 20261215-164838 |  |
| 2 | Phase 2: declare `ValidatedToolEntry` and retype `_RawEntry` (row 2) | Completed | — | 20261215-164838 | release unit with phase 3 |
| 3 | Phase 3: delete the twelve suppressions (row 3) | Completed | — | 20261215-164838 | release unit with phase 2 |
| 4 | Phase 4: verification and deployment hand-off (no target row) | Completed | 20261215-164908 | 20261215-164908 | verification done 2026-12-15: end-of-unit full suite with coverage, diff-cover (fail-under 90), full gate run Pass; deploy remains the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-101242_01_tests_agent_services_test_mcp_tool_discovery.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-101242_02_scripts_agent_services_mcp_tool_discovery_fetch.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-101242_03_scripts_agent_services_mcp_tool_discovery_registry.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-141002_mcprev002_type-validated-tool-entries.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-095247
- **Evidence revision**: ba0a25ccc213df3d83b6a88eb6862cbd8de5703d
- **Related target files**: `tests/agent/services/test_mcp_tool_discovery.py`, `scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/agent/services/mcp_tool_discovery_registry.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-005 | Issue Constraints | `tests/agent/services/test_mcp_tool_discovery.py` | 1 | AC-4 | `tests/agent/services/test_mcp_tool_discovery.py` | Explicit in issue |
| REQ-001 | Issue Implementation Intent; Step 2 mypy scratch run on closed-set fields | `scripts/agent/services/mcp_tool_discovery_fetch.py` | 2 | AC-1, AC-2, AC-5 | `tests/agent/services/test_mcp_tool_discovery.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes and Constraints; Step 2 shows local narrowing is infeasible for `Literal` fields | `scripts/agent/services/mcp_tool_discovery_fetch.py` | 2 | AC-1, AC-2, AC-5 | `tests/agent/services/test_mcp_tool_discovery.py` | Derived from confirmed evidence |
| REQ-003 | Issue Required Changes; consumers at `mcp_tool_discovery.py:78,200-227` | `scripts/agent/services/mcp_tool_discovery_fetch.py` | 2 | AC-1, AC-2, AC-5 | `tests/agent/services/test_mcp_tool_discovery.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints | `scripts/agent/services/mcp_tool_discovery_fetch.py` | 2 | AC-1, AC-2, AC-5 | `tests/agent/services/test_mcp_tool_discovery.py` | Explicit in issue |
| REQ-003 | Issue Required Changes; consumers at `mcp_tool_discovery.py:78,200-227` | `scripts/agent/services/mcp_tool_discovery_registry.py` | 3 | AC-1, AC-3 | `tests/agent/services/test_mcp_tool_discovery.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes; Step 2 scratch run shows TypedDict is not `dict[str, Any]` | `scripts/agent/services/mcp_tool_discovery_registry.py` | 3 | AC-1, AC-3 | `tests/agent/services/test_mcp_tool_discovery.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints | `scripts/agent/services/mcp_tool_discovery_registry.py` | 3 | AC-1, AC-3 | `tests/agent/services/test_mcp_tool_discovery.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-101242 -->
