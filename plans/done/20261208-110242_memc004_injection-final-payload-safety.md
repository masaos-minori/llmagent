## Goal
- Prove with tests at the turn-runner boundary and in the framing and snippet modules that the existing context-budget enforcement and untrusted-input framing hold for the residual cases the current suite does not cover: block-marker forgery, irreducible overflow with injected blocks, and the limits of regex redaction.

## Priority
Medium

## Scope
- **In-Scope**: Characterization and regression tests in `tests/agent/test_llm_turn_runner.py`, `tests/agent/memory/test_memory_injection_security.py` and `tests/agent/repository_context/test_framing.py`; recording the verified behavior of the final payload gate; reporting any demonstrated gap as a Plan amendment.
- **Out-of-Scope**: Redesigning the budget model; DB schema and recovery; embedding and retrieval; wiring the injection services into the Agent runtime; changing `scripts/` before a gap is demonstrated and its fix is approved; claiming regex redaction is complete; documentation edits to the operations page (read-only here).
- **Dependencies**: none. Independent of the vector-schema-mode and embedding/dedup Plans (can run in parallel). Its results feed the design-reconcile Plan (memc005) where relevant.

## Background
Verified 2026-12-08: `scripts/agent/llm_turn_runner.py` is the single context-budget enforcement point; `_check_final_payload_budget` runs before the first request and on the final-answer path, uses the exact tokenizer and fails closed for tokenizer failure, unresolved model limit and irreducible overflow. `TestPayloadBudgetEnforcement` (14 tests from line 1480) and `tests/agent/test_context_budget.py` already cover oversize, tokenizer failure, unresolved window, developer category, marker attribution and protected content. Snippet trimming (`truncate_snippet`) is character-based and unconditional, so the Issue's exact-token-count concern does not apply to it. Residual, unproven cases: `_message_category` attributes a system message by `_memory_injected` and a content prefix; `framing._neutralize` neutralizes fences, role tags and role headings but not the `[repository-context]` / `[/repository-context]` markers inside file content; `filter_pii` is regex-only.

## Problem
The pure budget model and the runner wiring are tested, but boundary-marker forgery, an irreducible overflow that involves injected blocks, and the limits of regex redaction are not proven, so the safety statements rest on partial evidence.

## Reason for Change
An oversized payload or a forged boundary marker is a correctness and security-relevant risk that is currently unproven rather than known broken.

## Implementation Intent
Prove before fixing: add tests that exercise each residual case against the current code. A test that exposes a real gap is reported as a gap and is not fixed in this Plan; the fix needs a Plan amendment with approval (scope or behavior change). A passing test is kept as regression evidence.

## Requirements
- `REQ-001`: Prove at the runner boundary that content which only claims a block marker (no `_memory_injected` flag) is not attributed to a protected or reducible category, and that an injected block keeps its owner category.
- `REQ-002`: Prove at the runner boundary that an irreducible overflow with both injected blocks present raises the fail-closed error before the LLM client is called.
- `REQ-003`: Characterize the limits of `filter_pii` with a test that pins shapes it does not redact, without asserting that redaction is complete.
- `REQ-004`: Test whether repository-context content containing the block markers can close or reopen the framed block, and whether a memory snippet can forge the memory header or the repository-context markers.
- `REQ-005`: Record commands and exit codes of the executed tests and gates; report any demonstrated gap, unapproved change or blocked item instead of fixing it.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed at 20261208: every row `Verified`,
paths audited by `finalize_plan.py`; see `rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_llm_turn_runner.py` | Add tests: claimed-marker content without the flag, injected blocks plus irreducible overflow, no client call | Residual runner-boundary cases not in `TestPayloadBudgetEnforcement` | REQ-001, REQ-002, REQ-005 / AC-001, AC-002, AC-005 | `tests/agent/test_llm_turn_runner.py` class `TestPayloadBudgetEnforcement` lines 1480-1700 (14 tests; none uses a user message that merely starts with a marker); `scripts/agent/llm_turn_runner.py` lines 209-262, 316-355 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Add a `filter_pii` limits test and a snippet-forgery test (snippet text equal to the repository-context markers keeps the block header first) | Redaction limits and snippet forgery are unproven | REQ-003, REQ-004 / AC-003, AC-004 | `tests/agent/memory/test_memory_injection_security.py` lines 28-110 (redaction patterns) and 318-335 (header lookalike); `scripts/agent/memory/snippet_filter.py` lines 48-128 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/repository_context/test_framing.py` | Add a test that file content containing `[repository-context]` and `[/repository-context]` cannot produce a second block boundary | `_neutralize` does not touch the markers (framing.py lines 52-66) | REQ-004 / AC-004 | `tests/agent/repository_context/test_framing.py` lines 33-34 and 69-70, 137, 193 test the markers only on header lines; `scripts/agent/repository_context/framing.py` lines 31-32, 52-81 (checked in Step 3) | N/A: documentation or test row | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/llm_turn_runner.py` | The single enforcement point and `_message_category` attribution rule under test | REQ-001, REQ-002 |
| `scripts/agent/context_budget.py` | Pure budget model: categories, reduction order and fail-closed reasons | REQ-002 |
| `scripts/agent/memory/snippet_filter.py` | `filter_pii`, `neutralize_snippet_text`, `build_memory_block` | REQ-003, REQ-004 |
| `scripts/agent/repository_context/framing.py` | `BLOCK_START`, `BLOCK_END` and `_neutralize` under test | REQ-004 |
| `scripts/agent/memory/injection.py` | Assembles the memory block; read to confirm the snippet path | REQ-004 |
| `scripts/agent/history.py` | Uses `REASON_TOKENIZER_FAILURE` on the history path | REQ-002 |
| `tests/agent/test_context_budget.py` | Existing pure-model coverage of protected content and irreducible overflow | REQ-002 |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Read-only here: owner of the injection and budget design constraint; changes are handed to its owner | REQ-005 |

