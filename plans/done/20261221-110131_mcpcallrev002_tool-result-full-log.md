## Goal
- Make the tool-result log emitter safe before any logger destination is attached: replace the unbounded unmasked full-text INFO line with a capped, masked line, unify the two 500-char literals into one shared constant, update the pinned test and the one docs sentence that describes today's pass-through posture.

## Priority
Medium

## Scope
- **In-Scope**: `_emit_tool_result` in `scripts/agent/tool_runner.py`; the `[:500]` literal in `scripts/agent/tool_result_audit.py::record_transport_failure`; the single length constant shared by both; the `TestLongResultDisplay` pin rewrite in `tests/agent/test_tool_runner.py`; the tool-result pass-through sentence group (pass-through, residual gap, and the "why not regex-masked" rationale) in `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`.
- **Out-of-Scope**: the `Logger`-vs-`getLogger` port decision itself (startuprev003); secrets-masker pattern policy; audit-store record content semantics (governed by the audit append protocol — only the literal source changes, the recorded value stays 500); CLI display behavior; attaching redaction filters process-wide.
- **Dependencies**: the startuprev003 logger-port decision (see `Depends on` bullet) — the emitter must be safe under either outcome of that decision, which is why the route here is destination-agnostic. No ordering dependency on the decision landing first; the reverse ordering matters: no destination must be attached to an uncapped emitter, and this plan closes the uncapped state first.
  - **Depends on**: `issues/done/20261220-235029_startuprev003_agent-log-port-decision.md` | all | the decision that would attach a destination; it is archived without a recorded decision in `docs/` or `rules/` (Step 2), so its outcome remains open and this Plan's route must hold under both outcomes.

