## Goal
- Give the title prompt's input bound a name: replace the bare `first_input[:200]` in `SessionTitleService.generate()` with a documented module constant next to `_TITLE_PROMPT`, pin the bound with one new payload-level test so the documented number stays tested, and state in the state-model doc that the prompt input is capped without quoting the value.

## Priority
Low

## Scope
- **In-Scope**: adding `_TITLE_PROMPT_INPUT_MAX_CHARS = 200` as a module-level constant beside `_TITLE_PROMPT` in `scripts/agent/services/session_title.py` with a comment stating what it bounds and that it is independent of the title-length caps; replacing the inline `first_input[:200]` at `:60` with the constant; adding one test to `tests/agent/services/test_session_title.py` that asserts the prompt payload the service builds (via the mocked `http.post` json kwarg) for an input longer than the bound and an input shorter than it; adding one sentence to `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` recording that the prompt input is capped by a service-owned bound.
- **Out-of-Scope**: `SESSION_TITLE_STORAGE_MAX_CHARS`, `SESSION_TITLE_DISPLAY_MAX_CHARS`, and `SESSION_TITLE_TRUNCATE_AT` and their ownership (closed decision in `plans/done/20261019-215053_plan.md`; verification re-confirmed the three live at `scripts/agent/session.py:35-36` and `scripts/agent/commands/session_title.py:14`, `:18`); the `generate()` signature and the `_save(ctx, title)` target flow (owned by the `sessrev011` Plan); the fallback title wording (`"(New Session)"`) and its ellipsis behavior; session-title audit records; `scripts/agent/config_dataclasses.py` - the verification recommendation keeps the bound a code constant, so no config key is added (the config alternative is recorded as an owner decision in `Assumptions`).
- **Dependencies**: one ordering dependency on an already Frozen Plan, recorded as the `Depends on` bullet below; no dependency on a non-Frozen plan.
  - **Depends on**: `plans/20261215-180605_sessrev013_build-session-test-schemas.md` | shared target row | `tests/agent/services/test_session_title.py`: `sessrev013` repoints this file's fixture import at `:19` from `tests.agent.test_session_restore` to the shared fixture module; this Plan adds a test function to the same file. Landing after `sessrev013` keeps the import repoint and the new test in separate, independently revertable commits.

## Background
- `scripts/agent/services/session_title.py:25` holds `_TITLE_PROMPT` - "Summarise the following user message in one short phrase (8 words max, no punctuation at the end): {text}" - and `generate()` (`:52-60`) builds the prompt as `_TITLE_PROMPT.format(text=first_input[:200])` at `:60`; the `200` is a bare inline literal with no name, no comment, and no stated relation to the title-length constants. The request body uses `title_llm_temperature` and `title_llm_max_tokens` (`:69-70`).
- Title length ownership is a closed decision: `plans/done/20261019-215053_plan.md` put the authoritative storage maximum in `scripts/agent/session.py` (`SESSION_TITLE_STORAGE_MAX_CHARS = 32` at `:35`, `SESSION_TITLE_DISPLAY_MAX_CHARS` at `:36`), re-exported the display cap from `scripts/agent/commands/session_title.py:14`, and kept the ellipsis offset `SESSION_TITLE_TRUNCATE_AT = SESSION_TITLE_DISPLAY_MAX_CHARS - 3` at `:18` as a display-layer value. The prompt-input bound was never part of that decision.
- Test state at HEAD (verification correction): `tests/agent/services/test_session_title.py` has 12 tests, all about HTTP failure wrapping, target staleness (`:175-232`), and log safety; `test_generate_success_returns_title` (`:101-118`) passes `"hello world"` and asserts only `result.title` and `ctx.session.set_title.assert_called_once_with("My Session Title", target=None)` at `:118`. No test constructs input longer than 200 chars or asserts the prompt payload, so nothing today pins the `200` value.
- Config decision evidence: `title_llm_max_tokens` is declared at `scripts/agent/config_dataclasses.py:142` (default 20, `:141` `title_llm_temperature` 0.1 default) and bounds the **output** token count with no stated relation to input characters; `scripts/agent/config_dataclasses.py:160` records "no validators per repo convention" for `*_llm_*` additions; `rg docs/` finds no mention of a prompt-input cap, so `200` is not documented as load-bearing.
- Doc state at HEAD (verification correction): `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` has no title-generation description - only the `/session rename` row at `:60`; the title-generation behavior lives in `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:74-82` (the fallback table and its surrounding paragraphs) and one sentence in `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:88`.

