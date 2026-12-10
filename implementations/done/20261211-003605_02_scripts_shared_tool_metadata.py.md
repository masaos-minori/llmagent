## Goal

Bring the dimension rule stated in the `scripts/shared/tool_metadata.py` docstring in line with the module's contents — one value set per dimension plus a named derived classification set — and state that a verification outcome is not tool-declaration vocabulary (REQ-003, REQ-006, AC-05).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the module docstring of `scripts/shared/tool_metadata.py` (`:3-15`) — the dimension rule sentence and a new boundary sentence about verification outcomes.
- Out of scope: any value, alias, set or function in the module; `scripts/shared/tool_routing_validation.py` (row `01` owns the outcome type); `scripts/shared/resource_scope.py`; `tests/shared/test_tool_metadata.py` (read, not edited).

## Assumptions

- The mismatch is wording only: the docstring says "Each vocabulary dimension is declared as one ``Literal`` alias plus the matching ``frozenset`` of allowed values", while `RETRY_POLICY_RETRYABLE_VALUES` (`scripts/shared/tool_metadata.py:44-49`) is a derived classification subset of the retry dimension, not a dimension value set (`Explicit in code` in the Plan Background).
- `tests/shared/test_tool_metadata.py:31-38` enumerates the five dimension pairs explicitly in `_CLOSED_SETS`, so `RETRY_POLICY_RETRYABLE_VALUES` is not scanned as a dimension set and no test change is needed for a docstring-only edit (AC-05).
- The verification-outcome boundary sentence refers to the typed outcome introduced in row `01`: its status and reason sets are check vocabulary, not values a producer declares on a tool.

## Design decisions

- Docstring-only change (REQ-006, D3-class wording fix): no value, alias or set is added, renamed or removed, so the 31 importers and 10 test files recorded in the Plan's affected-areas table see no shape change.
- State the rule as one value set per dimension **plus derived classification sets named as derived**, matching the existing comment above `RETRY_POLICY_RETRYABLE_VALUES` (`:42-43`) that already explains the derivation; the docstring sentence is what must match, not the code.
- Add one boundary sentence: a verification outcome (the `passed`/`skipped`/`failed` status vocabulary of `scripts/shared/tool_routing_validation.py`) is not tool-declaration vocabulary and does not belong in this module, so a later reader does not extend the declaration sets to carry check states (REQ-003 boundary).

## Alternatives considered

- Rename `RETRY_POLICY_RETRYABLE_VALUES` to drop the trailing _VALUES suffix: rejected because the Plan row is a statement fix, the name is imported by consumers outside this row's ownership, and the derivation is already commented at `:42-43`.
- Exclude the derived set from the docstring's description entirely: rejected, because the stated rule would then still not match the module's contents.

## Implementation
### Target file
`scripts/shared/tool_metadata.py`

### Procedure

- Edit only the module docstring (`scripts/shared/tool_metadata.py:2-21`); leave every statement from `:23` onward byte-for-byte unchanged.
- Amend the dimension-rule paragraph (`:6-9`) to state that the module additionally holds derived classification sets, naming `RETRY_POLICY_RETRYABLE_VALUES` as a derived subset of the retry dimension rather than a dimension value set.
- Add one sentence to the Boundary paragraph (`:18-20`) stating that a verification outcome status is check vocabulary owned by `shared/tool_routing_validation.py` and is not tool-declaration vocabulary.

### Method

- Wording targets: the sentence at `:6-7` becomes "one ``Literal`` alias plus the matching ``frozenset`` per dimension, with derived classification sets such as ``RETRY_POLICY_RETRYABLE_VALUES`` explicitly named as derived"; the boundary paragraph gains "A verification outcome (check status and reason) is not a declarable field value: it lives in `shared/tool_routing_validation.py` and is never added to these sets."
- Keep the existing `REQ-001, REQ-003` requirement citations and the import-linter leaf note (`:15-16`) untouched.

### Details

- No new lines of executable code: coverage per-file rate stays 1.0 as recorded in the Plan's validation baseline.
- The docstring stays well under any documentation-length convention and the module stays far below the 32768 B module-size gate (2721 B at HEAD).

## Compatibility considerations

- 31 importers and 10 test files consume this module; a docstring-only change affects none of them, and `validate_tool_schema_v2()` in `scripts/shared/resource_scope.py` reads the same definitions unchanged (AC-05, Risk mitigation "widest shared vocabulary — wording change must not be read as a value change").
- `tests/shared/test_tool_metadata.py` keeps its closed-set assertions (`:44-48`), single-version-constant assertion (`:56-61`) and no-agent-import assertion (`:64-77`); all pass unchanged.

## Security considerations

- No value or message is involved; the change makes it explicit that check-state strings cannot leak into tool-declaration vocabulary, keeping the closed-set boundary the security-relevant property (REQ-003).

## Rollback considerations

- Revert the docstring alone; it introduces no behavioral dependency, so no other row must be reverted with it.

## Validation plan

- `uv run pytest tests/shared/test_tool_metadata.py` — passes; closed sets and the no-agent rule still hold.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run bandit -r scripts/ -c pyproject.toml` — clean; bandit stays at the recorded baseline (44 low, 0 medium at HEAD).
- `uv run lint-imports` — `shared-is-leaf` kept; `uv run python tools/check_docstrings.py` after touching `scripts/` — no new finding.

## Completion criteria

- The docstring's dimension rule matches the module's contents, with the derived set named as derived (AC-05).
- The boundary sentence stating that a verification outcome is not tool-declaration vocabulary is present (REQ-003).
- `tests/shared/test_tool_metadata.py` passes unchanged.

## Out of Scope

- Adding, renaming or removing any constant, alias or set.
- Adding a safety-tier parity guard (`UNK-03`, handoff to the tool-policy owner).
- Editing `scripts/shared/tool_routing_validation.py` or its tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-031433 | 20261211-031433 |  |
| 2 | No new tests; confirm `tests/shared/test_tool_metadata.py` passes unchanged | Completed | 20261211-031433 | 20261211-031433 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-031433 | 20261211-031433 |  |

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
- **Requirement ID**: `REQ-003` (closed vocabulary boundary), `REQ-006` (stated rule matches contents)
- **Source issue**: `issues/20261204-102137_shared002_runtime-routing-authority.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-151040_shared002_runtime-routing-authority.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-003605
- **Related target files**: `scripts/shared/tool_metadata.py`