## Background
Verified at current source (Step 2):
- `scripts/agent/tool_runner.py:498-505` (shifted): `if len(text) > _TOOL_RESULT_MAX_CHARS:` logs `logger.info("Tool result %s (full): %s", name, text)` with the full text and emits only the `n_lines / len(text) chars (truncated)` summary to the display. `_TOOL_RESULT_MAX_CHARS = 500` at `:78` (checked in Step 2).
- Masking exists only on the args side: `agent.secrets_masker.mask_secrets` (`scripts/agent/secrets_masker.py:50`) is used in `scripts/agent/tool_output.py:49` `:55` (approval preview, denial text). `attach_redaction_filter` call sites exist only in `scripts/shared/tool_transport_invoker.py:43` and `scripts/shared/http_transport.py:22` — none under `scripts/agent/` (checked in Step 2).
- Runtime posture: the agent process installs no root handler, so a plain `logging.getLogger` line reaches only `lastResort` at WARNING; `scripts/shared/logger.py` sets the `Logger` route to INFO (`:218`) and the fallback to WARNING (`:31`). Today the INFO line reaches no destination — the exposure is latent, gated on the startuprev003 decision. The Issue's handler-inventory claim matches this recorded split (checked in Step 2; per the archived startuprev003 issue, which verified the same split).
- `scripts/agent/tool_result_audit.py:154`: `error_msg=result.output[:500]` in `record_transport_failure` — the second 500 literal (checked in Step 2).
- Pins: `tests/agent/test_tool_runner.py` `TestLongResultDisplay` `:2305-2333` asserts the full-text INFO line via `caplog` (`"Tool result read_text_file (full): " in r.message` at `:2323`) and the display summary; `test_short_result_is_emitted_verbatim` `:2326-2331`. No other test asserts tool-result log content; `tests/shared/test_logger.py` and `tests/integration/test_production_security_regression.py` touch the filter/format itself, not the tool-result body path (checked in Step 2).
- Docs: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:75-77` states the tool-result pass-through posture — "full-text tool results ... flow through the same filter unchanged", "The filter never regex-masks the result body itself", and the residual-gap sentence about unregistered secrets in result bodies written to the log unmasked. These sentences describe the current emitter and must reflect the capped/masked posture after the change; no test pins the wording (checked in Step 2).
- Adversarial corrections at Step 3a (this pass): (1) line citations had shifted (emitter `tool_runner.py:498-505`, constant `:78`, audit literal `tool_result_audit.py:154`, import edge `:48`, consumer `llm_turn_runner.py:36`, docs sentences `:75-77`); (2) slicing before masking is unsafe for the JWT rule, so the route is mask first, then cap; (3) the page's bullet "Why tool results are not regex-masked" (`:77`) also becomes false and is in scope of REQ-004; (4) a third `[:500]` literal now exists at `scripts/agent/http_lifecycle_health_checker.py:202`, but it caps masked stderr, not a tool-result length, so REQ-002 does not cover it.
- Adversarial corrections to the Issue: startuprev003 is `issues/done/` (archived), not open. Its decision content is not recorded in `docs/40_shared/`, `docs/10_adr/`, or `rules/`; it is pending in the Frozen plan `20261221-085436` (Startuprev003, agent logging-port decision), which is the file-overlap finding reported at post-freeze and judged compatible (see Assumptions). The decision itself remains unexecuted, so the route choice here stays an owner decision (UNK-01, non-blocking) and must hold under either outcome. The Issue's Documentation Impact "if ... describes log content expectations" is satisfied: the three sentences at `:75-77` exist, so the docs row becomes a target (4 files total → Path B per Routing).

## Problem
Tool results are the widest uncontrolled content surface in the agent. The log path has neither the display cap nor the masking the sibling surfaces apply; when the port decision lands, an uncapped unmasked emitter becomes a bulk leak of tool-read data plus unbounded log growth. Two independent 500 literals drift independently.

## Reason for Change
Every sibling surface already caps or masks this content; the log path is the remaining hole, and the repository already ruled this exact leak unacceptable once (the memlogleak001 rationale names tool result content explicitly, `issues/done/20261031-180407_memlogleak001_memory-persist-logs-messages.md:7`).

## Implementation Intent
Recorded decisions (recommendations; owner may override — see Unknowns):
- Route: capped, masked line at INFO — `mask_secrets(text)[:TOOL_RESULT_MAX_CHARS]` (mask first, then cap) plus the existing counts summary — chosen because it holds under either startuprev003 outcome without depending on a debug-off posture. The DEBUG alternative is recorded in UNK-01; today the effective posture is debug-off at the only reachable destination (`lastResort` at WARNING, `Logger` at INFO), but that posture is itself a consequence of the undecided port.
- Length source: one shared constant `TOOL_RESULT_MAX_CHARS` defined in `scripts/agent/tool_result_audit.py` and imported by `scripts/agent/tool_runner.py` through the existing `tool_runner → tool_result_audit` edge (the reverse import would create a cycle; `shared.tool_constants.py` is MCP-tool-name reference data and is not a fitting home). Value stays 500, so no behavior change beyond the masking; the audit literal at `:148` and the emitter check share the constant.
- The pinned `TestLongResultDisplay` full-text assertion is rewritten to assert the capped masked line through a capturing handler (secret-shaped text in the result), keeping the display-summary pin.
- Land before any destination is attached (the Issue's sequencing requirement); no destination attachment is planned here.

## Requirements
- `REQ-001`: No unbounded, unmasked tool-result text reaches any logger level that can ship to a destination: the emitted line is masked via `mask_secrets` over the whole text and then capped by the shared constant (mask first: a pattern such as the JWT rule needs the complete token, so slicing first would let a token straddling the cap escape the mask).
- `REQ-002`: One shared/capped length constant replaces both 500 literals; `rg` finds no remaining `[:500]`-style duplicate literal for tool-result lengths.
- `REQ-003`: A test asserts the logged line is capped and masked using a capturing handler; the display-summary behavior pins stay.
- `REQ-004`: The `shared_03_01` tool-result sentences (pass-through, residual gap, and the "Why tool results are not regex-masked" bullet, which becomes false because the log copy is masked independently of the LLM copy) state the capped/masked posture; the residual-gap sentence keeps the shapes the emitter cannot mask (unregistered, unpatterned secrets beyond the cap); `check_docs_consistency.py --domain agent` stays clean.
- `REQ-005`: CLI display behavior unchanged; no redaction filter is attached process-wide as a workaround; the audit record shape (500-char `error_msg`) is unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_result_audit.py` | Modify: define the single shared length constant (value 500) and use it in `record_transport_failure` instead of the `[:500]` literal | REQ-002; the literal duplicates the emitter constant | REQ-002; REQ-005 | `scripts/agent/tool_result_audit.py:154` `record_transport_failure`; existing import edge from `tool_runner.py:48` makes this the cycle-safe constant home (checked in Step 2) | none (`record_transport_failure` has no test references; coverage gap recorded in Design) | Verified |
| `scripts/agent/tool_runner.py` | Modify: `_emit_tool_result` logs `mask_secrets(text[:constant])` plus the counts summary at INFO instead of the raw full text, reading the shared constant | REQ-001; the emitter is the uncapped unmasked hole | REQ-001; REQ-005 | `scripts/agent/tool_runner.py:78` `:498-505`; masking authority `scripts/agent/secrets_masker.py:50` (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `tests/agent/test_tool_runner.py` | Modify: rewrite the `TestLongResultDisplay` full-text pin to assert the capped masked line through a capturing handler; keep the display-summary and short-result pins | REQ-003; the current pin `:2323` asserts the raw full-text line that is being removed | REQ-003 | `tests/agent/test_tool_runner.py:2305-2331` (checked in Step 2) | itself | Verified |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify: the tool-result pass-through and residual-gap sentences reflect the capped/masked emitter posture | REQ-004; the sentences currently describe the uncapped pass-through as the contract | REQ-004 | `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:75-77` (checked in Step 2) | `check_docs_consistency.py --domain agent` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/secrets_masker.py` | Masking authority and pattern scope; `mask_secrets` at `:50`; its pattern set cannot mask unpatterned secrets, which the docs sentence keeps | REQ-001; REQ-004 |
| `scripts/shared/logger.py` | The port the emitter must be safe under (`attach_redaction_filter` at `:86`, levels at `:31` `:218`); not modified | REQ-001; UNK-01 |
| `scripts/agent/tool_output.py` | The args-side masking precedent (`:49` `:55`) and the unchanged display path | REQ-005 |
| `tests/agent/test_tool_result_audit.py` | Does not exist (checked in Step 2) — `record_transport_failure` has no test references anywhere in `tests/`; recorded as a coverage gap, the constant-only change is verified by the fast gates | REQ-005; Design |
| `tests/shared/test_logger.py` | Filter-format pins; confirms no test pins tool-result body pass-through, so no test outside the target rows breaks | REQ-003 |
| `issues/done/20261220-235029_startuprev003_agent-log-port-decision.md` | The archived decision issue; its unresolved questions are why the route must be destination-agnostic | REQ-001; UNK-01 |

## Acceptance Criteria
- AC-1 (REQ-001): With a capturing handler attached, the emitted tool-result log line contains the masked form of a secret-shaped result text and is capped at the shared constant; no raw full text appears at any level that ships.
- AC-2 (REQ-002): `rg` over `scripts/` finds no `[:500]`-style tool-result literal; both call sites read the shared constant.
- AC-3 (REQ-003): `tests/agent/test_tool_runner.py` passes with the rewritten assertion; display pins stay green.
- AC-4 (REQ-004): `shared_03_01` states the capped/masked posture and keeps the residual-gap statement accurate; `check_docs_consistency.py --domain agent` clean.
- AC-5 (REQ-005): `tests/agent/test_tool_result_audit.py` passes unchanged; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding.

## Tests
- REQ-003: targeted pytest on `tests/agent/test_tool_runner.py` with a capturing handler (rewritten `TestLongResultDisplay`). No full-suite run. `record_transport_failure` has no existing test pin (coverage gap, checked in Step 2); no new test is added here because the audit change is constant-only and the Issue's test requirement targets the emitter.
- REQ-004: `uv run python tools/check_docs_consistency.py --domain agent` plus the fast validation gates for the changed files.
- REQ-002/REQ-006 diff-cover: two `scripts/` target rows change, so the implementation diff must reach `--fail-under=90` per `rules/toolchain.md` section 7; the masked-line test is the covering test for the changed `scripts/` lines.

## Documentation Impact
Required: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` sentences `:75-77` (per `docs/00_index.md` task-scope mapping, shared-infra logging section). No new page. The change is state-level, not policy-level: the masking pattern scope is referenced by naming `agent.secrets_masker` and not restated (the page has no other description of it; the earlier `:100` pointer does not exist).

## Assumptions
- Post-freeze overlap judgment (Step 8b): the docs target file is also targeted by the Frozen plan `20261221-085436` (Startuprev003, agent logging-port decision) — **compatible**. That plan adds a decision-record subsection to section 3 and does not rewrite the tool-result pass-through sentences at `:75-77`; its recorded outcome (no root handler added, `getLogger` records reach only stderr at WARNING+) does not contradict this Plan's capped/masked emitter, which is destination-agnostic. No ordering dependency between the two is required; whichever lands first, the sentences stay consistent because this Plan changes only content posture, not the port.
- Post-freeze overlap judgment (Step 8b, second finding in the same run): `scripts/agent/tool_runner.py` and `tests/agent/test_tool_runner.py` are also targeted by plans `20261221-111017` (Mcpcallrev003, discarded DAG ordering), `20261221-111717` (Mcpcallrev004, derived guard stop reason), and `20261221-112226` (Mcpcallrev005, stale docstring citations) — **compatible** with all three. Mcpcallrev003 removes `_execute_with_dag`'s sort and return value plus its helper accumulations and rewrites the reader test sites; Mcpcallrev004 reads guard activation at the two trip breaks and changes the `finish()` label; Mcpcallrev005 changes only `_recorded_call`'s docstring citation text. None touches `_emit_tool_result`, the shared length constant, `TestLongResultDisplay`, or the audit slice. No shared symbol or shared test, no contradiction.
- The chosen route is INFO capped+masked rather than DEBUG full-text, per the recommendation; the debug-off posture statement is recorded in Implementation Intent, and it is the reason the DEBUG route is not chosen as default (it would depend on the undecided port).
- The shared constant keeps value 500 so no behavior changes beyond masking; making it config-driven is the alternative recorded in UNK-02 — not chosen because it would require a config field, validator, and registry entry beyond the Issue's target scope.
- `test_short_result_is_emitted_verbatim` stays: short results are not logged at all today and the display path is unchanged.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Route choice: capped masked line at INFO vs full text at DEBUG (`Needs confirmation`, tied to the startuprev003 level posture, which remains unrecorded) | No recorded decision in `docs/` or `rules/`; startuprev003 archived without a Plan | Owner decision. Recommended: capped+masked at INFO, because it is safe under both port outcomes and does not depend on the debug-off posture. Override: DEBUG route, valid only if the recorded posture keeps debug off by default | False |
| UNK-02 | Whether the unified length value stays a shared constant (500) or becomes config-driven like the LLM-facing limits | No recorded preference | Owner decision. Recommended: single shared constant (this Plan's choice); config-driven requires a new field + validator + registry entry, outside the Issue's stated scope | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_result_audit.py` | Modify | Low: constant definition plus one slice site; audit record value unchanged | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | Medium: the emitter is the only unmasked content path; its single importer is unaffected | 7 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_runner.py` | Modify | Low: one test class rewritten | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Modify | Low: three sentences in the logging section | 2 | High (100% single author) | not applicable (rsynced) |

## Design
- Architecture (Step 3 Path B, 4 targets): one new public constant in `agent.tool_result_audit`, read through the existing `agent.tool_runner → agent.tool_result_audit` edge (`tool_runner.py:48`); one new import edge `agent.tool_runner → agent.secrets_masker`, same package and already exercised by `agent.tool_output → agent.secrets_masker` (`tool_output.py:13`), so no import-layer contract change; `lint-imports` verified KEPT (10 contracts) at HEAD with these modules (checked in Step 2). The reverse constant placement (`tool_result_audit` importing `tool_runner`) would create a cycle — rejected.
- Consumer scan (Step 3, `rg`): `_TOOL_RESULT_MAX_CHARS` has exactly one consumer (`tool_runner.py:500`, a target row); `record_transport_failure` callers are inside the audit bridge path, behavior unchanged; `mask_secrets` consumers (`tool_output.py`) unaffected; no symbol renamed or removed, so no external consumer changes. `from agent.tool_runner import` finds one consumer (`scripts/agent/llm_turn_runner.py:36`), unaffected because the public function signature is unchanged.
- Predictable fallout: no test pins the `shared_03_01` wording (`rg` over `tests/` in Step 2); `check_docs_consistency.py --domain agent` stays green; the `TestLongResultDisplay` rewrite is the only test change. No baseline rows (docstrings/diff-cover) change.
- Historical analysis (30-day churn, from `tools/fill_affected_areas.py`).
- Operational dependency inspection: no MCP server, DB, port, or package change; not applicable. Persisted-schema check: not applicable (no DDL; audit record values unchanged). No `config/` change, so `deploy.sh` impact is the normal `scripts/` rsync.

## Implementation steps
1. **Phase 1: Shared constant**
   - [ ] Define the shared 500-char constant in `scripts/agent/tool_result_audit.py` and replace the `record_transport_failure` literal with it (REQ-002; `scripts/agent/tool_result_audit.py`).
2. **Phase 2: Emitter**
   - [ ] Rewrite `_emit_tool_result` to log the masked capped line plus the counts summary at INFO, reading the shared constant and `mask_secrets` (REQ-001; `scripts/agent/tool_runner.py`).
3. **Phase 3: Tests**
   - [ ] Rewrite `TestLongResultDisplay` to assert the capped masked line through a capturing handler with a secret-shaped result; keep the display pins (REQ-003; `tests/agent/test_tool_runner.py`).
4. **Phase 4: Documentation**
   - [ ] Update the tool-result pass-through and residual-gap sentences to the capped/masked posture (REQ-004; `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`).
5. **Phase 5: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the targeted pytest set in Tests and the fast validation gates for the changed files, including the mypy form named by AC-5 (REQ-003; REQ-004; REQ-005; all target files).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/tool_runner.py` | Unit (capturing handler on `agent.tool_runner`) | `uv run pytest tests/agent/test_tool_runner.py` | Rewritten pin asserts masked capped line; display pins stay green |
| `scripts/agent/tool_result_audit.py` | Unit (self) | `uv run pytest tests/agent/test_tool_result_audit.py` | Audit `error_msg` shape unchanged; constant-only change |
| `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md` | Static check | `uv run python tools/check_docs_consistency.py --domain agent` | Clean with the updated sentences |
| All changed files | Static checks | `uv run python tools/run_validation_gates.py` | ruff clean; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` reports no new finding; diff-cover reaches `--fail-under=90` on changed `scripts/` lines |

## Risks
- **Risk**: `mask_secrets` only masks pattern-shaped secrets, so an unpatterned unregistered secret inside a capped excerpt still ships to a destination → **Mitigation**: the docs sentence keeps this residual gap explicitly; the cap bounds the leak size; the plan does not claim full content redaction.
- **Risk**: the startuprev003 decision later lands with a debug-on destination, changing the posture the DEBUG route relied on → **Mitigation**: the chosen INFO capped+masked route is posture-independent; AC-1 tests with an attached handler regardless of level, so a future destination cannot resurrect the uncapped shape.
- **Risk**: the pinned `TestLongResultDisplay` rewrite could silently weaken coverage of the display path by merging display and log assertions → **Mitigation**: the display-summary assertion (`mock_emit`) is kept as a separate pin; only the log-line assertion is replaced.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Shared constant in tool_result_audit | Completed | — | 20261222-195732 |  |
| 2 | Emitter rewrite (capped masked INFO) | Completed | — | 20261222-195732 |  |
| 3 | Test pin rewrite | Completed | — | 20261222-195732 |  |
| 4 | Docs sentence update | Completed | — | 20261222-195732 |  |
| 5 | Deploy hand-off and targeted verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-171256_1_scripts_agent_tool_result_audit.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261222-171256_2_scripts_agent_tool_runner.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261222-171256_4_docs_40_shared_shared_03_01_runtime_and_execution-config-and-logging.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-025650_mcpcallrev002_tool-result-full-log.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-110131
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `scripts/agent/tool_result_audit.py`, `scripts/agent/tool_runner.py`, `tests/agent/test_tool_runner.py`, `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; emitter verified at `scripts/agent/tool_runner.py:498-505` (shifted), masking authority `scripts/agent/secrets_masker.py:50`, posture verified via `scripts/shared/logger.py:31` `:218` and the archived startuprev003 split | `scripts/agent/tool_runner.py` | Phase 2 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes; literals verified at `scripts/agent/tool_runner.py:77` and `scripts/agent/tool_result_audit.py:154`; single consumer verified in Step 3 | `scripts/agent/tool_result_audit.py` | Phase 1 | AC-2 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-003 | Required Changes + Testing Expectations; pin verified at `tests/agent/test_tool_runner.py:2305-2331` | `tests/agent/test_tool_runner.py` | Phase 3 | AC-3 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-004 | Documentation Impact; sentences verified at `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md:75-77`, no wording pins found | that docs row | Phase 4 | AC-4 | Validation plan row 3 | Confirmed by repository evidence |
| REQ-005 | Constraints | all `scripts/` target rows | Phase 1, Phase 2 | AC-5 | Validation plan row 4 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-171256 -->
