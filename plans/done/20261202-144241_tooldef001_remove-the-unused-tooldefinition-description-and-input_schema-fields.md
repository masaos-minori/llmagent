# Plan: Remove the unused `ToolDefinition` fields and align the rows that describe them

## Goal
- Remove `ToolDefinition.description` and `ToolDefinition.input_schema`, the two frozen-dataclass fields with no
  producer and no consumer, and update the two documentation rows that present them as live reserved fields, so the
  reference-seed contract contains only the fields validation actually reads. Code cleanup plus the two affected
  documentation rows; no behavior change.

## Priority
Medium

## Scope
- **In-Scope**:
  - Delete `description` and `input_schema` from `ToolDefinition` (`scripts/shared/tool_registry.py`), and the two
    imports whose only use is `input_schema` (`field` from `dataclasses`, `Any` from `typing`).
  - Delete the class-docstring paragraph that asserts the unimplemented `/v1/tools` compatibility purpose, and the
    stale internal line reference `scripts/shared/tool_registry.py:233`.
  - Update the two documentation rows named by the Issue: the `ToolDefinition` field list and the reserved-field
    sentence.
  - Re-run the zero-caller `rg` re-check immediately before the edit, as `rules/coding.md`'s Deprecation policy
    requires.
- **Out-of-Scope**:
  - Any runtime use of `description` or `input_schema`; no replacement purpose statement.
  - `docs/22_mcp/mcp_07_tool_schema_export_policy.md:33`, which also states the fields are reserved and unset. The
    Issue's Constraint limits documentation edits to the two named rows, so this Plan reports the row and does not
    change it (see Unknowns UNK-02).
  - The docstring wording changes owned by the routing-authority plan (`scripts/shared/tool_registry.py` module and
    class docstrings), except the paragraph this Plan removes.
  - Other dead code in `scripts/shared/tool_registry.py` reported by `vulture` (`logger` at `:44`,
    `get_all_tool_names()` at `:119`, `get_servers()` at `:123`) — unrelated cleanup, excluded by
    `AGENTS.md` Global Rule 5.
  - Whether `ToolDefinition` should carry a safety-tier field (the Issue's Unresolved Question; not decided here).
  - Renaming `ToolDefinition` or moving the reference seed out of `shared/tool_registry.py`.
  - `docs/22_mcp/mcp_01_tool_ownership_matrix.md` — generated from `registry/manifests/`, never hand-edited.
- **Dependencies**: this Plan implements after the routing-authority plan, which owns the `ToolDefinition` docstring
  rewrite and the two documentation rows this Plan updates; running earlier would be undone. The overlap that
  produces is a compatible, sequencing-only overlap on the same files with no design contradiction: both Plans point
  the same rows at the same end state, the reference-seed contract containing only fields with a consumer. The
  dependency is closed as an issue (archived); the plan is `Frozen` but not yet implemented, so the ordering stands.
  - **Depends on**: plans/20261202-001250_routedocs001_tool-routing-authority-docs.md | all | owns the `ToolDefinition` docstring rewrite and the two documentation rows this Plan updates

## Background
This is the code-cleanup follow-up recorded by the routing-authority issue, which established `ToolRegistry` as the
reference seed for drift validation and deliberately did not state a purpose for `description` / `input_schema`.

- Path B analyses (Step 3/5, 2026-12-02):
  - Architecture: `rg "^from|^import" scripts/shared/tool_registry.py | sort -u` — `logging`, `dataclasses`
    (`dataclass`, `field`), `typing` (`Any`), `shared.tool_constants` (`CONFIG_GATED_TOOLS`). `shared` stays a leaf
    module; `uv run lint-imports` — 9 contracts kept, 0 broken. No contract change is involved.
  - Dependency graphing: 24 files import the module (`scripts/agent/config_builders.py`,
    `scripts/agent/constants.py`, `scripts/agent/production_config_validator.py`,
    `scripts/agent/services/config_validators.py`, `scripts/shared/runtime_tool_registry.py`,
    `scripts/shared/tool_routing_validation.py`, and 18 test modules). None of them reads a removed field, so no
    file requires a change beyond the target row.
  - Historical: `Churn (30d)` 1 / 1 / 2 and `Bus Factor` from `uv run python tools/fill_affected_areas.py`; module
    size 9967 B with 14609 B headroom, so `tools/check_module_size.py` is not affected.
  - Operational dependency inspection: `uv run pip-audit` — pre-existing findings for installed packages
    (`wcmatch`, `werkzeug`, and others), none related to this change; no dependency is added, removed, or upgraded.
    Not applicable to sockets or DB locks (no MCP server or database file is touched).

Step 2/3 verification against current source (2026-12-02):

- `scripts/shared/tool_registry.py:47-68` — `ToolDefinition` is a frozen dataclass with four fields: `name` (`:63`),
  `server_key` (`:64`), `description: str = ""` (`:65`, comment `# reserved for future use; not populated today`),
  and `input_schema: dict[str, Any] = field(default_factory=dict)` (`:66-68`, same comment).
- Zero-caller re-check (`rg -n "\.description\b|\.input_schema\b" scripts/ tests/`): every read in `scripts/` is on
  another type — `RuntimeTool` at `scripts/agent/tool_preparation.py:280` and
  `scripts/shared/runtime_tool_registry.py:217-218`, and GitHub repository objects at
  `scripts/mcp_servers/github/github_service_dispatch.py:48`, `scripts/mcp_servers/github/github_service_repository.py:60`.
  No `ToolDefinition` attribute access exists. The Issue's claim holds.
- Construction sites (`rg -n "ToolDefinition\(" scripts/ tests/`): one production site,
  `scripts/shared/tool_registry.py:256` inside `_register_set()` (`def` at `:251`), which passes only `name` and
  `server_key`. The 19 test sites (13 in `tests/shared/test_tool_registry.py`, 3 in
   `tests/agent/services/test_mcp_tool_discovery.py`, 2 in `tests/shared/test_route_resolver.py`, 1 in
   `tests/agent/test_config_dataclasses.py`) pass only those two arguments. No site populates the two fields. The Issue's
  claim holds; its `:254-259` range is the call region, and the `def` is at `:251`.
- Tests that look like field assertions are not: `tests/agent/services/test_mcp_tool_discovery.py:253-254` asserts
  `tool.description` and `tool.input_schema` on a `RuntimeTool`, because `DiscoveryResult.registry` is
  `RuntimeToolRegistry` (`scripts/agent/services/mcp_tool_discovery.py:87-90`). `tests/agent/test_config_dataclasses.py:204`,
  `tests/shared/test_route_resolver.py:291`, `tests/shared/test_tool_registry.py` construct `ToolDefinition` with
  two arguments only, and no test asserts the two fields' default values or the dataclass field list. No test change
  is required, so the Issue's four test files are reference files here, not targets.
- `vulture` at 60% confidence reports `scripts/shared/tool_registry.py:65` and `:66` as unused variables; at the
  baseline confidence (`--min-confidence 80`, `scripts/`) the target file reports nothing, so the dead-field finding
  comes from the lower-confidence run plus the zero-caller search. Baseline runs: `radon cc` — 15 blocks, all grade
  A (max A (4), `ToolRegistry.validate_live_tools_match`), so the radon grade gate is not affected; `bandit -r scripts/ -c pyproject.toml`
  — 45 findings repo-wide, none in the target file; `mypy --no-namespace-packages scripts/shared/tool_registry.py` —
  clean. `diff-cover` currently reports no lines with coverage information in the diff; the 90% threshold of
  `rules/toolchain.md` section 7 applies to added lines, and this change adds no executable line, so it is satisfied
  vacuously.
- Baseline test run: `uv run pytest tests/shared/test_tool_registry.py tests/agent/services/test_mcp_tool_discovery.py
  tests/agent/test_config_dataclasses.py tests/shared/test_route_resolver.py` — 243 passed, 1 deselected.
- Baseline documentation gates: `tools/check_docs_content_policy.py --strict` — one warning, in
  `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85`, unrelated to this Plan; `tools/check_docs_consistency.py
  --domain shared` — clean.
- Imports: `field` (`:39`) and `Any` (`:40`) are used only by `input_schema` (`:66`), so removing the fields makes
  both imports unused and `ruff` reports `F401`; the plan removes them in the same edit.
- Docstring format: `tools/check_docstrings_baseline.txt:260` records `shared/tool_registry.py  empty description`,
  a grandfathered violation. Deleting the purpose paragraph must not turn the docstring into the `scripts/<path> —
  description` form without updating the baseline; the plan keeps the current shape and reports the checker result.
- Stale internal line reference confirmed: the class docstring at `:52` cites `scripts/shared/tool_registry.py:233`
  as the construction site; the actual site is `_register_set()` (`def` at `:251`, call at `:256`).
- Documentation rows: `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:66` states the two
  fields are reserved and read by no caller; `docs/22_mcp/mcp_03_02_tool-registry.md:21` states they are reserved
  and unused. `docs/22_mcp/mcp_07_tool_schema_export_policy.md:33` also states they are reserved and unset, which is
  outside the Issue's named rows.

## Problem
Two frozen-dataclass fields have neither a producer nor a consumer. They are dead state: they force documentation to
describe a purpose the code does not support, make the docstring assert an unimplemented compatibility purpose, and
keep the reference-seed contract larger than the fields validation reads (`scripts/shared/tool_routing_validation.py`
reads `name`, `server_key`, and the declared `agent_safety_tier`; the config and startup validators read tool names
and server keys only).

## Reason for Change
`rules/coding.md`'s Deprecation policy already makes a zero-caller symbol removable, and the re-check has now been
run with a negative result. Doing the removal as its own Plan keeps the code change separate from the documentation
wording change the routing-authority plan owns, as that plan required.

## Implementation Intent
Delete the two field declarations and the comments attached to them, then delete the two imports left unused. In the
class docstring, remove the sentences that claim the `/v1/tools` compatibility purpose and the future-removal
eligibility, and replace the numeric construction-site reference with the symbol name `_register_set()`; keep the
sentence that LLM-visible schemas come from each server's `TOOL_LIST`, since that remains true. In the two
documentation rows, state the field list as `name` and `server_key` and remove the reserved-field sentence, with no
replacement purpose statement. Keep the `ToolRegistry` responsibility sentences and the drift-validation wording
produced by the routing-authority plan unchanged. Report the third documentation row that the Issue excludes rather
than editing it. Run the full validation sequence on the changed file, then hand off deployment.

## Requirements
- `REQ-001`: Re-run the zero-caller `rg` re-check for `description` and `input_schema` immediately before the edit,
  and record that the only reads are on `RuntimeTool` and GitHub repository objects, not on `ToolDefinition`
  (`rules/coding.md` Deprecation policy).
- `REQ-002`: Delete `description` and `input_schema` from `ToolDefinition` in `scripts/shared/tool_registry.py` so
  the dataclass contains only `name` and `server_key`, and remove `field` from `dataclasses` and `Any` from `typing`
  because their only use was `input_schema`.
- `REQ-003`: In the `ToolDefinition` class docstring, delete the sentences asserting the unimplemented `/v1/tools`
  compatibility purpose and the future-removal eligibility, and replace the stale `scripts/shared/tool_registry.py:233`
  construction-site reference with `_register_set()`. Do not add a replacement purpose statement. Keep the docstring
  shape recorded by `tools/check_docstrings_baseline.txt:260` unchanged, or update that baseline entry in the same
  step and report it.
- `REQ-004`: Update `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` so the
  `ToolDefinition` field list is `name` and `server_key` and the reserved-field sentence is gone.
- `REQ-005`: Update `docs/22_mcp/mcp_03_02_tool-registry.md` to remove the sentence that presents `description` /
  `input_schema` as reserved fields; keep the ownership and no-routing wording and the `TOOL_LIST` statement.
- `REQ-006`: Report `docs/22_mcp/mcp_07_tool_schema_export_policy.md:33` to the user as a row that becomes stale
  after the removal; do not edit it, because the Issue's Constraint limits documentation edits to the two named rows.
- `REQ-007`: No behavior change: drift validation and the config and startup validators must return identical results
  for the current seed data, and every existing test passes unchanged; add no test asserting a speculative purpose.
- `REQ-008`: Do not hand-edit `docs/22_mcp/mcp_01_tool_ownership_matrix.md`; confirm with
  `uv run python tools/generate_reference_table.py --check` that nothing in the generated section changes.
- `REQ-009`: Run the full validation sequence from `rules/toolchain.md` on the changed files: `ruff format` and
  `ruff check`, `mypy --no-namespace-packages`, the radon grade gate, the targeted tests, coverage plus
  `diff-cover --fail-under=90`, `tools/check_docs_consistency.py --domain shared` and `--domain mcp`,
  `tools/check_docs_content_policy.py --strict`, `tools/check_docstrings.py`, and `tools/run_validation_gates.py`.
- `REQ-010`: Hand off deployment to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is
  the user's decision and has an approval gate. `scripts/` is rsynced by `deploy.sh`, so no `deploy.sh` change is
  required.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b: every row is `Verified`, `audit_plan_target_paths.py`
passed, and the three post-freeze overlap findings naming this Plan are judged compatible —
sequencing only, no design contradiction; see Assumptions. This Plan implements after
routedocs001, which owns the `ToolDefinition` docstring rewrite and the same two
documentation rows.)

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/tool_registry.py` | Modify (delete two dataclass fields, the two imports whose only use is one of them, and the unimplemented-purpose docstring sentences) | Zero-caller fields with no producer; the docstring asserts an unimplemented `/v1/tools` purpose and a stale `:233` construction-site reference | REQ-001, REQ-002, REQ-003, REQ-007, REQ-009, REQ-010; AC-001, AC-002, AC-003, AC-005, AC-007, AC-008 | `scripts/shared/tool_registry.py:47-68`, `:52`, `:39`, `:40`, `:256` (checked in Step 3) | `tests/shared/test_tool_registry.py` | Verified |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify | The `ToolDefinition` row states the two fields are reserved and read by no caller; after removal the field list must be `name`, `server_key` | REQ-004, REQ-009; AC-004, AC-007 | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:66` (checked in Step 2) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify | Presents `description` / `input_schema` as reserved fields; the sentence must go after the removal | REQ-005, REQ-006, REQ-008, REQ-009; AC-004, AC-006, AC-007 | `docs/22_mcp/mcp_03_02_tool-registry.md:21` (checked in Step 2) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/coding.md` | Deprecation policy: a zero-caller symbol is removable only after a fresh `rg` re-check | REQ-001 |
| `rules/toolchain.md` | The full validation sequence, including the `diff-cover` 90% threshold | REQ-009 |
| `scripts/shared/tool_routing_validation.py` | Confirms the drift functions read `name`, `server_key`, and the declared tier only | REQ-007 |
| `scripts/shared/runtime_tool_registry.py` | Shows that `description` and `input_schema` belong to `RuntimeTool` and that `RuntimeTool` is the metadata authority | REQ-001, REQ-007 |
| `scripts/agent/production_config_validator.py` | Reads tool names and server keys only | REQ-007 |
| `scripts/agent/startup_validation.py` | Reads tool names and server keys only | REQ-007 |
| `scripts/agent/services/config_validators.py` | `validate_disabled_tools()` resolves names through `get_registry()`; confirms no field read | REQ-007 |
| `scripts/agent/services/mcp_tool_discovery.py` | Confirms `DiscoveryResult.registry` is `RuntimeToolRegistry`, so the test assertions in `tests/agent/services/test_mcp_tool_discovery.py` are not `ToolDefinition` field assertions | REQ-007 |
| `docs/22_mcp/mcp_01_tool_ownership_matrix.md` | Generated from `registry/manifests/`; must not be hand-edited | REQ-008 |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Row `:33` also presents the fields as reserved and unset; reported, not edited | REQ-006 |
| `tools/check_docstrings_baseline.txt` | Records the grandfathered `shared/tool_registry.py  empty description` violation that the docstring edit must not silently change | REQ-003 |
| `tests/shared/test_tool_registry.py` | Must pass unchanged; construction sites use two arguments only | REQ-007 |
| `tests/shared/test_tool_registry_counts.py` | Pinned registry count test; must pass unchanged | REQ-007 |
| `tests/shared/test_tool_registry_reset_protection.py` | Must pass unchanged | REQ-007 |
| `tests/agent/services/test_mcp_tool_discovery.py` | Field-assertion test that belongs to `RuntimeTool`; must pass unchanged | REQ-007 |
| `tests/agent/test_config_dataclasses.py` | Constructs `ToolDefinition` as a fixture; must pass unchanged | REQ-007 |
| `tests/shared/test_route_resolver.py` | Constructs `ToolDefinition` as a fixture; must pass unchanged | REQ-007 |
| `docs/40_shared/shared_01_overview.md` | Names the shared-layer document the updated row belongs to | REQ-004 |

## Acceptance Criteria
- `AC-001` (REQ-001): the pre-edit `rg` re-check is recorded and returns no `ToolDefinition` attribute access.
- `AC-002` (REQ-002): `rg -n "description|input_schema" scripts/shared/tool_registry.py` returns no `ToolDefinition`
  field declaration, and `ruff check` reports no unused import in the file.
- `AC-003` (REQ-003): the class docstring contains no `/v1/tools` compatibility-purpose or future-removal sentence,
  names `_register_set()` instead of a line number, and adds no replacement purpose; `tools/check_docstrings.py`
  passes or its baseline entry is updated in the same step.
- `AC-004` (REQ-004, REQ-005): the `ToolDefinition` documentation rows list only fields with a current consumer
  (`name`, `server_key`) and contain no reserved-field sentence.
- `AC-005` (REQ-007): every existing test in the Issue's named files passes unchanged, and drift validation results
  for the current seed data are identical.
- `AC-006` (REQ-006, REQ-008): the excluded documentation row is reported to the user and not edited, and
  `tools/generate_reference_table.py --check` reports no change.
- `AC-007` (REQ-009): the full validation sequence passes for the changed files.
- `AC-008` (REQ-010): the deploy hand-off is recorded after the change is committed and pushed, and no deploy is
  executed by this Plan.

## Tests
- No new tests (no new behavior; `AGENTS.md` Global Rule 5 and the Issue's Testing Expectations).
- Existing tests must pass unchanged — the Issue's Testing Expectations require that, and the Issue states no test
  asserts the removed fields' default values. Baseline before the change (2026-12-02):
  `uv run pytest tests/shared/test_tool_registry.py tests/agent/services/test_mcp_tool_discovery.py
  tests/agent/test_config_dataclasses.py tests/shared/test_route_resolver.py` — 243 passed, 1 deselected; with
  `tests/shared/test_tool_registry_counts.py` and `tests/shared/test_tool_registry_reset_protection.py` added —
  249 passed, 1 deselected.
- Documentation consistency checks must confirm that every `ToolDefinition` documentation row lists only fields with
  a current consumer (REQ-004, REQ-005).

## Documentation Impact
This Plan changes two documentation rows already aligned to the reference-seed contract:
`docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` (`ToolDefinition` field list becomes
`name`, `server_key`) and `docs/22_mcp/mcp_03_02_tool-registry.md` (the reserved-field sentence removed), per
`docs/00_index.md`'s task-scope mapping for the shared-types and MCP tool-registry documents. No other task's
documentation is affected; `docs/22_mcp/mcp_07_tool_schema_export_policy.md` is reported, not updated (REQ-006).

## Assumptions
- The removal lands after the routing-authority plan's implementation, so the docstring and the two documentation
  rows are read as they exist at implementation time; the requirements are applied to that text.
- Step 8b overlap judgments (three findings name this Plan, all `compatible`, sequencing only):
  - routing-authority plan — `scripts/shared/tool_registry.py` and the two documentation rows. It rewrites the
    `ToolDefinition` docstring and the same two rows toward the same end state, the reference-seed contract
    containing only fields with a consumer; this Plan removes the fields it deliberately left out of scope. No
    design contradiction, so the order is sequencing, recorded as the `Depends on` bullet in Scope.
  - editorial cleanup plan — `scripts/shared/tool_registry.py`. That pass edits only the module docstring lines
    (`:5`, `:18`) and runs after this Plan's field removal, so it does not reintroduce a purpose statement. The
    `compatibility shim` phrase at `:54` is currently covered by the `tool-registry-reset-helper` exception in
    `tools/compat_exceptions.toml` (`path = scripts/shared/tool_registry.py`), whose removal condition is the test-only
    reset helper, not this sentence, so removing the sentence changes no checker result.
- `field` and `Any` have no other use in `scripts/shared/tool_registry.py`, confirmed by the import-usage search, so
  removing them is part of the same edit rather than a separate cleanup.
- Cross-plan duplicate work found in this cycle (2026-12-02): the stale `scripts/shared/tool_registry.py:233`
  reference at `:52` is claimed by both this Plan (`REQ-003`, replaced by `_register_set()`) and
  `plans/20261202-143154_editdocs004_docs-editorial-cleanup.md` (`REQ-002` after this cycle's correction). The whole
  paragraph is deleted here, so the reference fix is executed by exactly one Plan: this one, if it lands first; the
  editorial pass records it as already satisfied otherwise. Recorded in the editorial plan's Assumptions. The
  editorial plan's docstring line numbers are also corrected there (`:5`, `:18` in this Plan's Assumptions are the
  pre-drift values; the dated sentences are at `:13-14` and `:15`), so the two Plans agree on the same sentences.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? |
|---|---|---|---|---|
| UNK-01 | Whether `ToolDefinition` should keep a safety-tier field | No decision in the repository; `check_tool_safety_tiers()` takes the tier from the live `RuntimeToolRegistry` entry, not from the dataclass | Out of this Plan's scope; decide in a separate issue when a tier field has a consumer | False |
| UNK-02 | Whether `docs/22_mcp/mcp_07_tool_schema_export_policy.md:33` should be updated in this Plan | The Issue's Constraint names only two documentation rows; the third row states the fields are reserved and unset and becomes stale after the removal | Report to the user; edit only if the user extends the scope, then re-run `tools/check_docs_consistency.py --domain mcp` | False |
| UNK-03 | Whether `tools/check_docstrings_baseline.txt:260` should be updated when the docstring changes | The checker reports a stale baseline entry as a failure; whether the docstring keeps its current shape is a writing decision at implementation time | Keep the current shape, or update the baseline in the same step and report which was done | False |

The dependency on the routing-authority plan is open as an implementation order: its rows are still `Pending`, so
this Plan cannot be implemented before it lands. It does not decide which file, symbol, or call site a row changes,
so it is recorded as an ordering dependency in Scope, not as a blocking Unknown.

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor` columns.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/tool_registry.py` | Modify | Medium — 24 files import the module (`tools/fill_affected_areas.py` dependency graphing); 19 test construction sites call the dataclass plus one production site at `:256`, none passing the removed fields; module size 9967 B, headroom 14609 B | 1 | High (97% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Modify | Medium — documentation reference surface; inbound file links from `docs/40_shared/shared_00_document-guide.md`, `shared_02_01`, `shared_02_03`, `shared_03_04`; no inbound heading-anchor links found in Step 2 | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify | Medium — documentation reference surface; inbound file links from 10 documents including `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/22_mcp/mcp_07_tool_schema_export_policy.md` (the reported row), `mcp_03_01`, `mcp_03_03`, `mcp_03_04`, `mcp_03_06`, `mcp_06_09`, `mcp_08`, `mcp_02_01`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`; one inbound heading anchor (`mcp_06_09:15` → `#drift-validation`) | 2 | High (100% single author) | not applicable (rsynced) |

