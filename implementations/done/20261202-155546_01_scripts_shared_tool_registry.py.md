# Implementation Procedure: scripts/shared/tool_registry.py

## Goal
- Remove the two zero-caller `ToolDefinition` fields and the imports whose only use was one of them, delete the
  unimplemented-purpose docstring sentences, and replace the stale construction-site line reference with the symbol
  name (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-007`). Code cleanup, no behavior change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlaps on this file with `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md` and
  `plans/20261202-143154_editdocs004_docs-editorial-cleanup.md`: compatible, sequencing dependencies. This Plan
  implements after the routing-authority plan, which owns the module and class docstring rewrite; the editorial pass
  runs after this Plan and cannot reintroduce a purpose statement.
- The stale `:52` reference is claimed by both this Plan and the editorial plan; the whole paragraph is deleted here,
  so this Plan executes the fix and the editorial row records it as already satisfied if this Plan lands first (Plan
  Assumptions).
- The plan is Ready (`tools/compute_plan_dependency_order.py`, 2026-12-02); the dependency on the routing-authority
  plan is a prose dependency, so the ordering is decided by the owner.
- Evidence recorded at revision `4cda37ed954e` is unchanged (freshness check exit 0), so the Plan's claims are used as
  verified; the zero-caller `rg` re-check is still re-run immediately before the edit per `REQ-001`.
- `tools/check_docstrings_baseline.txt:260` records the grandfathered `shared/tool_registry.py  empty description`
  violation; keep the current docstring shape or update that baseline entry in the same step and report which was done
  (UNK-03).
  Implementation-time result (2026-12-02): the baseline entry was already removed by the routing-authority plan's
  docstring rewrite; `check_docstrings.py` passes with the 262-entry baseline unchanged, so no baseline update was
  needed here (UNK-03 resolved: nothing to do). The `:233` self reference paragraph no longer exists in the current
  file (replaced by the routing-authority rewrite with the `shared/tool_routing_validation.py` symbol reference), so
  the `:233` -> `_register_set()` replacement is a no-change; no new reference sentence was added.

## Design decisions
- The dataclass shrinks to the fields validation actually reads (`name`, `server_key`); no replacement purpose
  statement is added (`REQ-002`, `REQ-003`).
- Construction-site references name the symbol `_register_set()`, not a line number.

## Alternatives considered
N/A: `rules/coding.md`'s Deprecation policy makes a zero-caller symbol removable; keeping the fields would require a
purpose statement the Issue excludes.

## Implementation
### Target file
`scripts/shared/tool_registry.py`

### Procedure
- Re-run the zero-caller `rg` re-check immediately before the edit and record the result (step 1, `REQ-001`).
- Delete `description` and `input_schema` and their `# reserved for future use` comments, and remove `field` from
  `dataclasses` and `Any` from `typing` (step 2, `REQ-002`).
- Delete the `/v1/tools` compatibility-purpose and future-removal sentences in the class docstring and replace the
  `:233` reference with `_register_set()` (step 2, `REQ-003`).

### Method
- Zero-caller evidence (re-checked 2026-12-02, unchanged since `4cda37ed954e`): `rg -n "\.description\b|\.input_schema\b"
  scripts/ tests/` shows reads only on `RuntimeTool` (`scripts/agent/tool_preparation.py`,
  `scripts/shared/runtime_tool_registry.py`) and GitHub repository objects (`scripts/mcp_servers/github/`), never on
  `ToolDefinition`; `rg -n "ToolDefinition\(" scripts/ tests/` shows one production site, `_register_set()`, and 19
  test sites, all passing `name` and `server_key` only.
- Import usage: `field` and `Any` are used only by `input_schema` (`REQ-002`), confirmed by the import-usage search.
- Read the Reference Files before writing: `rules/coding.md` (Deprecation policy), `scripts/shared/tool_routing_validation.py`
  (reads `name`, `server_key`, declared `agent_safety_tier`), `scripts/shared/runtime_tool_registry.py`,
  `scripts/agent/production_config_validator.py`, `scripts/agent/startup_validation.py`,
  `scripts/agent/services/config_validators.py`, `scripts/agent/services/mcp_tool_discovery.py`. Stop and report if
  any of them reads a removed field.

### Details
- Keep the sentence that LLM-visible schemas come from each server's `TOOL_LIST` (`REQ-003`).
- Keep the `ToolRegistry` responsibility and drift-validation wording produced by the routing-authority plan
  unchanged.
- The safety-tier field question (`UNK-01`) is not decided here.

## Compatibility considerations
- 24 files import the module; none reads a removed field, so no other file changes (`REQ-007`).
- Module size 9967 B with 14609 B headroom: `tools/check_module_size.py` is not affected.
- `docs/22_mcp/mcp_07_tool_schema_export_policy.md:33` keeps describing the fields as reserved and unset; report it,
  do not edit it (`REQ-006`, UNK-02), and stop if `check_docs_consistency.py --domain mcp` reports a contradiction.

## Security considerations
N/A: no behavior or trust-boundary change; `shared` stays a leaf module and no `.importlinter` contract is affected.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff format scripts/shared/tool_registry.py`, `uv run ruff check scripts/shared/tool_registry.py` — no
  finding, no `F401` unused import (REQ-002, AC-002).
- `uv run mypy --no-namespace-packages scripts/shared/tool_registry.py` — clean; `uv run radon cc
  scripts/shared/tool_registry.py -s` — all grade A; `uv run vulture scripts/ --min-confidence 80` — no finding in
  the target file (REQ-009).
- Impact-based tests: `uv run pytest tests/shared/test_tool_registry.py tests/shared/test_tool_registry_counts.py
  tests/shared/test_tool_registry_reset_protection.py tests/agent/services/test_mcp_tool_discovery.py
  tests/agent/test_config_dataclasses.py tests/shared/test_route_resolver.py` — 249 passed unchanged, no test change
  (REQ-007).
- `uv run coverage xml` then `uv run diff-cover coverage.xml --compare-branch master --fail-under=90` — no added
  executable line, threshold satisfied vacuously (REQ-009).
- `uv run python tools/check_docstrings.py` — pass or the baseline entry updated in the same step (REQ-003);
  `uv run python tools/check_compat_shims.py` — pass, the `tool-registry-reset-helper` exception entry unchanged.
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/toolchain.md`, REQ-009).

