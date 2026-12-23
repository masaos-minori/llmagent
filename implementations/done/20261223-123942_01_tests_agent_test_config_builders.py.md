## Goal
- Add the characterization test, then replace the `_get_or_default` cases with cases for the new helper and adapt the agreement test.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tests/agent/test_config_builders.py`.

## Assumptions
- The builder is the only construction path that depends on the literal fallbacks; `agent_config_payload()` renders every field and is unaffected.

## Design decisions
- Path A: three files; only private helpers change.
- The Issue marks whether to keep the empty built value `Needs confirmation`. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Option A (chosen): keep the empty set by passing it explicitly. It meets the Issue constraint that built values stay identical, and redaction is unaffected because `DiagnosticStore` unions hardcoded defaults.
- Option B: let the dataclass default apply. Rejected: it changes a built value and the reload comparison of that field inside a refactor; a later change can do it on its own evidence.
- Keep `_get_str_or_default` for `path` (no dataclass default) and the `allowed_root` check.
- Keep key mappings as module constants so the agreement test can read them.
- Predictable fallout check: both source files shrink; no inventory or generated block changes.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/test_config_builders.py`
### Procedure
- Add the characterization test and run it on the unchanged builders (`REQ-001`; `tests/agent/test_config_builders.py`).
- Replace the helper tests and adapt the agreement test (`REQ-002`, `REQ-005`; `tests/agent/test_config_builders.py`).
- Run the Validation plan commands (`REQ-001`; `tests/agent/test_config_builders.py`).
### Method
- Current values must be pinned before the refactor.
### Details
- Current values must be pinned before the refactor.
- `REQ-001`: A test pins the values built from a minimal mapping, for absent keys and for empty strings, before the builders change.
- `REQ-002`: One helper takes a mapping of key to typed getter and returns the keys whose getter result is neither `None` nor an empty string; the getter still runs, so a wrong-typed value or an empty string for a non-string field is rejected as today.
- `REQ-005`: The builder/field agreement test reads the key mappings and the explicit keywords and still fails for an unread field.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py tests/agent/services`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (`REQ-001`, `REQ-003`, `REQ-004`): The characterization test passes before and after the change, for absent keys and empty strings, including an empty `sensitive_fields` when absent.
- `AC-3` (`REQ-002`, `REQ-005`): Wrong-typed values are rejected as before, and the agreement test passes and fails when a key is removed from a mapping.

## Out of Scope
- Changing any default or built value; the dataclass definitions; budget derivation and rejection rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005`
- **Source issue**: issues/20261223-002430_startref010_builder-default-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013349_startref010_builder-default-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-123942
- **Related target files**: `tests/agent/test_config_builders.py`
