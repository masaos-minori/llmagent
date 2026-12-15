# Name the title prompt's input cap instead of an inline literal

## Priority
Low

## Summary
`SessionTitleService.generate()` formats its prompt with `first_input[:200]`, a bare literal with no name, no documentation, and no stated relation to the title-length constants. Give the prompt-input bound a named owner next to the prompt, and state that it is an input limit rather than a title-length limit.

## Background
Title length already has a decided owner. `plans/done/20261019-215053_plan.md` resolved the single-constant question by defining the authoritative maximum in `scripts/agent/session.py` (the storage owner of the `title` column) and re-exporting it from `scripts/agent/commands/session_title.py`, keeping the display ellipsis offset (`MAX - 3`) a display-layer value. Current source reflects that decision: `SESSION_TITLE_STORAGE_MAX_CHARS` bounds the stored value inside `AgentSession.set_title()`, and `SESSION_TITLE_DISPLAY_MAX_CHARS` plus `SESSION_TITLE_TRUNCATE_AT` bound the displayed value in the command layer.
The prompt-input bound was never part of that decision. `scripts/agent/services/session_title.py` holds `_TITLE_PROMPT` — which also states the "8 words max, no punctuation at the end" instruction — and caps the text it substitutes with an inline `[:200]`. Nothing names that number, documents it, or says whether it is a token-budget guard, a request-size guard, or an arbitrary safety limit.
(Explicit in code, Confidence: High. The constant-ownership decision is `Confirmed by repository evidence` from the cited plan.)

## Problem
The one number in the title pipeline that a reader may need to change is unnamed and undocumented, and its name would be confused with the two length caps that share the "SESSION_TITLE" prefix if it were introduced later without care. A reader cannot tell whether raising it changes stored titles, displayed titles, or only what the LLM sees. The prompt's own instruction ("8 words max") and the input cap are also unrelated: the cap limits input length, the instruction requests output brevity, and nothing records which of the two is the effective bound.

## Reason for Change
`sessrev011` changes how the title service receives its session target, which touches the same method. Renaming the literal while the ownership question is still fresh keeps the title module's constants to two documented caps plus one documented input bound.

## Implementation Intent
Keep the decided ownership intact: storage cap stays with `AgentSession`, display cap and ellipsis offset stay with the command layer. Introduce a named module-level constant for the prompt input bound, owned by the module that owns the prompt, with a docstring or comment stating what it bounds and that it is independent of the title length caps. Do not change the effective bound value unless the confirmation below resolves it.

## Target Files or Areas
- `scripts/agent/services/session_title.py`
- `scripts/agent/config_dataclasses.py` (only if the bound becomes configuration)

## Required Changes
- Replace the inline `first_input[:200]` with a named constant defined next to `_TITLE_PROMPT`.
- State in the constant's docstring or comment what the bound protects and that it does not limit stored or displayed title length.
- Confirm whether the bound should be configuration next to the existing `title_llm_temperature` / `title_llm_max_tokens` settings, or stay a code constant.

## Constraints
- Do not move, rename or re-derive `SESSION_TITLE_STORAGE_MAX_CHARS`, `SESSION_TITLE_DISPLAY_MAX_CHARS` or `SESSION_TITLE_TRUNCATE_AT`; their ownership is a closed decision in `plans/done/20261019-215053_plan.md`.
- Do not change the effective input bound value in the same change as the rename, unless the question below is answered.
- If the bound becomes configuration, it must follow the existing validation style for `LLMConfig` values and keep the fail-closed config validation behavior.

## Acceptance Criteria
- No bare numeric slice appears in `scripts/agent/services/session_title.py`.
- The new constant's name and docstring make clear it bounds the text sent to the LLM, not the persisted title.
- Title-generation behavior and the generated title values are unchanged.

## Testing Expectations
- `uv run pytest tests/agent/services/test_session_title.py` unchanged in outcome, including the long-input cases.
- `uv run ruff check scripts/agent`.
- If the value becomes configuration, add a config-validation test in the existing LLM-config test module.

## Documentation Impact
Update required: the session-title behavior description in the agent_07 slash-command chapter should state that the prompt input is capped and by what, without quoting the numeric value as a deployed default. No new tables.