## Acceptance Criteria
- `AC-001` (REQ-001): A user or system message that starts with a block marker but lacks `_memory_injected` is counted in its own role category, never in `EPISODIC_MEMORY` or `REPOSITORY_CONTEXT`; the existing attribution tests stay green.
- `AC-002` (REQ-002): With both blocks injected and the window smaller than the protected content, `_stream_llm` raises `ContextBudgetExceededError` and the client mock is never called.
- `AC-003` (REQ-003): The limits test names at least one email and one key shape that the patterns do not redact, with a comment that regex redaction is partial.
- `AC-004` (REQ-004): Each forgery test either passes (the boundary holds) or is recorded as a demonstrated gap with the exact input; a gap is not fixed in this Plan.
- `AC-005` (REQ-005): The executed `uv run pytest` and `uv run python tools/run_validation_gates.py` commands and their exit codes are recorded; blocked or unapproved items are reported.

## Tests
- REQ-001, REQ-002: `tests/agent/test_llm_turn_runner.py` (runner boundary, mocked client).
- REQ-003, REQ-004: `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/repository_context/test_framing.py`.
- REQ-005: `uv run pytest tests/agent/test_llm_turn_runner.py tests/agent/memory/test_memory_injection_security.py tests/agent/repository_context/test_framing.py tests/agent/test_context_budget.py`.

## Documentation Impact
N/A: tests only. The Issue's design-constraint update applies only if a gap is fixed; that page is owned elsewhere and any change is handed to its owner and to the design-reconcile Plan (REQ-005).

## Assumptions
- The user decided on 2026-12-08 to record the missing production wiring of the Memory services as an Unknown and to add no wiring, so the tests target the runner, the framing module and the snippet module directly.
- A test that exposes a real gap is a reportable finding; fixing it is a Plan amendment of class scope or behavior change (`rules/workflow-lifecycle.md` Plan Amendment Approval Classes) and needs approval first.
- The Issue's claim that snippet trimming without an exact token count may return untrimmed content is not supported by the code (`truncate_snippet` is character-based and unconditional) and needs no row.
- Prior done work (`startrev001`, `amem007`) is treated as evidence only after the tests above pass against the current source.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the injection path is reachable at runtime | No production construction of the injection service and no setter of `_memory_injected` found in `scripts/` | Owner confirms intent in the design-reconcile Plan; no wiring is added here | False |
| UNK-02 | Whether `[repository-context]` markers inside file content can forge a block boundary | `_neutralize` has no marker rule; no test asserts the behavior | The REQ-004 test in `tests/agent/repository_context/test_framing.py` answers it; a gap becomes a Plan amendment | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_llm_turn_runner.py` | Modify | Low: test-only | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low: test-only | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/repository_context/test_framing.py` | Modify | Low: test-only | 1 | High (100% single author) | not applicable (rsynced) |