## Design
No architecture change. `ToolDefinition` keeps its role as the reference-seed record read by drift validation
(`scripts/shared/tool_routing_validation.py`) and by the config and startup validators; only its field set shrinks
to the fields with a consumer. No caller, Protocol, or serialization path depends on the removed fields, so no
import-cycle, boundary-contract, or `.importlinter` layer change is involved (`shared` stays a leaf module). No
persisted schema, configuration key, or migration is touched.

## Implementation steps

Per-step constraints from the Issue: code-only cleanup with no behavior change; do not document a speculative purpose
for the removed fields; do not hand-edit the generated ownership matrix; re-run the zero-caller `rg` re-check before
editing; add no new test.

1. **Phase 1: Zero-caller re-check**
   - [ ] Re-run `rg -n "\.description\b|\.input_schema\b" scripts/ tests/` and `rg -n "ToolDefinition\(" scripts/
     tests/` against ``scripts/shared/tool_registry.py`` (row 1) and confirm no `ToolDefinition` access or
     construction site uses the two fields (REQ-001).
2. **Phase 2: Field and docstring removal**
   - [ ] Delete `description` and `input_schema` and their `# reserved for future use` comments in
     `scripts/shared/tool_registry.py` (row 1), and remove `field` from `dataclasses` and `Any` from `typing`
     (REQ-002).
   - [ ] Delete the unimplemented-purpose and future-removal sentences in the class docstring and replace the
     `:233` reference with `_register_set()` (REQ-003).