## Problem
- The one number in the title pipeline a reader may need to change is unnamed and undocumented, and naming it carelessly would entangle it with the `SESSION_TITLE_` prefix family: a reader cannot tell whether raising it changes stored titles, displayed titles, or only what the LLM sees.
- The prompt's "8 words max" instruction (output brevity) and the input cap are unrelated controls, and nothing records which is the effective bound for what.
- Nothing tests the bound: after any rename the documented number would remain untested unless a pinning assertion is added in the same change.

## Reason for Change
- The `sessrev011` Plan changes the same `generate()` method (making the session target a required service-boundary argument); landing the rename first means exactly one change rewrites the method body.
- Naming is cheapest while the ownership question is fresh: the title module ends with two documented length caps (owned elsewhere) plus one documented input bound (owned here).

## Implementation Intent
- Keep the decided ownership intact and add the missing name: one private module constant beside the prompt it bounds, value unchanged at 200, with a comment stating it caps the text sent to the LLM and does not limit stored or displayed title length.
- Add the missing pin: one async test that feeds an over-bound input and asserts the exact `messages[0].content` payload captured from the mocked `http.post`, built from `_TITLE_PROMPT` and `_TITLE_PROMPT_INPUT_MAX_CHARS` (imported, not re-typed as a literal), plus the short-input pass-through case.
- Record the control in prose where the title flow is documented (`agent_04_01`), not in the slash-command chapter the Issue mis-named.

