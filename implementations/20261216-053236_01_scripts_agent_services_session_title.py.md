## Goal

- Name the title prompt's input bound: define `_TITLE_PROMPT_INPUT_MAX_CHARS` (new) = 200 beside `_TITLE_PROMPT` with an explanatory comment and replace the bare `first_input[:200]` slice in `generate()` (REQ-001 to REQ-003).

## Scope

**Release unit**: constant with its pin test

## Assumptions

- Verified at HEAD 146f02001: `:25` is `_TITLE_PROMPT = "Summarise the following user message in one short phrase (8 words max, no punctuation at the end): {text}"`; `generate()` (`:52`) builds the prompt as `_TITLE_PROMPT.format(text=first_input[:200])` at `:60`; the request body (`:66-72`) carries `messages` / `temperature` (`ctx.cfg.llm.title_llm_temperature`) / `max_tokens` (`ctx.cfg.llm.title_llm_max_tokens`) / `stream`.
- `_TITLE_PROMPT` has no consumer outside the module (`rg -n "_TITLE_PROMPT" scripts/ tests/` matches only this module plus the Plan's phase-3 test import); the constant is private, so the generated API index is unaffected.
- The closed ownership decision (`plans/done/20261019-215053_plan.md`) puts `SESSION_TITLE_STORAGE_MAX_CHARS` / `SESSION_TITLE_DISPLAY_MAX_CHARS` at `scripts/agent/session.py:35-36` and `SESSION_TITLE_TRUNCATE_AT` at `scripts/agent/commands/session_title.py:18`; all three stay byte-identical (REQ-003).
- `scripts/agent/config_dataclasses.py:141-142` (`title_llm_temperature: float = 0.1`, `title_llm_max_tokens: int = 20`) and `:160` ("no validators per repo convention") are the evidence for keeping the bound a code constant; that file must stay byte-identical (REQ-004).
- Commit order (Plan Implementation steps): commit 1 (phase 2) is the constant plus slice switch, commit 2 (phase 3) the pin test, commit 3 (phase 4) the doc sentence; each revert removes exactly one concern.

## Design decisions

- Private name carrying PROMPT_INPUT in the middle, placed immediately after `_TITLE_PROMPT`, so the name states what it bounds and cannot be confused with the SESSION_TITLE_ prefix family (Design decision 2).
- Comment content (REQ-001): it bounds the `first_input` text substituted into the prompt (what the LLM sees); it is independent of the three title-length constants; it is a code constant, not configuration.

## Alternatives considered

- An `[llm]` config setting beside `title_llm_*`: rejected on the Assumptions evidence (undocumented value, output-only siblings, no-validator convention); recorded as the owner decision `UNK-01`, reported not implemented.
- a SESSION_TITLE_INPUT_MAX_CHARS name in `session.py`: rejected - it joins the constant to the storage-cap family the Issue forbids entangling.
- A local variable inside `generate()`: rejected - invisible to readers of the prompt.

## Implementation

### Target file
`scripts/agent/services/session_title.py`

### Procedure

1. In commit 1 (Plan Phase 2): insert `_TITLE_PROMPT_INPUT_MAX_CHARS = 200` with its comment immediately after `:25`.
2. Change `:60` to `prompt = _TITLE_PROMPT.format(text=first_input[:_TITLE_PROMPT_INPUT_MAX_CHARS])`; change nothing else in the file.

### Method

- Value unchanged at 200; generated title behavior is byte-identical by construction (REQ-003).

### Details

- `200` is treated as an arbitrary historical request-size guard, not tied to `title_llm_max_tokens` semantics (no documentation says otherwise; Assumptions bullet 3 of the Plan, reported per REQ-007).
- Module size grows ~300 bytes, well under the 32768-byte gate.

## Compatibility considerations

- The `sessrev011` Plan rewrites this same `generate()` later and declares its `Depends on` bullet on this Plan: landing the rename first means exactly one change rewrites the method body (Plan Reason for Change).
- `tests/agent/commands/test_agent_cmd_session.py` (84) exercises the command layer that calls `generate()`; it must pass unchanged.

## Security considerations

- Constant rename only; the request-size guard value is unchanged (REQ-003).

## Rollback considerations

- Commit 1 reverts alone (Plan Release unit 1 half); the phase-3 test commit must revert with it if the pin test has already landed (the unit's two commits revert bottom-up).

## Validation plan

- `rg -n "\[:[0-9]+\]" scripts/agent/services/session_title.py`: no match (AC-1).
- `rg -n "_TITLE_PROMPT_INPUT_MAX_CHARS" scripts/agent/services/session_title.py`: definition plus the one `generate()` use (AC-1).
- `git diff -- scripts/agent/session.py scripts/agent/commands/session_title.py scripts/agent/config_dataclasses.py`: empty (AC-2, REQ-004).
- `uv run pytest tests/agent/services/test_session_title.py -q`: re-captured baseline, all pass (AC-3 before the new test lands).
- `uv run ruff check scripts/agent` and `uv run mypy scripts/agent`: green.

## Completion criteria

- The bound has a name, a comment, a use site that names it, and no numeric slice survives in the module (REQ-001 to REQ-003; AC-1, AC-2).

## Out of Scope

- the three SESSION_TITLE_ prefix constants and their ownership, `generate()`'s signature and the `_save(ctx, title)` target flow (`sessrev011` Plan), the fallback title wording, and any config key (`REQ-004`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the constant beside the prompt and switch the slice | Pending | — | — | REQ-001 to REQ-003; commit 1; Plan step 2 |
| 2 | Run the AC-1 greps, the untouchable-file diff check, ruff and mypy | Pending | — | — | AC-1, AC-2; REQ-004 no-config gate |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004
- **Source issue**: issues/20261214-111834_sessrev010_name-title-truncation-caps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-182134_sessrev010_name-title-truncation-caps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-053236
- **Related target files**: `scripts/agent/services/session_title.py`