3. **Phase 3: Documentation rows**
   - [ ] Update `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` (row 2) so the field
     list is `name` and `server_key` and the reserved-field sentence is gone (REQ-004).
   - [ ] Update `docs/22_mcp/mcp_03_02_tool-registry.md` (row 3) to remove the reserved-field sentence (REQ-005),
     and report `docs/22_mcp/mcp_07_tool_schema_export_policy.md:33` as an excluded row that becomes stale (REQ-006).
4. **Phase 4: Validation**
   - [ ] Run `uv run ruff format scripts/shared/tool_registry.py`, `uv run ruff check scripts/shared/tool_registry.py`,
     `uv run mypy --no-namespace-packages scripts/shared/tool_registry.py`, `uv run radon cc
     `scripts/shared/tool_registry.py` -s`, and `uv run vulture scripts/ --min-confidence 80`; the target file must
     show no finding (REQ-009).
   - [ ] Run the targeted tests unchanged and `diff-cover` against `master` with `--fail-under=90` (REQ-007,
     REQ-009).
   - [ ] Run `uv run python tools/check_docstrings.py`, `uv run python tools/check_docs_consistency.py --domain
     shared`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python
     tools/check_docs_content_policy.py --strict`, `uv run python tools/check_compat_shims.py`, and `uv run python tools/generate_reference_table.py --check`
     (REQ-003, REQ-008, REQ-009).
5. **Phase 5: Deploy hand-off**
   - [ ] After the change is committed and pushed, hand off to `skills/deploy/SKILL.md`; deploying is the user's
     decision and has an approval gate. `scripts/` is rsynced, so no `deploy.sh` change is required (REQ-010).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/tool_registry.py` | Zero-caller re-check before edit | `rg -n "\.description\b\|\.input_schema\b" scripts/ tests/` | No `ToolDefinition` attribute access (REQ-001) |
