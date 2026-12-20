## Goal

Drop the `source` keyword from the `MemorySnippet` construction in the episodic-injection test helper so the field removal (Plan `REQ-002`) does not break this test, keeping the framed-block assertions unchanged (Plan `REQ-005`, row added by the 2026-12-20 fallout amendment).

## Scope
**Release unit**: field removal and its test alignment

- In scope: the `_memory` helper in `tests/agent/test_conversation_state_manager.py:296-298`.
- Out of this document: the dataclass (seq 02), the production snippet consumer (`scripts/agent/conversation_state_manager.py:178-182`, reference only), and the memory-package tests (seq 03-07).

## Assumptions

- Row provenance: `tools/amend_plan.py` appended this row on 2026-12-20 as a `fallout` amendment after Step 3a verification of row 2 found the construction at `:297` passing `source="episodic"`. The amendment was applied without asking per `skills/plan-to-implementation-procedure/workflow-edge.md` Step 3c and is reported in the cycle's progress report.
- `scripts/agent/conversation_state_manager.py:182` reads `snippet.text` only (`build_memory_block([snippet.text for snippet in snippets])`), so production needs no change for this row.

## Design decisions

- Only the keyword is removed: the helper's purpose (returning snippets from a mocked `on_user_prompt`, `:295-298`) and the framed-block assertions stay, so the test still verifies the behavior it was written for (`REQ-005` locks the field set without weakening the assertion).

## Alternatives considered

- N/A: consumer-compatibility row; leaving the keyword in place raises `TypeError` the moment seq 02 deletes the field.

## Implementation
### Target file
`tests/agent/test_conversation_state_manager.py`

### Procedure
1. Change `:297` to `snippets = [MemorySnippet(text=t) for t in texts]`.
2. Leave the `MemorySnippet` import (`:37`) and every assertion in `TestEpisodicMemoryInjection` unchanged.

### Method
Single-line edit. Verified 2026-12-20: this is the only `MemorySnippet` construction in the file, and the other `source=` occurrences in it (`:315`, `:546`) pass a `source` keyword to the conversation-context message append path, not to `MemorySnippet`, so they MUST NOT be touched by this row.

### Details
- After the change the helper builds `MemorySnippet` with the single required argument, matching the post-removal field set `{text, score}`.

## Compatibility considerations

- The test's stubbed `on_user_prompt` still returns a non-empty list, so the "appends the framed block" and "degraded state" tests keep exercising the same production path.

## Security considerations

- N/A: test fixture construction.

## Rollback considerations

- N/A: revert the commit together with the release unit (seq 02-04, 07).

## Validation plan

1. `uv run pytest tests/agent/test_conversation_state_manager.py -q`
2. `uv run pytest tests/agent/ -q`
3. `uv run python tools/run_validation_gates.py` after staging (`AC-5`)

## Completion criteria

- `TestEpisodicMemoryInjection` passes against the post-removal `MemorySnippet`; the file contains no `MemorySnippet(..., source=...)` construction; its framed-block and degraded-state assertions are unchanged.

## Out of Scope

- The `source` keyword of the conversation-context message append path (`:315`, `:546`, `scripts/agent/context.py`); the memory-package test rows (seq 03-07).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the `source` keyword from the `_memory` helper construction | Completed | 20261220-173953 | 20261220-174619 | Lands with seq 02-04, 07 in the same commit source keyword dropped from _memory helper; message-append source= occurrences untouched |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261220-174619 | ruff Pass; conversation_state_manager 18 passed; end-of-unit run passed |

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
- **Requirement ID**: `REQ-005` (every test that read or constructed the field stops doing so)
- **Source issue**: `issues/20261220-114220_memrev012_snippet-source-field-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-122256_memrev012_snippet-source-field-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-163556
- **Related target files**: `tests/agent/test_conversation_state_manager.py`
