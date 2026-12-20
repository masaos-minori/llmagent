## Goal
- Delete the three unused command exception classes `CommandRenderingError`, `UnknownTierError`, and `UnknownPresetError`, repoint the one test that uses `UnknownPresetError` to a live class with identical `[usage]` rendering, and correct the documentation and generated references that name them.

## Priority
Low

## Scope
- **In-Scope**: delete the three classes from `scripts/agent/commands/exceptions.py`; repoint `tests/agent/commands/test_command_registry_dispatch.py`; fix `agent_07_03`; regenerate the manifest and the generated references.
- **Out-of-Scope**: unknown-tier rejection, a rendering-error contract for `CliOutputPort.write_table`, any change to `_emit_command_error` classification, the duplicated test harnesses, and the other replrev Issues.
- **Dependencies**: N/A: none. Sequencing-only: the vocabulary-deletion Plan for the command enums and `MaskedArgs` also regenerates the same generated reference, and the registry lookup Plan edits `registry.py`; regenerate once per commit.

## Background
`scripts/agent/commands/exceptions.py` declares `CommandRenderingError`, `UnknownPresetError`, and `UnknownTierError`; `rg` over `scripts`, `tests`, `docs`, `tools`, and `registry` finds raisers of none of them. `UnknownPresetError` has one test user (`tests/agent/commands/test_command_registry_dispatch.py:14,68`) and `agent_07_03:83` names it and `UnknownTierError` as `[usage]` subclasses.

## Problem
The module advertises an error vocabulary the command layer does not use. Verification against the tree confirmed the Issue and found two more places the Issue does not list: the three classes are manifest entries in `registry/manifests/agent_api.yaml:116-132`, so the manifest must be regenerated with the reference tables rather than only the generated documents; and the Issue's repoint suggestion (`UnknownSubcommandError`) works because `_emit_command_error` treats `CommandValidationError`, `CommandParseError`, and `CommandDispatchError` alike (`registry.py:155-166`), but the test's own comment says it proves the `CommandValidationError` path, so repointing to `CommandValidationError` itself preserves intent exactly.

## Reason for Change
An unused exception implies behavior (tier rejection, rendering classification) the REPL does not implement and keeps a doc sentence describing that contract.

## Implementation Intent
Delete all three; repoint the test to `CommandValidationError("Unknown preset 'gold'. Valid: silver")` so the asserted `write_validation_error` rendering is unchanged; reword the doc line to name only live classes (`CommandValidationError`, `CommandParseError`, `CommandDispatchError`, `UnknownSubcommandError`).

## Requirements
- `REQ-001`: Delete `CommandRenderingError`, `UnknownPresetError`, and `UnknownTierError` from `scripts/agent/commands/exceptions.py`, leaving the six live classes unchanged.
- `REQ-002`: Repoint `test_dispatch_validation_error_uses_usage_tag` to `CommandValidationError` so it keeps the same assertions: `write_validation_error` called, `write_error` and `write_fatal` not called.
- `REQ-003`: Update `agent_07_03` line 83 so the `[usage]` subclass examples name only existing classes.
- `REQ-004`: Regenerate `registry/manifests/agent_api.yaml` and the generated subpackage reference so none of the three names remains.
- `REQ-005`: `_emit_command_error` behavior is unchanged and no replacement exception class is introduced.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/commands/test_command_registry_dispatch.py` | Modify | Repoint the `[usage]` test to `CommandValidationError` | REQ-002; AC-2 | `tests/agent/commands/test_command_registry_dispatch.py:14,62-76` (checked in Step 2) | itself | Verified |
| `scripts/agent/commands/exceptions.py` | Modify | Delete the three unused classes | REQ-001, REQ-005; AC-1 | `scripts/agent/commands/exceptions.py:21,40,53`; `rg` finds no raiser (checked in Step 3) | `tests/agent/commands/test_command_registry_dispatch.py` | Verified |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Modify | Fix the subclass examples at line 83 | REQ-003; AC-3 | `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:83` names `UnknownPresetError` and `UnknownTierError` (checked in Step 2) | N/A: documentation | Verified |
| `registry/manifests/agent_api.yaml` | Modify | Regenerate with the manifest generator | REQ-004; AC-4 | `registry/manifests/agent_api.yaml:116-132` list the three classes (checked in Step 3) | N/A: generated file | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Regenerate the guarded block | REQ-004; AC-4 | `docs/23_agent/agent_14_reference-api-subpackages-generated.md:53-56` (checked in Step 3) | N/A: generated file | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/registry.py` | `_emit_command_error` classification (`:155-166`) that must not change | REQ-005 |
| `scripts/agent/commands/cmd_mcp.py` | Raises `UnknownSubcommandError`; the tier display uses a lookup fallback, not `UnknownTierError` | REQ-001 |
| `scripts/agent/commands/output_port.py` | `write_table` raises a plain `ValueError`, the only real rendering failure | REQ-001 |

## Acceptance Criteria
- AC-1: `rg -n "CommandRenderingError|UnknownTierError|UnknownPresetError" scripts tests docs registry` returns no match (REQ-001).
- AC-2: `uv run pytest tests/agent/commands/test_command_registry_dispatch.py` passes with the same four assertions (REQ-002).
- AC-3: the `agent_07_03` sentence names only classes that exist and the doc gates pass (REQ-003).
- AC-4: after the generator run, only the three removed entries disappear and `uv run python tools/generate_reference_table.py --check` reports no drift (REQ-004).
- AC-5: `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands`, and `uv run pytest tests/agent/commands -q` pass (REQ-005).