## Out of Scope
- Title storage and display caps and their ownership.
- The fallback title wording (`"(New Session)"`) and its ellipsis behavior.
- Session-title audit records.

## Dependencies
- `issues/20261214-112929_sessrev011_own-title-target-once.md` — the same method is being changed there; land this rename first so only one change rewrites `generate()`.

## Unresolved Questions
- Needs confirmation: whether the bound is intended to stay a code constant or become an `[llm]` setting next to the existing title-LLM options. Confirm with the configuration owner before implementing.
- Needs confirmation: whether `200` is an intentional request-size limit tied to `title_llm_max_tokens` semantics, or an arbitrary historical value. Check `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` and the `[llm]` configuration section before treating it as load-bearing.

## AI Implementation Instruction
Rename and document; do not retune the value and do not touch the storage or display constants. Keep the change inside the title service module unless configuration is confirmed as the destination. Report the confirmation result you used.

## Adversarial Verification (2026-12-15)
Verified against HEAD `e18fd3440`. The literal and the closed constant decision are exactly as described; two scope corrections apply (test coverage and the doc chapter).

- Confirmed: `scripts/agent/services/session_title.py:25` holds `_TITLE_PROMPT` with the "8 words max, no punctuation at the end" instruction, and `generate()` (`:52-60`) builds the prompt as `_TITLE_PROMPT.format(text=first_input[:200])` (`:60`); the request body uses `title_llm_temperature` and `title_llm_max_tokens` (`:69-70`). The `[:200]` is a bare inline literal.
- Closed decision confirmed: `plans/done/20261019-215053_plan.md` exists; `SESSION_TITLE_STORAGE_MAX_CHARS = 32` (`scripts/agent/session.py:35`) and `SESSION_TITLE_DISPLAY_MAX_CHARS` (`:36`) live in `session.py`, and `scripts/agent/commands/session_title.py:14` re-exports the display cap while `:18` derives `SESSION_TITLE_TRUNCATE_AT = SESSION_TITLE_DISPLAY_MAX_CHARS - 3`. The rename must not touch these three.
- Correction (test coverage): the Testing Expectations say "including the long-input cases" — **no long-input test exists**. `tests/agent/services/test_session_title.py` has twelve tests, all about HTTP failure wrapping, target staleness (`:175-232`), and log safety; none constructs input longer than 200 chars or asserts the prompt payload. `test_generate_success_returns_title` (`:101-118`) passes `"hello world"` and asserts only the result title and `set_title(title, target=None)`. Nothing pins the `200` value, so the rename is behavior-safe; the plan should add one assertion pinning the prompt string the service builds (via the mocked `http.post` payload) so the documented bound stays tested after the rename.
- Correction (doc chapter): `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` has no session-title generation description — only the `/session rename` row (`:60`). The title-generation behavior description lives in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:74-82` (fallback table, references "over the title length limit") and one sentence in `agent_03_01:88`. The doc edit belongs to `agent_04_01` (one sentence stating the prompt input is capped, without quoting the value), not agent_07.
- Unresolved Question resolved with a recommendation: **keep the bound as a code constant** (`_TITLE_PROMPT_INPUT_MAX_CHARS = 200`) next to `_TITLE_PROMPT`, not an `[llm]` setting. Evidence: no documentation treats `200` as load-bearing (`rg docs/` finds no mention of the prompt-input cap); `title_llm_max_tokens` (`scripts/agent/config_dataclasses.py:142`, default 20) bounds the **output** token count and has no stated relation to input characters; the repo convention recorded at `config_dataclasses.py:160` ("no validators per repo convention" for `*_llm_*` additions) means a new config key would add surface without validation. If the owner later chooses config, the field would go in `LLMConfig` (`:141-142` neighborhood) following the `title_llm_*` naming pattern, and the "8 words max" prompt instruction and the cap remain independent knobs either way.
- Dependency confirmed: `sessrev011` rewrites the same `generate()`/`_save()` flow (`SessionTitleService._save()` re-derives `current_task_target()` and today passes `target=None` to `set_title` when no task identity is bound — pinned by `test_generate_success_returns_title` `:118` and visible at `test_session_title.py:118`); the rename must land first so only one change rewrites `generate()`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-111834
- **Related target files**: `scripts/agent/services/session_title.py`, `scripts/agent/config_dataclasses.py`