## Design
Decisions: tests only, no `scripts/` change, because the Issue says prove before fixing and Global Rule 4 forbids speculative code; the contingent fix for a demonstrated gap (for example marker neutralization in `scripts/agent/repository_context/framing.py`) is a Plan amendment with approval, not a row. Path A: three test files, no public interface change, no schema. Consumer scan: not applicable (no symbol or schema change). Predictable fallout: none - no list, inventory, tool or generated block changes; module size - test files only. Baseline (`workflow.md` Step 5): `radon`, `vulture` and `bandit` target Python files under `scripts/` or `tools/`, and none is a target here: `N/A: no Python target under scripts/ or tools/`; diff-cover is recorded as not applicable for a test-only change.

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order; each step is a Phase.

1. **Phase 1: Prove the residual cases**
   - [ ] Add runner-boundary tests for claimed markers and for irreducible overflow with injected blocks (REQ-001, REQ-002; `tests/agent/test_llm_turn_runner.py`).
   - [ ] Add the redaction-limits and snippet-forgery tests (REQ-003, REQ-004; `tests/agent/memory/test_memory_injection_security.py`).
   - [ ] Add the repository-context marker test (REQ-004; `tests/agent/repository_context/test_framing.py`).
2. **Phase 2: Validate and report**
   - [ ] Run the four test modules and `uv run python tools/run_validation_gates.py` after `git add -N` of changed files; report each demonstrated gap with its exact input and each unapproved or blocked item (REQ-005; `tests/agent/test_llm_turn_runner.py`). No deploy step: no `scripts/` or `config/` change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_llm_turn_runner.py` | Unit (async, mocked client) | `uv run pytest tests/agent/test_llm_turn_runner.py -k PayloadBudget` | Pass; client mock not called on overflow |
| `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/repository_context/test_framing.py` | Unit | `uv run pytest tests/agent/memory/test_memory_injection_security.py tests/agent/repository_context/test_framing.py` | Pass, or a recorded gap |
| Changed test files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy` | No findings |
| Gates | Gates | `uv run python tools/run_validation_gates.py` | Exit 0 |

## Risks
- **Risk**: A new test exposes a real gap, which this Plan does not fix → **Mitigation**: Report the gap with the exact input and file the fix as a Plan amendment needing approval; the test is kept marked as a known gap only with that approval
- **Risk**: A characterization test of regex limits is read as a guarantee → **Mitigation**: The test comment and the Plan state that redaction is partial; no assertion claims completeness
- **Risk**: High churn of `tests/agent/test_llm_turn_runner.py` causes merge conflicts → **Mitigation**: Run the post-freeze overlap report; the new tests are appended to the existing class

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Prove the residual cases | Completed | — | 20261208-135207 |  |
| 2 | Validate and report | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261208-133014_01_tests_agent_test_llm_turn_runner.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261208-133014_02_tests_agent_memory_test_memory_injection_security.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-133014_03_tests_agent_repository_context_test_framing.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-160242_memc004_injection-final-payload-safety.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261208-110242
- **Evidence revision**: ab7d5b7b017334176d26a23688ab4717081786f1
- **Related target files**: `tests/agent/test_llm_turn_runner.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/repository_context/test_framing.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (protected content; marker forgery); llm_turn_runner.py:233-262 | `tests/agent/test_llm_turn_runner.py` | 1, 2 | AC-001, AC-002, AC-005 | `tests/agent/test_llm_turn_runner.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (irreducible overflow; repository context; episodic reduction) | `tests/agent/test_llm_turn_runner.py` | 1, 2 | AC-001, AC-002, AC-005 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-005 | Issue Acceptance Criteria (commands and exit codes; blocked changes reported) | `tests/agent/test_llm_turn_runner.py` | 1, 2 | AC-001, AC-002, AC-005 | `tests/agent/test_llm_turn_runner.py` | Explicit in issue |
| REQ-003 | Issue Required Changes (redaction limits); Constraints (no completeness claim) | `tests/agent/memory/test_memory_injection_security.py` | 1 | AC-003, AC-004 | `tests/agent/memory/test_memory_injection_security.py` | Explicit in issue |
| REQ-004 | Issue Required Changes (untrusted snippet framing, marker forgery); framing.py:52-66 | `tests/agent/memory/test_memory_injection_security.py` | 1 | AC-003, AC-004 | `tests/agent/memory/test_memory_injection_security.py` | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes (untrusted snippet framing, marker forgery); framing.py:52-66 | `tests/agent/repository_context/test_framing.py` | 1 | AC-004 | `tests/agent/repository_context/test_framing.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261208-133014 -->