## Tests
- No new test: the repointed test keeps its assertions on the validation-error rendering path (REQ-002).
- Run `tests/agent/commands` before and after and confirm no other node changes (REQ-005).

## Documentation Impact
Required (REQ-003, REQ-004): `agent_07_03` line 83 and the regenerated manifest and `agent_14` reference, located through `docs/00_index.md` task-scope mapping; edits follow `skills/python-documentation/SKILL.md` and the doc gates of `rules/tool-gates.md`; docs stay in English.

## Assumptions
- `UnknownPresetError` is deleted rather than kept as a documented probe, because a live `CommandValidationError` renders identically and the Issue's preferred outcome is deletion.
- No code adds tier validation (explicitly out of scope).
- Overlap with the other replrev Plans on the generated reference and `registry.py` is sequencing only; regenerate once per commit.
- Overlap on `registry/manifests/agent_api.yaml` and `agent_14_reference-api-subpackages-generated.md` between the exception-trim Plan and the vocabulary-deletion Plan was judged compatible in Step 8b: they remove different manifest rows; land one at a time and regenerate once per commit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a maintainer wants a named example subclass kept for `[usage]` documentation | No document states it; the Issue leaves it to the implementer | Plan deletes and documents `UnknownSubcommandError` as the example | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/commands/test_command_registry_dispatch.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/exceptions.py` | Modify | Low | 0 | High (75% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 45 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low | 26 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (five targets; a public-surface deletion and generated files).

Architecture: no import changes; `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg` over `scripts tests docs registry tools` lists exactly the three definitions, one test user, one doc sentence, and the manifest and generated rows. Consumer scan (removal of three public names): every candidate is a row.

Predictable fallout check: generated blocks - three manifest entries and three generated rows disappear; module size and pinned counts: none; skill size and tool inventory: not affected.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: none.

Validation quality baseline (HEAD `655b82704`, 2026-12-15): `vulture --min-confidence 60` reports the three classes (and the live ones, because they are raised dynamically); `bandit -c pyproject.toml` has no finding for the file. diff-cover: deletions plus one test argument; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Repoint the test**
   - [ ] Change the test to raise `CommandValidationError` and run it green while the old class still exists (REQ-002; `tests/agent/commands/test_command_registry_dispatch.py`)
2. **Phase 2: Delete the classes**
   - [ ] Delete the three classes (REQ-001, REQ-005; `scripts/agent/commands/exceptions.py`)
3. **Phase 3: Correct the document**
   - [ ] Reword `agent_07_03` line 83 (REQ-003; `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`)
4. **Phase 4: Regenerate**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests` then `--check` and confirm only the three entries changed (REQ-004; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`)
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the validation plan; the change is rsynced by `deploy.sh`. Deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`) (REQ-005; all target rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/` | Unit | `uv run pytest tests/agent/commands -q` | Pass |
| `scripts/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy --no-namespace-packages scripts/agent/commands`; `PYTHONPATH=scripts uv run lint-imports` | Clean; 10 kept, 0 broken |
| manifest and reference | Generator | `uv run python tools/generate_reference_table.py --manifests`; `--check` | Only three entries removed; no drift |
| `docs/23_agent/` | Doc gates | `uv run python tools/run_validation_gates.py` | Pass |
| repository | Claim sweep | `rg -n "CommandRenderingError|UnknownTierError|UnknownPresetError" scripts tests docs registry` | No match |

## Risks
- **Risk**: another replrev change regenerates the same files concurrently → **Mitigation**: land one at a time and regenerate once per commit.
- **Risk**: the repointed test no longer exercises a subclass rendering → **Mitigation**: the test's stated intent is the `CommandValidationError` path, which it now uses directly.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: repoint the test (row 1) | Completed | — | 20261215-162205 |  |
| 2 | Phase 2: delete the classes (row 2) | Completed | — | 20261215-162205 |  |
| 3 | Phase 3: correct the document (row 3) | Completed | — | 20261215-162205 |  |
| 4 | Phase 4: regenerate manifest and reference (rows 4-5) | Completed | — | 20261215-162205 |  |
| 5 | Phase 5: verification and deployment hand-off (no target row) | Completed | — | — | rsynced; deploy is the user's decision; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-120405_02_scripts_agent_commands_exceptions.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-120405_03_docs_23_agent_agent_07_03_cli-and-commands-command-registry.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-120405_04_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-120405_05_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-102120_replrev002_trim-command-exceptions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-114352
- **Evidence revision**: 655b8270437508799f4c3d4de5b6ca05b32c9cfb
- **Related target files**: `tests/agent/commands/test_command_registry_dispatch.py`, `scripts/agent/commands/exceptions.py`, `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Constraints; test at `test_command_registry_dispatch.py:62-76` | `tests/agent/commands/test_command_registry_dispatch.py` | 1 | AC-2 | `tests/agent/commands/test_command_registry_dispatch.py` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes; Step 2 `rg` shows no raiser | `scripts/agent/commands/exceptions.py` | 2 | AC-1 | `tests/agent/commands/test_command_registry_dispatch.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints and AI Implementation Instruction | `scripts/agent/commands/exceptions.py` | 2 | AC-1 | `tests/agent/commands/test_command_registry_dispatch.py` | Explicit in issue |
| REQ-003 | Issue Documentation Impact | `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-004 | Step 2: the manifest lists all three | `registry/manifests/agent_api.yaml` | 4 | AC-4 | N/A | Confirmed by repository evidence |
| REQ-004 | Step 2: the manifest lists all three | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-120405 -->