## Requirements
- `REQ-001`: `scripts/agent/services/session_title.py` defines module-level `_TITLE_PROMPT_INPUT_MAX_CHARS = 200` immediately after `_TITLE_PROMPT` (`:25`), with a short comment stating: it bounds the `first_input` text substituted into the prompt (what the LLM sees), it is independent of `SESSION_TITLE_STORAGE_MAX_CHARS` / `SESSION_TITLE_DISPLAY_MAX_CHARS` / `SESSION_TITLE_TRUNCATE_AT`, and it is a code constant, not configuration.
- `REQ-002`: `generate()` builds the prompt as `_TITLE_PROMPT.format(text=first_input[:_TITLE_PROMPT_INPUT_MAX_CHARS])`; `rg -n "\[:[0-9]+\]" scripts/agent/services/session_title.py` reports no match (the Issue's "no bare numeric slice" AC).
- `REQ-003`: the effective bound stays exactly 200 and title-generation behavior and generated title values are unchanged; the three length constants and `scripts/agent/commands/session_title.py` are byte-identical (Issue Constraints bullet 1).
- `REQ-004`: the bound stays a code constant; `scripts/agent/config_dataclasses.py` is byte-identical and no `llm_title_*`/`title_llm_*` config key is added (verification recommendation; the config alternative is recorded as the owner decision in `Assumptions` and reported, not implemented).
- `REQ-005`: `tests/agent/services/test_session_title.py` gains exactly one async test `test_generate_caps_prompt_input_at_bound` that (a) constructs `long_input = "a" * 500`, runs the mocked-`http.post` pattern already used at `:101-118` (`mock_resp.content` via `orjson.dumps`), and asserts the captured `json` kwarg's `messages[0].content == _TITLE_PROMPT.format(text=long_input[:_TITLE_PROMPT_INPUT_MAX_CHARS])` with the constant imported from `agent.services.session_title` rather than a re-typed slice; (b) asserts the captured payload equals `_TITLE_PROMPT.format(text="hello world")` for the short-input call in the same test; and (c) asserts no other payload field changes (`temperature` / `max_tokens` come from `ctx.cfg.llm`). The 12 existing tests are otherwise byte-identical.
- `REQ-006`: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` gains one sentence in the `### Session Title Generation Fallback Logic` section stating that the prompt input sent to the LLM is capped by a fixed bound owned by the session title service, and that the cap limits only what the model sees, not the stored or displayed title; no numeric value is quoted and no table is added.
- `REQ-007`: the report states the two confirmation results the Issue required: the constant-vs-config confirmation (kept constant, with the `scripts/agent/config_dataclasses.py:142` / `:160` / docs-absence evidence) and the value-intentionality question (`200` treated as an arbitrary historical request-size guard, not tied to `title_llm_max_tokens` semantics - no documentation says otherwise).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/services/session_title.py` | Modify: add `_TITLE_PROMPT_INPUT_MAX_CHARS = 200` beside `_TITLE_PROMPT` with the explanatory comment; use it in the `:60` slice | The module that owns the prompt owns the bound its text is capped to | REQ-001, REQ-002, REQ-003 | `scripts/agent/services/session_title.py:25`, `:52-60`, `:69-70` | `tests/agent/services/test_session_title.py` | Pending |
| `tests/agent/services/test_session_title.py` | Modify: add `test_generate_caps_prompt_input_at_bound` (12 to 13 tests) pinning the prompt payload for over- and under-bound inputs | Verification found no test pins the `200` value today; the rename must land with a test | REQ-005 | `tests/agent/services/test_session_title.py:101-118` (mocked-`http.post` pattern to copy), `:118` | itself | Pending |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify: one sentence in `### Session Title Generation Fallback Logic` recording the prompt-input cap without the numeric value | The Issue's doc instruction pointed at the agent_07 chapter; verification located the title flow here instead | REQ-006 | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:74-82` | `uv run python tools/check_docs_quality.py` | Pending |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/session.py` | `:35-36` hold the two storage/display caps this Plan must not touch; read to confirm the comment wording does not entangle them | REQ-003 |
| `scripts/agent/commands/session_title.py` | `:14`, `:18` hold the re-exported display cap and ellipsis offset; read, not edited (the `sessrev009` Plan already repointed its `SessionTarget` import) | REQ-003, Out-of-Scope |
| `scripts/agent/config_dataclasses.py` | `:141-142` (`title_llm_temperature` / `title_llm_max_tokens`) and `:160` ("no validators per repo convention") are the evidence for the keep-as-constant decision; read, not edited | REQ-004, `Assumptions` |
| `plans/done/20261019-215053_plan.md` | The closed constant-ownership decision the Issue Constraints forbid reopening | REQ-003 |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | `:60` is its only session-title row (`/session rename`); read to confirm verification's finding that it has no title-generation description to correct | REQ-006, Documentation Impact |
| `docs/23_agent/agent_03_01_turn-processing-flow-overview.md` | `:88` mentions the title generation task; read for consistency, not edited | REQ-006 |

## Acceptance Criteria
- AC-1 (REQ-002): `rg -n "\[:[0-9]+\]" scripts/agent/services/session_title.py` reports no match; `rg -n "_TITLE_PROMPT_INPUT_MAX_CHARS" scripts/agent/services/session_title.py` shows the definition and the one use.
- AC-2 (REQ-001, REQ-003): the constant's comment names the prompt as what it bounds and states independence from the three length constants; `git diff -- scripts/agent/session.py scripts/agent/commands/session_title.py scripts/agent/config_dataclasses.py` is empty; the constant's value is 200.
- AC-3 (REQ-005): `uv run pytest tests/agent/services/test_session_title.py -q` collects and passes 13 (12 at HEAD, plus this Plan's one test; re-capture at execution time because the `sessrev013` import repoint lands first); the new test asserts the exact prompt string from the imported constant and fails if the slice bound or the prompt template changes; the 12 existing tests are byte-identical in the diff.
- AC-4 (REQ-006, Documentation Impact): `agent_04_01` names the cap in one sentence without the number; `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` is absent from the diff (finding recorded: nothing there describes title generation); `uv run python tools/check_docs_quality.py` and the docs gates stay green.
- AC-5 (REQ-007): the completion report states both confirmation results with their evidence.
- AC-6 (all): `uv run ruff check scripts/agent` and `uv run ruff format --check` are clean; `uv run pytest tests/agent/services -q` lands at its execution-time baseline + 1; `uv run python tools/run_validation_gates.py --full` reports no failure.

## Tests
- New (only test added): `test_generate_caps_prompt_input_at_bound` in `tests/agent/services/test_session_title.py`, following the mocked-`http.post` / `orjson.dumps` pattern of `test_generate_success_returns_title` (`:101-118`); asserts the captured payload content equals `_TITLE_PROMPT.format(text=long_input[:_TITLE_PROMPT_INPUT_MAX_CHARS])` for a 500-char input and `_TITLE_PROMPT.format(text="hello world")` for the short input.
- Existing suites that must pass unchanged: `tests/agent/services/test_session_title.py` 12 at HEAD (13 after; the staleness trio at `:175`, `:193`, `:215` and the `target=None` pin at `:118` are the behavior locks this Plan must not disturb); `tests/agent/commands/test_agent_cmd_session.py` 84 (the command layer calls `generate()`); `tests/agent/services` 775 at HEAD, +1. Baselines re-captured at execution time after the `sessrev013` and `sessrev009` Plans land.
- Whole suite: `uv run pytest tests/agent -q` at execution-time baseline + 1, then full `uv run pytest`.
- Static: `uv run ruff check scripts/agent`, `uv run mypy scripts/agent` (the constant is a plain `int`; no annotation change elsewhere), AC-1 `rg` gate.

## Documentation Impact
Required, one file. `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` gains one sentence in `### Session Title Generation Fallback Logic` (around `:74-82`) recording that the prompt input sent to the LLM is capped by a fixed service-owned bound, independent of the stored/displayed title length; the numeric value is not quoted (the Issue's "without quoting the numeric value as a deployed default"). The Issue's original pointer to the agent_07 chapter is a factual error recorded by verification - `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` has no title-generation description (`:60` is a `/session rename` row) and stays untouched. No new tables; `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:88` needs no change; generated API indexes are unaffected (the constant is private, so `tools/generate_reference_table.py --check` stays green without regeneration).

## Assumptions
- Owner-confirmed decision (recorded with a recommended proposal, per the batch policy): the bound stays a **code constant**, not an `[llm]` setting. Evidence: no docs treat 200 as load-bearing; `title_llm_max_tokens` (`scripts/agent/config_dataclasses.py:142`, default 20) bounds output tokens with no stated input-character relation; `scripts/agent/config_dataclasses.py:160` records "no validators per repo convention" for `*_llm_*` additions, so a new key would add surface without validation. If the owner later chooses configuration, the field would go in `LLMConfig` (`:141-142` neighborhood) following the `title_llm_*` naming pattern with the existing fail-closed validation style, and this Plan's constant name and comment are written so the value can move with the prompt unchanged - reported, not implemented.
- `200` is treated as an arbitrary historical request-size guard (the Issue's second Needs-confirmation): verification found no documentation tying it to `title_llm_max_tokens` semantics, and no test pinned it; keeping the value byte-identical is the conservative choice either way.
- The private-underscore name `_TITLE_PROMPT_INPUT_MAX_CHARS` deliberately avoids the `SESSION_TITLE_` prefix family so it cannot be confused with the two caps (the Issue's Problem statement); module privacy matches `_TITLE_PROMPT` itself (no consumer outside the module imports it).
- Step 8b overlap judgment (sequencing): `tools/finalize_plan.py --stage post-freeze` is expected to report an overlap with the Frozen `sessrev013` Plan on `tests/agent/services/test_session_title.py` (declared `Depends on` bullet: 013 repoints `:19`, this Plan adds a test function), and with the later `sessrev011` Plan on `scripts/agent/services/session_title.py` and `tests/agent/services/test_session_title.py` - `sessrev011` declares its `Depends on` bullet on this Plan so its `generate()` rewrite lands after this rename.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the configuration owner would prefer the bound as an `[llm]` setting after all | Only the verification-side evidence exists; no owner statement on record | The recommendation and evidence are recorded in `Assumptions` and reported per REQ-007; a later config move is a separate change and this Plan's `REQ-004` forbids doing it speculatively | False |
| UNK-02 | Whether any non-test caller depends on the prompt payload staying under a request-size limit that 200 approximates | No request-size assertion exists in `shared/llm_client.py` or the HTTP layer | Out-of-scope to change; the value is unchanged (`REQ-003`), so no behavior can regress; reported only | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/services/session_title.py` | Modify | Low: one constant, value unchanged | 2 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/services/test_session_title.py` | Modify | Low: one added test | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low: one sentence | 4 | High (100% single author) | not applicable (rsynced) |

## Design

This task is classified as **Path A**. Three target rows, one constant, one test, one sentence; the value, the method behavior, and the closed constant-ownership decision are all frozen; the only judgment calls (code constant vs config, doc chapter) were resolved with evidence during adversarial verification. Path B was rejected: there is no new abstraction, no cross-module move, and no sequencing role beyond the `sessrev011` Plan, which declares its own dependency on this Plan.

**Design decision 1 (code constant, not config).**
- **Decision**: `_TITLE_PROMPT_INPUT_MAX_CHARS = 200` stays in code beside the prompt it bounds.
- **Alternatives considered**: an `[llm]` setting beside `title_llm_temperature` / `title_llm_max_tokens` (the Issue's Unresolved Question 1) - rejected on the evidence in `Assumptions`: undocumented value, output-only sibling settings, and a repo convention that adds no validators for such keys; renaming the value out of the prompt module into `session.py` - rejected because it would join the constant to the storage-cap family the Issue says must not be entangled.
- **Compatibility impact**: none; the constant is module-private and the generated reference table names only public names.

**Design decision 2 (name and placement: `_TITLE_PROMPT_INPUT_MAX_CHARS` beside `_TITLE_PROMPT`).**
- **Decision**: private name with `PROMPT_INPUT` in the middle so the name itself states what is bounded ("prompt input"), placed immediately after `_TITLE_PROMPT`.
- **Alternatives considered**: `SESSION_TITLE_INPUT_MAX_CHARS` - rejected for the prefix-confusion Problem the Issue states; a local variable inside `generate()` - rejected because the Issue asks for a named owner "next to the prompt", and a local is invisible to readers of the prompt.
- **Compatibility impact**: none.

**Design decision 3 (add the pin test in the same Plan as the rename).**
- **Decision**: one new payload-pinning test lands with the rename.
- **Alternatives considered**: rename only, test later - rejected because verification found the value is currently untested, so a rename without a pin leaves the documented bound untested forever; pinning by asserting the literal `200` in the test - rejected because the test imports the constant, so the bound is asserted as a name (retuning the value later is an explicit, visible change to the constant, not a test break).
- **Compatibility impact**: the mocked `http.post` payload assertion couples the test to the request-shape at `:66-72`; the `temperature` / `max_tokens` assertions are included so a later request-shape change fails loudly instead of silently.

**Consumer scan.** `_TITLE_PROMPT` and the slice are used only inside `generate()` (`:60`); no module imports `_TITLE_PROMPT` (`rg -n "_TITLE_PROMPT" scripts/ tests/` matches the service module and this Plan's new test import only). Consumers of `generate()` itself are unchanged in this Plan: `scripts/agent/commands/session_title.py` calls it, and its tests (`tests/agent/commands/test_agent_cmd_session.py`, 84) exercise the command layer, not the prompt payload.

**Predictable fallout check.** `scripts/agent/session.py`, `scripts/agent/commands/session_title.py`, and `scripts/agent/config_dataclasses.py` are named in Reference Files and must stay absent from the diff. `tests/agent/services/test_session_title.py`'s 12 existing tests are byte-identical (`REQ-005`), which protects the staleness trio at `:175`-`:232` and the `target=None` pin at `:118` that `sessrev011` will later move. The docs gate (`tools/check_docs_quality.py`, `tools/run_validation_gates.py`) is the only doc-side check. Baselines recorded at HEAD `e18fd3440`: `test_session_title.py` 12, `tests/agent/services` 775, `tests/agent` 5746; re-captured at execution because `sessrev013` (+1 in `test_agent_session.py`) and `sessrev009` land earlier.

**Architecture analysis.** No import changes at all (the constant is defined and consumed in the same module); no `.importlinter` edge is added or removed, so `PYTHONPATH=scripts uv run lint-imports` is unchanged by construction. Module size: `session_title.py` grows by roughly 300 bytes from the constant plus comment (well under its 32768-byte gate; the exact headroom is printed by `tools/fill_affected_areas.py`).

**Dependency graphing.** Inside the Plan: constant first, test second (the test imports the constant), doc last. Cross-plan: this Plan lands after `sessrev013` (declared `Depends on` bullet on the shared `tests/agent/services/test_session_title.py` row) and before `sessrev011` (its Issue already names this dependency: "land this rename first so only one change rewrites `generate()`"; the `sessrev011` Plan carries the matching `Depends on` bullet). `compute_plan_dependency_order.py` re-derives the batch order after all 13 `sessrev` plans freeze. Verified that no file outside the target rows needs an edit (see the predictable fallout check).

**Historical analysis.** Churn and bus factor come from `tools/fill_affected_areas.py`, recorded in the `Affected areas` table. The constant-ownership decision (`plans/done/20261019-215053_plan.md`) is the earlier half of this finding; the prompt-input bound is the leftover the earlier plan never reached - the Issue's Background states it "was never part of that decision," and `rg docs/` confirms it was never documented either.

**Validation quality baseline.** Nothing today pins the value (verification's correction), which is the validation gap this Plan closes with AC-3; the AC-1 `rg` gate is report-only at execution. `uv run ruff check scripts/agent` is green at HEAD; `tests/agent/services` collects 775 at HEAD.

**Operational dependency inspection.** `deploy/deploy.sh` rsyncs `scripts/` and `docs/`; no service restart beyond the standard deploy cycle, no config key, no migration. The constant is read at call time from the module, not from config, so no running process state is affected.

**Persisted schema check**: N/A. No table, schema version, stored value, or config key changes; the generated title values are byte-identical by `REQ-003` (the bound value is unchanged), so no persisted title differs. No manifest under `registry/manifests/` names the constant.

## Implementation steps
1. **Phase 1: Re-capture baselines and confirm the agent_07_07 no-edit finding**
   - [ ] Re-capture the `## Tests` baselines against the then-current tree (after `sessrev013` and `sessrev009` land) and record them in the first commit message; confirm `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` still has no title-generation sentence (AC-4's no-edit finding).
2. **Phase 2: Add the constant and switch the slice**
   - [ ] Add `_TITLE_PROMPT_INPUT_MAX_CHARS = 200` with its comment beside `_TITLE_PROMPT` and switch the `:60` slice to the constant. Run `uv run pytest tests/agent/services/test_session_title.py -q` (baseline, all pass) and the AC-1 `rg` gate. (REQ-001 to REQ-003)
   - [ ] Target files edited by this commit: `scripts/agent/services/session_title.py`.
3. **Phase 3: Add the prompt-pinning test**
   - [ ] Add `test_generate_caps_prompt_input_at_bound` following the `:101-118` mock pattern. Run the module (baseline + 1) and confirm the 12 existing tests are byte-identical in the diff. (REQ-005)
   - [ ] Target files edited by this commit: `tests/agent/services/test_session_title.py`.
4. **Phase 4: Add the `agent_04_01` sentence**
   - [ ] Add the one sentence to `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`. Run `uv run python tools/check_docs_quality.py`. (REQ-006)
   - [ ] Target files edited by this commit: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`.
5. **Phase 5: Run the gates and report confirmations**
   - [ ] Run the full gate sequence in `## Validation plan`, confirm every suite lands at its step-1 baseline plus exactly one test, confirm `scripts/agent/session.py`, `scripts/agent/commands/session_title.py`, `scripts/agent/config_dataclasses.py`, and `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` are absent from the diff, and report the `REQ-007` confirmation results and `UNK-01` / `UNK-02` residuals. (REQ-004, REQ-007, AC-2, AC-4 to AC-6)

### Release units
**Unit**: constant with its pin test | **Phases**: 1, 2, 3 | **Reason**: the rename and the test that pins it are one finding ("unnamed and untested bound") fixed in one revertable change; neither alone closes the gap.

**Unit**: doc sentence and gates | **Phases**: 4, 5 | **Reason**: the doc sentence describes the state the code commits create; the gate run and confirmation report are the hand-off that unblocks the `sessrev011` Plan.

## Validation plan
| Target | What to Run | Expected Result |
|---|---|---|
| No bare numeric slice | `rg -n "\[:[0-9]+\]" scripts/agent/services/session_title.py` | No match |
| Constant defined once, used once | `rg -n "_TITLE_PROMPT_INPUT_MAX_CHARS" scripts/agent/services/session_title.py` | Definition plus the one `generate()` use |
| Title service module | `uv run pytest tests/agent/services/test_session_title.py -q` | Execution-time baseline + 1 (12 at HEAD, 13 after), all pass |
| Services and command layers | `uv run pytest tests/agent/services -q` then `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q` | Execution-time baselines (775 + 1 and 84 at HEAD), all pass |
| Untouchable constants | `git diff -- scripts/agent/session.py scripts/agent/commands/session_title.py scripts/agent/config_dataclasses.py` | Empty |
| Static gates | `uv run ruff check scripts/agent`, `uv run mypy scripts/agent`, `uv run python tools/check_module_size.py` | All green; `session_title.py` under the 32768 B gate |
| Docs | `uv run python tools/check_docs_quality.py`, `git diff -- docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Gates green; agent_07_07 diff empty |
| Whole batch | `uv run pytest tests/agent -q` then full `uv run pytest`, `uv run python tools/run_validation_gates.py --full` | Execution-time baselines, all green |

## Risks
- **Risk**: the new payload-pinning test couples the suite to the request-shape at `:66-72`, so a future request change (for example `sessrev011` adding a retry) trips it. **Mitigation**: that is the intent of a pin (REQ-005 asserts the exact content only for the prompt text; the `temperature` / `max_tokens` assertions name the coupling); `sessrev011` lands after this Plan and its procedure updates the test deliberately rather than discovering it.
- **Risk**: the owner later wants the bound in configuration and considers this Plan's constant a wasted move. **Mitigation**: `Assumptions` records the recommendation with evidence and the exact shape a config move would take; the constant-plus-comment structure makes that move a single-site edit.
- **Risk**: a test outside the verification sample depends on the old unbounded prompt for some input > 200. **Mitigation**: the bound value is unchanged (`REQ-003`), so no existing behavior can differ; the full-suite run in step 5 proves it.
- **Residual**: `UNK-01` (config owner decision) and `UNK-02` (value intentionality) are reported, not implemented.

## Execution Status
**Status**: Completed

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-capture baselines and confirm the agent_07_07 no-edit finding | Completed | 2026-12-15T20:36:25Z | 2026-12-16 | Baselines 12/775/84 re-captured at 7cff7d7d1; agent_07_07 no-edit finding confirmed (:60 is only the /session rename row) |
| 2 | Add the constant and switch the slice | Completed | 2026-12-15T20:36:25Z | 2026-12-16 | REQ-001 to REQ-003; AC-1, AC-2; commit e134532cb |
| 3 | Add the prompt-pinning test | Completed | 2026-12-15T20:36:25Z | 2026-12-16 | REQ-005; AC-3; commit d28968439 |
| 4 | Add the `agent_04_01` sentence | Completed | 2026-12-15T20:36:25Z | 2026-12-16 | REQ-006; AC-4; commit 637b602be |
| 5 | Run the gates and report confirmations | Completed | 2026-12-15T20:36:25Z | 2026-12-16 | Full gates Pass at base 7cff7d7d1; diff = 3 in-scope files; UNK-01/UNK-02 reported, not implemented |

### Blocker Log
| Date | Blocker | Impact | Resolution / Status |
|---|---|---|---|
| - | None recorded | - | - |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| Follow-up: config move candidate - if the owner overrides the code-constant recommendation (`UNK-01`), the bound moves to the `scripts/agent/config_dataclasses.py` `LLMConfig` `title_llm_*` neighborhood as a new Issue | 5 | Issue candidate | Not created - owner decision | — | — |
| implementations/20261216-053236_01_scripts_agent_services_session_title.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261216-053236_02_tests_agent_services_test_session_title.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261216-053236_03_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-111834_sessrev010_name-title-truncation-caps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-182134
- **Evidence revision**: e18fd344008ca18b8eae989dfe809b1ca66fe823 - the 40-hex HEAD at which the evidence was verified
- **Related target files**: `scripts/agent/services/session_title.py`, `tests/agent/services/test_session_title.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
- **Source verification**: the Issue's `## Adversarial Verification (2026-12-15)` confirmed the literal and the closed constant decision, corrected the test coverage claim (no long-input test exists) and the doc chapter (agent_04_01, not agent_07), and resolved both Needs-confirmation items with the code-constant recommendation and its `scripts/agent/config_dataclasses.py:142`, `:160` evidence

- Finding: the title pipeline's one tunable number - the prompt-input cap - is unnamed, undocumented, untested, and one careless rename away from being confused with the two title-length caps whose ownership was decided in 2024-10 - fixed by naming it beside its prompt, pinning it with a payload test, and recording the cap in the doc that actually describes the title flow.
- Evidence: `scripts/agent/services/session_title.py:25`, `:52-60`, `:66-72`, `scripts/agent/session.py:35-36`, `scripts/agent/commands/session_title.py:14`, `:18`, `scripts/agent/config_dataclasses.py:141-142`, `:160`, `tests/agent/services/test_session_title.py:101-118`, `:118`, `:175-232`, `plans/done/20261019-215053_plan.md`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:74-82`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:60`, `docs/23_agent/agent_03_01_turn-processing-flow-overview.md:88`; collected-count baselines recorded in `## Tests`
- Related done work: `plans/done/20261019-215053_plan.md` (the closed storage/display cap decision this Plan must not reopen); `plans/20261215-180605_sessrev013_build-session-test-schemas.md` (declared predecessor for the shared test-file row).
- Related open issues: the `sessrev011` Plan declares a `Depends on` bullet on this Plan for the shared `scripts/agent/services/session_title.py` and `tests/agent/services/test_session_title.py` rows (the Issue's Dependencies section already names the sequencing).

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes bullets 1-2 | `scripts/agent/services/session_title.py` | 2 | AC-2 | Validation "Constant defined once, used once" | Explicit in issue |
| REQ-002 | Issue Acceptance Criteria bullet 1 | `scripts/agent/services/session_title.py` | 2 | AC-1 | Validation "No bare numeric slice" | Explicit in issue |
| REQ-003 | Issue Constraints bullets 1-2 and Acceptance Criteria bullet 3 | `scripts/agent/services/session_title.py` | 2 | AC-2 | Validation "Untouchable constants" | Explicit in issue |
| REQ-004 | Issue Required Changes bullet 3 and Unresolved Question 1, resolved by verification's recommendation | N/A: decision plus `scripts/agent/config_dataclasses.py` no-edit gate | 2, 5 | AC-2 | Validation "Untouchable constants" | Confirmed by repository evidence |
| REQ-005 | Verification's test-coverage correction (no long-input test exists) | `tests/agent/services/test_session_title.py` | 3 | AC-3 | The new test | Derived from confirmed evidence |
| REQ-006 | Issue Documentation Impact, corrected by verification's doc-chapter finding | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 4 | AC-4 | Docs validation row | Confirmed by repository evidence |
| REQ-007 | Issue AI Implementation Instruction ("Report the confirmation result you used") and Unresolved Questions | N/A: report step | 5 | AC-5 | Completion report | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261216-053236 -->
