# Remove the parse-error field and the unconsumed declared surface in the command utilities

## Goal
- Decide the two unconsumed surfaces in `scripts/agent/commands/utils.py`: record the decision, execute the recommended removal of the `error` field and the `__all__` declared surface, add the tests that lock the usage-error exception as the parse-failure mechanism and the dataclass field set, and record the module's `ADR-019` status without proposing a merge.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/agent/commands/utils.py` (the `__all__` block at `:17-21` and the `error` field at `:31`, the `ParsedArgs` dataclass block at `:24-31`), the argument-parsing test module `tests/agent/commands/test_command_arg_parsing.py` (raise-path and field-set tests), and the reference-table gate re-run.
- **Out-of-Scope**: `CommandParseError`, which is the next Issue in this batch and stays unmerged with this decision; the usage-error `[usage]` rendering in `scripts/agent/commands/registry.py:145-159`; any merge in the commands package under `ADR-019`; the memory package's `__all__` surface, tracked in the memory batch; any change to parsing behavior or the raise path.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the candidate rule; this Plan requests none. `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` must stay consistent as derived artifacts. Within this Plan the raise-path test lands before the field removal, per the Issue, and all rows land in one commit because the field-set test asserts the post-removal shape.

## Background
- `scripts/agent/commands/utils.py:24-31` defines `ParsedArgs`; the `error: str | None = None  # None = parse success` field is `:31` (checked in Step 2, line numbers re-verified 2026-12-20; the Plan previously cited `:23-31`, where `:23` is the blank line before the decorator).
- `parse_command_args` (`:34-58`, the Plan previously cited `:34-56`, which stops before `return result` at `:58`) never assigns `error`; it only fills `subcommand`, `positional`, and `flags` (checked in Step 2).
- No code reads the field: the `result.error` hits in `scripts/` are `scripts/agent/startup_component_init.py:142-143` and `scripts/agent/mcp_call_recovery.py:203`, both different result types; the two other lines the Plan named are different constructs, `result.errors` (plural list) at `scripts/agent/services/mcp_health.py:512-517` and `embed_result.error_kind` at `scripts/agent/memory/ingestion.py:240`, so neither is a `result.error` read (checked in Step 2/3, re-verified 2026-12-20). No test constructs `ParsedArgs` by name outside the module or reads `error`; a repository-wide search for `ParsedArgs` returns only `scripts/agent/commands/utils.py` and the two generated documentation rows (checked 2026-12-20).
- The command layer reports usage errors by raising: `parse_int_arg` (`:61-89`, the raise paths at `:75-88`; the Plan previously cited `:63-88`, which is the body without the signature) raises `CommandValidationError`, and `scripts/agent/commands/registry.py:145-159` renders `CommandValidationError`, `CommandParseError`, and `CommandDispatchError` as `[usage]` (checked in Step 2).
- `scripts/agent/commands/utils.py:17-21` declares `__all__` with three names (the Plan previously cited `:16-20`, which starts on the blank line before it; re-verified 2026-12-20); no consumer star-imports the module, and the three production consumers (`scripts/agent/commands/cmd_context.py:26`, `scripts/agent/commands/cmd_session.py:28`, `scripts/agent/commands/db_session_ops.py:16`) import `parse_command_args` and `parse_int_arg` by name through normal imports (checked in Step 3). The Issue's statement that no tool reads `__all__` is slightly overstrong: `tools/scan_reexport_usage.py` parses `__all__` blocks as an ad hoc scanner, but it is not a registered gate (`rules/tool-gates.md` has no row for it; `tools/TOOL_DESCRIPTIONS.md:180` records it as a read-only planning aid for `issue-to-plan` Step 3) and runs on an ad hoc tree, not on this module as a contract; the claim is reported as an observation, not changed.
- The API manifest (`registry/manifests/agent_api.yaml:134-148`, three rows: `ParsedArgs` `:134-138`, `parse_command_args` `:139-143`, `parse_int_arg` `:144-148`; the Plan previously cited `:136-143`) and the generated reference rows (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:57-59`, the Plan previously cited `:57-58`, which omits the `parse_int_arg` row at `:59`) record the names by file path from the definitions, not from the declared surface; `tools/generate_reference_table.py:322-346` (`_extract_public_top_level_symbols`) takes names from top-level `ast` class and function definitions, so removing `__all__` cannot change the generated rows, and the field removal changes no signature or summary, so the derived artifacts stay consistent and are re-checked, not hand-edited (checked in Step 2, re-verified 2026-12-20).
- Graph at HEAD `7a1e0d968` (`tools/scan_import_graph.py`): `agent.commands.utils` fan-in 3, fan-out 1 (`agent.commands.exceptions`), no cycle; the module is 2711 B, above the `ADR-019` 2 KB limit, so it is outside the candidate rule; the change adds no edge, so the recorded status does not change (checked in Step 2/3, counts re-verified 2026-12-20 at HEAD `b2339ae3b`: fan-in 3, fan-out 1, no cycle, 2711 B; the three consumers are `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/db_session_ops.py`).
- `tests/agent/commands/test_command_arg_parsing.py` is the argument-parsing test module; it already pins the `parse_int_arg` raise path for invalid and out-of-range input and imports `parse_int_arg` by name (`:18`); it does not name `ParsedArgs`, so the added tests extend this module (checked in Step 2).
- The retired-symbol scan pattern (`tests/tools/test_removed_memory_surface_scan.py`) is the model for the field-set regression test (checked in Step 2).

## Problem
The `error` field states a contract the parser does not implement: a caller that checks `parsed.error` always sees `None`, so a parse failure looks like a success while the real error path is the exception the field does not describe. The declared surface has the same shape in a smaller form: it names three names that nothing imports through the module, so the module presents a public API no consumer uses. Both are carried-over surfaces with no consumer, which makes ownership of the parse-error path ambiguous between the field and the exception.

## Reason for Change
The command package has one usage-error mechanism, `CommandValidationError` rendered as `[usage]`. Keeping a field that states an abandoned return-error mechanism, and a declared surface no caller takes, means the module's contract describes a mechanism and an import path that do not exist.

## Implementation Intent
Record the decision first, then act on the recommended branches: remove the `error` field, because the parser never sets it and no code reads it, and do not add a second error mechanism. Record `__all__` as non-contract and remove it, following the same-kind decision recorded for the memory package in this batch: no consumer imports through it and no registered gate reads it; the contract branch remains open pending owner confirmation and would require giving the surface a consumer. Add, before the field removal, a test locking the usage-error exception as the parse-failure mechanism, and a field-set regression test asserting `ParsedArgs` has exactly `subcommand`, `positional`, and `flags`, following the retired-symbol scan pattern. Parsing behavior, the raise path, and the `[usage]` rendering are unchanged; the derived manifest and generated rows are re-checked by the gate, not hand-edited.

## Requirements
- `REQ-001`: the two decisions are recorded before the file changes: the `error` field is a leftover to remove, and `__all__` is recorded as non-contract — recommended branch, remove — because no consumer imports through the declared surface and no registered gate reads it; both remain pending owner confirmation.
- `REQ-002`: `scripts/agent/commands/utils.py` has no field the parser never sets: `error` and its comment are removed from `ParsedArgs`; no error-returning path is added to the parser.
- `REQ-003`: no unconsumed declared surface remains: `__all__` (`scripts/agent/commands/utils.py:17-21`) is removed under the non-contract decision; the contract branch, if the owner chooses it, requires a named consumer and is not executed in this Plan.
- `REQ-004`: `tests/agent/commands/test_command_arg_parsing.py` is extended, before the field removal, with the raise-path assertion locking `CommandValidationError` as the parse-failure mechanism, and a field-set regression test asserting `ParsedArgs` has exactly `subcommand`, `positional`, and `flags`; existing pins stay green.
- `REQ-005`: the derived artifacts stay consistent: `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` are regenerated or re-checked by the gate, not hand-edited; no behavior-level documentation changes because the `[usage]` rendering documentation is already correct.
- `REQ-006`: `uv run pytest tests/agent/commands/`, `uv run python tools/check_docs_consistency.py`, `uv run python tools/generate_reference_table.py --check`, `uv run lint-imports` (10 kept, 0 broken), and `uv run python tools/run_validation_gates.py` pass.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/utils.py` | Modify | Remove the `error` field and its comment (`:31`) from `ParsedArgs` (the dataclass block is `:24-31`) and remove the `__all__` block (`:17-21`); change no parsing behavior or raise path. | `REQ-002`, `REQ-003` | `scripts/agent/commands/utils.py:17-21,31,34-58` the declared surface, the field, and the parser; 2711 B, outside the `ADR-019` rule, fan-in 3 fan-out 1 (checked in Step 2/3, line numbers re-verified 2026-12-20; the Plan previously cited `:16-20,23-31,34-56`, where `:16` and `:23` are blank lines and `:34-56` stopped before `return result` at `:58`). | `tests/agent/commands/test_command_arg_parsing.py` | Verified |
| `tests/agent/commands/test_command_arg_parsing.py` | Modify | Add the raise-path test and the `ParsedArgs` field-set regression test, following the retired-symbol scan pattern. | `REQ-004` | `tests/agent/commands/test_command_arg_parsing.py:18` the existing parser test module (checked in Step 2). | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/registry.py` | `[usage]` rendering (`:145-159`), read only; the exception mechanism the field contradicts; unchanged. | `REQ-002` |
| `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/cmd_session.py`, `scripts/agent/commands/db_session_ops.py` | The three production consumers (`:26`, `:28`, `:16`), read only; confirm no consumer uses the field or the declared surface. | `REQ-002`, `REQ-003` |
| `registry/manifests/agent_api.yaml` | Manifest rows for `utils.py` (`:134-148`), read only; derived artifact, re-checked by the gate. | `REQ-005` |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Generated reference rows (`:57-59`), read only; derived artifact, re-checked by the gate. | `REQ-005` |
| `tests/tools/test_removed_memory_surface_scan.py` | The retired-symbol scan pattern the field-set test follows, read only. | `REQ-004` |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Candidate rule; the module is above the size limit, recorded as outside the rule, no merge proposed. | Constraints |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the decisions recorded in this Plan's Design section are field removal and non-contract removal of `__all__`, both pending owner confirmation.
- `AC-2` (`REQ-002`): `ParsedArgs` has no field the parser never sets; no error-returning path exists in the parser.
- `AC-3` (`REQ-003`): no unconsumed declared surface remains in `scripts/agent/commands/utils.py`.
- `AC-4` (`REQ-004`): the raise-path test passes, and the field-set test asserts exactly `subcommand`, `positional`, `flags`; a returned-field parse result form cannot return without failing the tests.
- `AC-5` (`REQ-005`): the manifest and generated reference rows stay consistent through the gate without hand edits.
- `AC-6` (`REQ-006`): `uv run pytest tests/agent/commands/`, `uv run python tools/check_docs_consistency.py`, `uv run python tools/generate_reference_table.py --check`, `uv run lint-imports`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `T-1` (`REQ-004`): raise-path test in `tests/agent/commands/test_command_arg_parsing.py`: an invalid numeric argument reaches the caller as `CommandValidationError`; no parsed result carries an error value.
- `T-2` (`REQ-004`): field-set regression test in the same module: `dataclasses.fields(ParsedArgs)` names exactly `subcommand`, `positional`, `flags`.
- `T-3` (`REQ-006`): existing argument-parsing pins stay green; commands-domain documentation consistency check, reference-table gate, and `uv run lint-imports` pass.

## Documentation Impact
No documentation content change: the documented behavior (`usage` errors render as `[usage]`) is already correct. The manifest rows and generated reference rows for `utils.py` are derived artifacts: the field removal changes no signature or summary, so the gate re-run confirms consistency; nothing is hand-edited. The Issue's `__all__` claim about tools is reported as an observation (`tools/scan_reexport_usage.py` parses `__all__` as an ad hoc scanner, not a registered gate).

## Assumptions
- The decision records land in this Plan's Design section before the file changes, per `REQ-001`; the Plan is the record the Issue requires, and the commit carries it.
- `__all__` is treated as non-contract, consistent with the same-kind decision recorded for the memory package in this batch: no consumer imports through the declared surface, no registered gate reads it, and the module's API is recorded from definitions in the manifest.
- The field removal is safe for equality and construction behavior: no test or production code constructs `ParsedArgs` outside the module or reads the field, verified by the consumer scan.
- The tests land before the field removal per the Issue's instruction, so the field-set test defines the target shape the removal then satisfies.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the declared surface (`__all__`) is intended as the module's public contract. | No repository record assigns `__all__` a contract role for this module; no consumer star-imports it and no registered gate reads it. | Recommended option recorded in Design: non-contract, remove. The contract branch remains open pending owner confirmation; choosing it would require giving the surface a consumer. | False |
| UNK-02 | Whether the `error` field was intended for a future parse result that returns rather than raises. | Nothing in the repository states this; the field has no setter and no reader. | Recommended option recorded in Design: leftover, remove. If the owner intends a return-error mechanism, it would be a separate decision that contradicts the single raise mechanism in `registry.py`, so a new Issue would be needed. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/utils.py` | Modify | Low: removal of an unconsumed field and surface, no behavior change | 0 | High (89% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_command_arg_parsing.py` | Modify | Low: added tests | 3 | High (100% single author) | not applicable (rsynced) |

Module size notes:
- scripts/agent/commands/utils.py: 2711 B, headroom 30057 B, above the ADR-019 2 KB candidate line (recorded as outside the rule), no baseline row change

## Design
- Path B classification: decision-dependent classification trigger — whether `__all__` is a contract decides between removal and consumer assignment; the executed branch is two removals plus two tests.
- Architecture analysis: no new module, no new import edge; `uv run lint-imports` stays at 10 kept, 0 broken; `utils.py` must not create circular imports (module docstring), and the change adds no import.
- Dependency graphing (`tools/scan_import_graph.py` at HEAD `7a1e0d968`): `agent.commands.utils` fan-in 3, fan-out 1, no cycle; the module is 2711 B, above the `ADR-019` 2 KB limit, recorded as outside the candidate rule; the change removes no edge, so no module's candidate status changes.
- Consumer scan: `ParsedArgs` name consumers: none outside the module (the three production consumers import `parse_command_args` and `parse_int_arg` only); field consumers: none, all `result.error` hits in `scripts/` are different result types; `__all__` consumers: none, no star import, and `tools/scan_reexport_usage.py` is an ad hoc scanner, not a gate on this module; `error` comment text is quoted by no docs, tool, or manifest row. The change surface is exactly the two target rows.
- Predictable fallout check: module size — `utils.py` shrinks below 2711 B but the candidate rule is defined by the recorded row, and a shrinking under the 2 KB line would flip the module into candidate status if it falls under 2048 B; the removal of `__all__` and the field line leaves the module near 2600 B, still above the line, so no baseline row change; if future edits push it under 2 KB, re-scan per `ADR-019`. Skill size — no covered instruction file changes; pinned counts — no test pins the dataclass field list or `__all__` today; the new field-set test becomes the pin, so no orphaned pin remains; the ADR-file-count pins are unaffected (no ADR file touched, no new file); tool inventory — no tool added or removed; generated blocks — the generated reference rows list names by file path, not by `__all__`, so the gate re-run confirms they stay identical after the removal; documentation consistency — commands-domain check re-run, no other claim names the removed field or surface.
- Design decision (`REQ-001`, `UNK-01`, `UNK-02`, alternatives): removal was chosen for both surfaces because neither has a consumer anywhere in the repository, and because the command package has a single usage-error mechanism through `CommandValidationError`. The alternatives remain open: `__all__` as a contract would need a consumer, and a return-error parse result would need a mechanism decision that contradicts `registry.py`. The field-set test makes the returned-field form fail loudly if reintroduced, so removal does not silently reopen the contract question.

## Implementation steps
1. **Phase 1: Record the decision**
   - [ ] Record the two decisions (`REQ-001`; decisions recorded in this Plan's Design section), no file change.
2. **Phase 2: Core change**
   - [ ] Add the raise-path test and the field-set regression test (`REQ-004`; `tests/agent/commands/test_command_arg_parsing.py`); the field-set test defines the target shape before the removal.
3. **Phase 3: Removals**
   - [ ] Remove the `error` field and its comment from `ParsedArgs` and the `__all__` block (`REQ-002`, `REQ-003`; `scripts/agent/commands/utils.py`).
4. **Phase 4: Validation & Deployment**
   - [ ] Run `uv run pytest tests/agent/commands/`, the commands-domain `uv run python tools/check_docs_consistency.py`, `uv run python tools/generate_reference_table.py --check`, `uv run lint-imports`, and `uv run python tools/run_validation_gates.py` (`REQ-005`, `REQ-006`, `AC-6`; the two target rows land in one commit).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/agent/commands/utils.py` change; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-6`; `scripts/agent/commands/utils.py`).

### Release units
**Unit**: decisions, tests, and the two removals | **Phases**: 1, 2, 3 | **Reason**: the tests assert the post-removal shape, so the tests and the removals land in one commit; the derived artifacts are re-checked rather than edited, so nothing else rides the commit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/utils.py` | Regression, parsing behavior unchanged | `uv run pytest tests/agent/commands/test_command_arg_parsing.py` | Green; subcommand/positional/flags filled as today, raise path unchanged. |
| `tests/agent/commands/test_command_arg_parsing.py` | Contract, usage-error path and field set | `uv run pytest tests/agent/commands/` | Green with the two added tests. |
| `registry/manifests/agent_api.yaml` | Derived-artifact consistency | `uv run python tools/generate_reference_table.py --check` | Passes without hand edits. |
| `scripts/` | Import-layer contract | `uv run lint-imports` | 10 kept, 0 broken. |
| `docs/` | Documentation quality gates | `uv run python tools/run_validation_gates.py` | Passes. |

## Risks
- **Risk**: the owner later decides `__all__` is the module's contract, reopening `REQ-003` → **Mitigation**: `UNK-01` records the open decision with the recommended branch; the contract branch requires a consumer, which no current caller takes, so a reversal is a new decision recorded through a new Issue.
- **Risk**: a future parser change reintroduces a returned error field → **Mitigation**: the field-set test (`T-2`) fails on any field outside the three, and the raise-path test (`T-1`) locks the exception mechanism, so the returned-field form cannot return quietly.
- **Risk**: shrinking `utils.py` under the `ADR-019` 2 KB line could flip it into candidate status → **Mitigation**: the estimated post-removal size stays above the line; the Design records that any future shrink under 2048 B requires a re-scan and a baseline row review, and no merge is proposed here.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the two decisions (`REQ-001`) | Completed | 20261220-222541 | 20261220-222541 | N/A: decisions recorded in this Plan's Design section Both decisions recorded in this Plan's Design section (REQ-001). |
| 2 | Add the raise-path and field-set tests (`REQ-004`) | Completed | — | 20261220-222541 | `tests/agent/commands/test_command_arg_parsing.py` |
| 3 | Remove the field and the declared surface (`REQ-002`, `REQ-003`) | Completed | — | 20261220-222541 | `scripts/agent/commands/utils.py` |
| 4 | Run tests, checks, gates, and deploy hand-off (`REQ-005`, `REQ-006`) | In Progress | 20261220-222541 | — | `scripts/agent/commands/utils.py` Tests, checks, and gates Pass; derived artifacts re-checked without hand edits; deploy hand-off awaits the user's request (Plan Phase 4 approval gate). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-195514_01_scripts_agent_commands_utils.py.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114230_cmdrev005_utils-unconsumed-surface.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-132420
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `scripts/agent/commands/utils.py`, `tests/agent/commands/test_command_arg_parsing.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Unresolved Questions and AI Implementation Instruction; decisions recorded before file changes, both recommended branches removal (checked in Step 2) | N/A: decision record, no file row | Phase 1 | AC-1 | — | Needs confirmation |
| REQ-002 | Required Changes; `scripts/agent/commands/utils.py:31` field never set, no reader (the dataclass block is `:24-31`; checked in Step 2, line numbers re-verified 2026-12-20) | `scripts/agent/commands/utils.py` | Phase 2, 4 | AC-2 | T-1, T-2 | Confirmed by repository evidence |
| REQ-003 | Required Changes; `scripts/agent/commands/utils.py:17-21` declared surface, no star import, no gate reads it (checked in Step 2/3, line numbers re-verified 2026-12-20) | `scripts/agent/commands/utils.py` | Phase 3, 4 | AC-3 | T-3 | Confirmed by repository evidence |
| REQ-004 | Required Changes and Testing Expectations; raise-path test and field-set test in `tests/agent/commands/test_command_arg_parsing.py`, pattern `tests/tools/test_removed_memory_surface_scan.py` (checked in Step 2) | `tests/agent/commands/test_command_arg_parsing.py` | Phase 2 | AC-4 | T-1, T-2 | Confirmed by repository evidence |
| REQ-005 | Documentation Impact; derived artifacts `registry/manifests/agent_api.yaml:134-148` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md:57-59` re-checked, not hand-edited (checked in Step 2, line numbers re-verified 2026-12-20) | N/A: verification only, no file row | Phase 4 | AC-5 | T-3 | Confirmed by repository evidence |
| REQ-006 | Testing Expectations; commands tests, consistency check, reference-table check, lint-imports, gates (checked in Step 2) | N/A: verification only, no file row | Phase 4 | AC-6 | T-3 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-195514 -->
