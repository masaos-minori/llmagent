## Goal

Remove the `source` parameter and keyword from the `_snippet` helper so the budget-stage tests construct `MemorySnippet` the way the post-removal dataclass allows, while the existing budget-stage assertions stay unchanged as the `REQ-007` control (Plan `REQ-005`).

## Scope
**Release unit**: field removal and its test alignment

- In scope: the `_snippet` helper in `tests/agent/memory/test_injection.py:66-68` and its 12 call occurrences in the same file.
- Out of this document: the dataclass (seq 02), the production call path (seq 03), the field-set test (seq 04), `tests/agent/test_conversation_state_manager.py` (seq 08), and the budget-stage assertions themselves, which stay as they are.

## Assumptions

- `check_evidence_freshness.py check` reported the source Issue as `changed` because it moved to `issues/done/`; its content was re-read and the Plan's claims hold.
- Verified 2026-12-20: the Plan's "12 call sites" claim is 12 call occurrences spread over 11 lines (`:96-98`, `:107-109`, `:118` carries two, `:127`, `:134`, `:142`, `:145`) plus the definition at `:66`. No call passes a third argument, and no occurrence names `source` as a keyword, so removing the parameter needs no call-site edit.

## Design decisions

- The helper keeps its `(text, score)` shape and its docstring, which already states only the score it carries (`:67`); the third parameter is deleted rather than kept as an ignored argument, which `REQ-005` requires to lock the field set.

## Alternatives considered

- N/A: test-alignment row; keeping an unused parameter contradicts `REQ-005`.

## Implementation
### Target file
`tests/agent/memory/test_injection.py`

### Procedure
1. Change the helper signature (`:66`) to `def _snippet(text: str, score: float) -> MemorySnippet:`.
2. Change the construction (`:68`) to `return MemorySnippet(text=text, score=score)`.
3. Leave all 12 call occurrences and every budget-stage assertion unchanged.

### Method
Helper-signature edit only. Verified: `rg -n "_snippet\(" tests/agent/memory/test_injection.py` shows every call passing two positional arguments (`_snippet("x" * 60, 0.9)`, `trim_to_budget([_snippet("text", 0.4)], ...)`), so no call-site rewrite follows from step 1-2.

### Details
- After the change the only `MemorySnippet` construction in the file is `MemorySnippet(text=text, score=score)`, satisfying `AC-4` for this file.

## Compatibility considerations

- The unchanged budget-stage tests (`trim_to_budget` cases at `:96-145`) are the `REQ-007` control: they keep reading `text` and `score`, so their green result after seq 02-03 is what confirms the reduction ranking did not change.

## Security considerations

- N/A: test helper signature.

## Rollback considerations

- N/A: revert the commit together with the release unit (seq 02-04, 08).

## Validation plan

1. `uv run pytest tests/agent/memory/test_injection.py -q`
2. `uv run pytest tests/agent/memory/ -q`
3. `rg "\.source\b|source=" tests/agent/memory/test_injection.py` finds nothing (`AC-4`)
4. `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- `_snippet` takes `text` and `score` only; the file contains no `source` argument or keyword; all budget-stage tests pass unchanged, confirming `REQ-007`.

## Out of Scope

- `trim_to_budget` behavior (`scripts/agent/memory/scoring.py`); the other test consumers (seq 03 companions, seq 04, seq 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Drop the `source` parameter and keyword from the `_snippet` helper | Completed | 20261220-173916 | 20261220-173937 | Lands with seq 02-04, 08 in the same commit _snippet helper now (text, score); 12 call occurrences unchanged |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261220-173937 | 20261220-174619 | ruff Pass; test_injection 13 passed; tests/agent/memory/ 352 passed (green); rg AC-4 clean end-of-unit run passed |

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
- **Requirement ID**: `REQ-005` (tests stop constructing the removed field), `REQ-007` (budget-stage tests stay green unchanged)
- **Source issue**: `issues/20261220-114220_memrev012_snippet-source-field-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-122256_memrev012_snippet-source-field-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-163556
- **Related target files**: `tests/agent/memory/test_injection.py`
