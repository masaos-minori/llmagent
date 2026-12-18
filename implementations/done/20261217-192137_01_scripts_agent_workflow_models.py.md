## Goal
- Add the one vocabulary guard `require_vocabulary()` beside the three frozensets and name it in the vocabulary comment (`REQ-001`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one function after the last vocabulary constant and one sentence in the comment above the vocabularies. The dataclasses and the frozensets stay.

## Assumptions
- Execution preconditions: the flowrev002 procedures are executed first (`finish_attempt()` already lives in its final module shape); locate the guards by symbol. Execution order across this Plan's procedures: 01 first (the helper, with a characterization of the current messages run beforehand), then 02, 03, 04 (the three writers); one commit.
- Step 3a re-run at HEAD: the three guards and the read-side fallback are unchanged (the messages and column labels are as the Plan lists them). Overlap judgments (Step 2): the flowrev004 Plan edits another statement of the same attempt module, and the flowrev006, 008, 012 and 013 Plans edit other regions of the tool-call state module; compatible, locate by content.
- Behavior pin: the existing tests assert the message per table and the `commit=False` path; they run unmodified before and after.


## Design decisions
- Signature `require_vocabulary(value: str, column: str, allowed: frozenset[str]) -> str`; returns the value on success and raises `ValueError` with the exact text `invalid {column} {value!r} (allowed: {sorted(allowed)})`; no new import.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/models.py`

### Procedure
1. Add the function. 2. Extend the comment. 3. Run the vocabulary tests.

### Method
- Add `require_vocabulary` (new) after `TOOL_CALL_STATES` with a docstring (`Raises ValueError`).
- Extend the comment: the writers call the helper below to validate before writing.

### Details
- The message must be byte-identical to the current three copies (they are pinned by the existing tests).
- Executed at HEAD. The comment is the four lines 11-14 at execution (the Plan cited 12-15 at the evidence revision); its third line now names `require_vocabulary()` as the enforcer. The function is at line 41, immediately after `TOOL_CALL_STATES` and before the first dataclass.
- The f-string is the same expression with `column` and `allowed` substituted, so the message is byte-identical; the 12 vocabulary tests and 93 `tests/db/test_create_schema.py` tests pass unmodified (105 passed).
- Mutation check (AC-5): the helper made to return without raising fails the three per-table rejection tests plus the `commit=False` rejection test (4 failed, 8 passed); restored.
- Finding on the Plan's predicted fallout: the helper is public, so `generate_reference_table.py` adds one `agent_api.yaml` entry and one row in the guarded `agent_14` block. The Plan left this as a possible amendment; both were regenerated and `--check` reports no drift.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow tests/db/test_create_schema.py -q`; `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The helper exists with the exact message and the comment names it (`REQ-001`, `REQ-005`).

## Out of Scope
- Status transitions; a dedicated error type; the read-side fallback.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the helper and extend the comment | Completed | 20261218-143347 | 20261218-143347 | require_vocabulary() added at line 41 after TOOL_CALL_STATES; comment line 13 now names the helper. |
| 2 | Run the vocabulary tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-143347 | 20261218-143347 | 105 passed (12 vocabulary + 93 create_schema); full validation sequence plus diff-cover 90% pass; reference table regenerated for the new public entry. |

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
- **Requirement ID**: `REQ-001`, `REQ-005`
- **Source issue**: issues/20261214-135103_flowrev003_single-status-write-guard.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-203144_flowrev003_single-status-write-guard.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192137
- **Related target files**: `scripts/agent/workflow/models.py`