## Completion criteria
- No `ToolDefinition` field declaration for `description` or `input_schema` remains and `ruff check` reports no
  unused import (AC-002).
- The class docstring has no `/v1/tools` purpose or future-removal sentence, names `_register_set()`, and adds no
  replacement purpose (AC-003).
- Every existing test passes unchanged and drift validation results for the current seed data are identical (AC-005);
  the full validation sequence passes (AC-007).
- The pre-edit `rg` re-check is recorded (AC-001). The deploy hand-off (plan step 5, `REQ-010`) is recorded after the
  change is committed and pushed; no deploy is executed by this Plan.

## Out of Scope
- Any runtime use of the removed fields and any replacement purpose statement.
- Other dead code in this file reported by `vulture` at lower confidence (`logger`, `get_all_tool_names()`,
  `get_servers()`) — `AGENTS.md` Global Rule 5.
- Whether `ToolDefinition` should carry a safety-tier field (UNK-01).
- Renaming `ToolDefinition` or moving the reference seed out of this module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-190000 | 20261202-191500 | Pre-edit zero-caller re-check confirmed: no ToolDefinition reads of description/input_schema (test reads are RuntimeTool fixtures); all 20 construction sites pass name/server_key only. Executed: removed both fields and their comments, removed field and Any imports, removed the fields-not-populated docstring sentence. :233 reference already gone via routing-authority rewrite (no-change, no replacement reference added); baseline entry already removed (UNK-03 no action). |
| 2 | Add or update tests per Validation plan | N/A | — | — | no new test; existing tests run unchanged |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-191500 | 20261202-193000 | ruff format unchanged, ruff check pass (no F401), mypy clean, radon all A, vulture no finding in target file, impact tests 250 passed unchanged (plan recorded 249; +1 from later test additions), coverage xml + diff-cover master 100% (no added executable line), check_docstrings.py pass (baseline unchanged), check_compat_shims.py pass, check_docs_consistency.py --domain mcp pass, run_validation_gates.py pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | the documentation change is other rows of the Plan |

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
- **Requirement ID**: `REQ-001` (zero-caller re-check), `REQ-002` (field and import removal), `REQ-003` (docstring
  sentences and symbol reference), `REQ-007` (no behavior change), `REQ-009` (validation sequence), `REQ-010` (deploy
  hand-off recorded after commit and push)
- **Source issue**: `issues/20261202-000706_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-144241_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-155546
- **Related target files**: `scripts/shared/tool_registry.py`