| `scripts/shared/tool_registry.py` | Lint, type, complexity, dead-code gates | `uv run ruff check scripts/shared/tool_registry.py`, `uv run mypy --no-namespace-packages scripts/shared/tool_registry.py`, `uv run radon cc scripts/shared/tool_registry.py -s`, `uv run vulture scripts/ --min-confidence 80` | No finding in the target file; the two dead-field findings disappear (REQ-009) |
| `scripts/shared/tool_registry.py` | Docstring format gate | `uv run python tools/check_docstrings.py` | Pass, or the baseline entry is updated in the same step (REQ-003) |
| `scripts/shared/tool_registry.py` | Impact-based tests | `uv run pytest tests/shared/test_tool_registry.py tests/shared/test_tool_registry_counts.py tests/shared/test_tool_registry_reset_protection.py tests/agent/services/test_mcp_tool_discovery.py tests/agent/test_config_dataclasses.py tests/shared/test_route_resolver.py` | 249 passed unchanged (baseline 2026-12-02); no test change (REQ-007) |
| Changed lines | Diff-scoped coverage | `uv run coverage xml` then `uv run diff-cover coverage.xml --compare-branch master --fail-under=90` | No added executable line; the 90% threshold is satisfied vacuously (REQ-009) |
| `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | Docs consistency and content policy | `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_content_policy.py --strict` | Pass with no new warning (REQ-004, REQ-009) |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Docs consistency and content policy | `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py --strict` | Pass with no new warning (REQ-005, REQ-009) |
| Generated reference table | Generator check, no hand edit | `uv run python tools/generate_reference_table.py --check` | No change (REQ-008) |
| Path-keyed gates | Single entry point | `uv run python tools/run_validation_gates.py` | Pass for the changed files (REQ-009) |
| `scripts/shared/tool_registry.py` | Compatibility-leftover gate, exception entry unchanged | `uv run python tools/check_compat_shims.py` | Pass; the `tool-registry-reset-helper` exception entry is still required by the test-only reset helper (Assumptions) |

## Risks
- **Risk**: removing fields that a future `/v1/tools` payload might populate → **Mitigation**: no code path
  constructs `ToolDefinition` from a payload today; the Issue excludes inventing a purpose, and the docstring keeps
  the statement that LLM-visible schemas come from each server's `TOOL_LIST` (REQ-003).
- **Risk**: a test asserts the removed fields indirectly → **Mitigation**: the field-assertion test in
  `tests/agent/services/test_mcp_tool_discovery.py` reads `RuntimeTool`, confirmed from `DiscoveryResult.registry`;
  the targeted tests pass before and after the change (REQ-007).
- **Risk**: the docstring change creates a `check_docstrings.py` violation not in the baseline → **Mitigation**: keep
  the current docstring shape or update `tools/check_docstrings_baseline.txt` in the same step and report it
  (REQ-003, UNK-03).
- **Risk**: `docs/22_mcp/mcp_07_tool_schema_export_policy.md:33` keeps describing removed fields → **Mitigation**:
  report the row to the user and run `tools/check_docs_consistency.py --domain mcp` after the change; stop and report
  if it reports a contradiction, since the Issue's Constraint excludes editing that file (REQ-006, UNK-02).
- **Risk**: the same files are edited by the routing-authority plan → **Mitigation**: implement after that plan
  lands and apply each requirement to the text present at implementation time; the overlap carries no design
  contradiction (Scope, Dependencies).
- **Risk**: unused imports left behind after the field removal → **Mitigation**: `field` and `Any` are removed in the
  same edit and `ruff check` confirms no `F401` finding (REQ-002).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: zero-caller re-check | In Progress | — | — | REQ-001 |
| 2 | Phase 2: field, import, and docstring removal | In Progress | — | — | REQ-002, REQ-003 |
| 3 | Phase 3: documentation rows | In Progress | — | — | REQ-004, REQ-005, REQ-006 |
| 4 | Phase 4: validation gates, tests, diff-cover, generator check | Pending | — | — | REQ-007, REQ-008, REQ-009 |
| 5 | Phase 5: deploy hand-off | Pending | — | — | REQ-010 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261202-155546_01_scripts_shared_tool_registry.py.md | 1,2,4 | Procedure | Completed | — | — |
| implementations/20261202-155546_02_docs_40_shared_shared_02_02_types_and_protocols-tool-and-execution-dto.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261202-155546_03_docs_22_mcp_mcp_03_02_tool-registry.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261202-000706_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261202-144241
- **Evidence revision**: 4cda37ed954ed022ed66872671380ca36fa295f2
- **Related target files**: `scripts/shared/tool_registry.py`, `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`, `docs/22_mcp/mcp_03_02_tool-registry.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent bullet 3; `rules/coding.md` Deprecation policy | `scripts/shared/tool_registry.py` | 1 | AC-001 | Validation plan row 1 | Explicit in issue |
| REQ-002 | Required Changes bullet 1; import-usage search (`scripts/shared/tool_registry.py:39`, `:40`, `:66`) | `scripts/shared/tool_registry.py` | 2 | AC-002 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-003 | Required Changes bullet 2; `scripts/shared/tool_registry.py:49-58`, `:52`; `tools/check_docstrings_baseline.txt:260` | `scripts/shared/tool_registry.py` | 2 | AC-003 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-004 | Documentation Impact bullet 1; `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md:66` | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | 3 | AC-004 | Validation plan row 6 | Explicit in issue |
| REQ-005 | Documentation Impact bullet 2; `docs/22_mcp/mcp_03_02_tool-registry.md:21` | `docs/22_mcp/mcp_03_02_tool-registry.md` | 3 | AC-004 | Validation plan row 7 | Explicit in issue |
| REQ-006 | AI Implementation Instruction (do not touch other documentation); Step 2 finding `docs/22_mcp/mcp_07_tool_schema_export_policy.md:33` | `docs/22_mcp/mcp_03_02_tool-registry.md` | 3 | AC-006 | Validation plan row 7 | Derived from confirmed evidence |
| REQ-007 | Constraints bullet 1; Testing Expectations | `scripts/shared/tool_registry.py` | 4 | AC-005 | Validation plan row 4 | Explicit in issue |
| REQ-008 | Constraints bullet 2 | `docs/22_mcp/mcp_03_02_tool-registry.md` | 4 | AC-006 | Validation plan row 8 | Explicit in issue |
| REQ-009 | Acceptance Criteria bullet 3 | `scripts/shared/tool_registry.py` | 4 | AC-007 | Validation plan rows 2, 4, 5, 9 | Explicit in issue |
| REQ-009 | Acceptance Criteria bullet 3 | `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` | 4 | AC-007 | Validation plan rows 6, 9 | Explicit in issue |
| REQ-009 | Acceptance Criteria bullet 3 | `docs/22_mcp/mcp_03_02_tool-registry.md` | 4 | AC-007 | Validation plan rows 7, 9 | Explicit in issue |
| REQ-010 | `rules/toolchain.md` deploy rule (a deploy step is required when `scripts/` changes); `rules/skill-runtime.md` Change-impact table | `scripts/shared/tool_registry.py` | 5 | AC-008 | `skills/deploy/SKILL.md` hand-off | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261202-155546 -->
