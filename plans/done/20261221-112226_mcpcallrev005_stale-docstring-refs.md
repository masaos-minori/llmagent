## Goal
- Replace the two broken citations in `_recorded_call`'s docstring: the line-number reference to `scripts/agent/tool_preparation.py` becomes a symbol reference, and the plan path is corrected to its archived location.

## Priority
Low

## Scope
- **In-Scope**: the two citation fragments in the `_recorded_call` docstring of `scripts/agent/tool_runner.py` (`:136` `:137`); no other text in that docstring.
- **Out-of-Scope**: repo-wide sweeps of in-source line-number citations (only this verified site changes); creating or extending a gate for in-source references (the Issue's explicit constraint — `tools/detect_stale_references.py` stays scoped to open `implementations/*.md` procedures); the adjacent line-number citation in `scripts/agent/tool_preparation.py`'s own `_reject()` docstring (`scripts/agent/tool_runner.py:92-102`), recorded below as an adjacent finding; behavior, tests, and `docs/`.
- **Dependencies**: `rules/tool-gates.md` gate-scope row for `detect_stale_references.py` is the reason nothing catches this class today — a policy reference, not an ordering dependency; no Plan or Issue dependency.

## Background
Verified at current source (Step 2):
- `scripts/agent/tool_runner.py:136` reads (shifted by one line since approval) "(scripts/agent/tool_preparation.py:37)" inside the `_recorded_call` docstring (function begins `:127`, the docstring `:132-155`); `scripts/agent/tool_preparation.py:37` is `from agent.context import AgentContext` inside the `if TYPE_CHECKING:` block (`:36-38`) — not the error-row producer. The Issue's claim is correct as stated (the cited line is a `TYPE_CHECKING` import; the Issue named the `ApprovalGrant` import, which is the adjacent line `:38`).
- The symbol that produces the preparation failure row is `_reject()` (`scripts/agent/tool_preparation.py:197`), returning the `_PrepFailure` alias (`:68`, `tuple[str, str, dict, str, bool, str]`) — the same six-field shape `_recorded_call` returns (`scripts/agent/tool_runner.py:131`). So the symbol-based citation is `scripts/agent/tool_preparation.py::_reject()` with the `_PrepFailure` shape named.
- `scripts/agent/tool_runner.py:137` cites `plans/20261023-004538_plan.md`; `ls plans/` has no such file and the plan lives at `plans/done/20261023-004538_plan.md` (verified). Existing source citations already use the archived form (e.g. `scripts/mcp_servers/git/write_protection_pipeline.py:84`, `scripts/mcp_servers/git/git_models.py:160`), so the corrected path matches convention.
- Gate scope confirmed: no gate inspects in-source citations. `rules/tool-gates.md:32` maps `detect_stale_references.py` to open `implementations/*.md` procedures only; `uv run python tools/check_docstrings.py` reports "no new violations (238 grandfathered in the baseline)" at HEAD, i.e. the current broken citation passes the docstring gate (checked in Step 2). `fix_docstring_paths.py` repairs module-header path lines, not body citations.
- Adjacent finding (out of scope; Step 3a update): the cited range `scripts/agent/tool_runner.py:92-102` now lands on `_commit_intent` (the audit-intent commit added by auditsql004), so the `_reject()` docstring citation at `scripts/agent/tool_preparation.py:201` points at a different function than the one it meant. `scripts/agent/tool_preparation.py`'s `_reject()` docstring itself cites `scripts/agent/tool_runner.py:92-102`, the same rot class. `skills/DESIGN.md:128-132` states the no-line-numbers policy for design documents; the Issue's "conflict with the repository's no-source-line-numbers policy" is an extension of that policy to source docstrings, which the policy text does not cover. This Plan fixes the verified site as the Issue requests and does not claim a policy violation at the source level.
- Path A: 1 target row.

## Problem
The docstring sends a reader to a line that holds an import and to a plan path that no longer exists at the cited location; the line-number form guarantees future rot on every edit of the cited file.

## Reason for Change
Symbol-based references are the repository's citation convention for documents and the practical convention for source references; a stale path is the same failure class the reference-detection tools fight in documents, and this site is verified broken now.

## Implementation Intent
Recorded decisions (recommendations; owner may override — see Unknowns):
- Citation form: name the producer symbol, `scripts/agent/tool_preparation.py::_reject()`, and the shape alias `_PrepFailure`, instead of a line number.
- Plan path: correct to `plans/done/20261023-004538_plan.md`, matching the archived-path form already used in other source docstrings. The alternative — cite the plan by id only (`plan 20261023-004538`) — is recorded in UNK-01; not chosen because the repository's existing in-source citations use the path form and the Issue explicitly asks for the corrected path.
- Docstring text only; no behavior change, no new gate.

## Requirements
- `REQ-001`: `_recorded_call`'s docstring cites the producer by symbol (`_reject()` / `_PrepFailure`) and contains no line-number citation; `rg "tool_preparation.py:37" scripts/agent/tool_runner.py` returns nothing.
- `REQ-002`: the plan citation resolves to an existing file (`plans/done/20261023-004538_plan.md`).
- `REQ-003`: no behavior change — docstring text only, no other docstring rewrite, no new gate created for in-source references.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_runner.py` | Modify: rewrite the two citation fragments in the `_recorded_call` docstring (`:136` `:137`) — symbol-based producer reference and archived plan path | REQ-001; REQ-002; both citations are verified broken at HEAD | REQ-001; REQ-002; REQ-003 | `scripts/agent/tool_runner.py:136` `:137`; producer symbol `scripts/agent/tool_preparation.py:197` `_reject()` and alias `:68` `_PrepFailure`; `TYPE_CHECKING` block `:36-38`; archived plan `plans/done/20261023-004538_plan.md` (checked in Step 2) | none (docstring-only; the Issue's Testing Expectations are `None`) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_preparation.py` | Confirms the producer symbol and shape to cite (`_reject()` `:197`, `_PrepFailure` `:68`); its own line-number citation (`_reject()` docstring, `scripts/agent/tool_runner.py:92-102`) is out of scope | REQ-001; Out-of-Scope adjacent finding |
| `rules/tool-gates.md` | Gate-scope row `:32` showing in-source citations are not gated (the Issue's Dependency) | REQ-003 |
| `skills/DESIGN.md` | The no-source-line-numbers policy statement (`:128-132`) and its design-document scope, which the Issue extends | REQ-001; Background |

## Acceptance Criteria
- AC-1 (REQ-001): `rg "tool_preparation.py:37" scripts/agent/tool_runner.py` returns nothing; the docstring names `_reject()` (or `_PrepFailure`) as the producer.
- AC-2 (REQ-002): the plan path in the docstring resolves to an existing file.
- AC-3 (REQ-003): `uv run python tools/check_docstrings.py` reports no new violation and `uv run ruff check scripts/` is clean; no source behavior or test change, and no gate file is added.

## Tests
- None (the Issue's Testing Expectations: docstring-only). No test pins the docstring wording.
- Static gates for the changed file: ruff and `check_docstrings.py`.
- diff-cover: a `scripts/` Python file changes, so the gate runs per `rules/toolchain.md` section 7. The two changed lines are a function docstring, executed when `_recorded_call` runs, which `tests/agent/test_tool_runner.py` already exercises, so the changed lines are expected to stay covered; the plan does not add a test.

## Documentation Impact
None (in-source docstring). No `docs/` page states this citation, and no test pins the wording.

## Assumptions
- The plan path keeps the path form (recorded decision, UNK-01); it will rot again if the plan is reopened and moved out of `plans/done/`, which is the reason the id-only alternative exists.
- The Issue's policy claim is treated as a convention extension rather than a gate violation, because `skills/DESIGN.md` scopes the no-line-numbers rule to design documents (verified in Step 2).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the plan citation keeps a path (`plans/done/...`) or becomes an id-only citation that cannot rot | No recorded preference; both forms exist in current source docstrings | Owner decision. Recommended: correct path form (this Plan's choice) because the Issue asks for the corrected path and existing source citations use paths; override: id-only citation, which survives future moves but breaks the existing citation style | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_runner.py` | Modify | Low: docstring text only, no behavior change | 7 | High (95% single author) | not applicable (rsynced) |

## Design
- Path A direct verification (1 row): text-only change inside one function docstring; no symbol, signature, import, or behavior change; no new module and no import-layer contract change (`lint-imports` reports 10 contracts KEPT at HEAD).
- Consumer scan (`rg`, Step 2): the citation text has no programmatic consumer — `check_docstrings.py` and `detect_stale_references.py` do not read body citations, and no test asserts the docstring content. No symbol renamed or removed.
- Predictable fallout: none beyond the two lines. The adjacent line-number citation in `scripts/agent/tool_preparation.py` is deliberately left unchanged (Out-of-Scope), so the plan does not create a partial-sweep expectation.
- Post-freeze overlap judgment (Step 8b): `scripts/agent/tool_runner.py` is also targeted by plans `20261221-110131` (Mcpcallrev002, tool-result log emitter), `20261221-111017` (Mcpcallrev003, discarded DAG ordering), and `20261221-111717` (Mcpcallrev004, derived guard stop reason) — **compatible** with all three. This Plan changes only `_recorded_call`'s docstring text, none of those Plans change `_recorded_call`, and the producer symbol cited here (`_reject()`) is untouched by all of them. No ordering dependency; any implementation order leaves the citation accurate.

## Implementation steps
1. **Phase 1: Citation fix**
   - [ ] Rewrite the two citation fragments in the `_recorded_call` docstring (REQ-001; REQ-002; `scripts/agent/tool_runner.py`).
2. **Phase 2: Deployment & Verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); then run the fast validation gates for the changed file (ruff, `check_docstrings.py`), including the diff-cover run described in Tests (REQ-003; `scripts/agent/tool_runner.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/tool_runner.py` | Static check + citation check | `uv run python tools/run_validation_gates.py` | ruff clean; `uv run python tools/check_docstrings.py` reports no new violation; `rg "tool_preparation.py:37"` empty; the cited plan path exists; diff-cover reaches `--fail-under=90` on the changed docstring lines |

## Risks
- **Risk**: the corrected plan path is itself a moving target — a reopened plan leaves `plans/done/` and the citation breaks again → **Mitigation**: recorded in Assumptions and UNK-01; the id-only form is the durable alternative if the owner prioritizes longevity over the existing citation style.
- **Risk**: naming `_reject()` in the docstring could be read as a new coupling to a private symbol that may be renamed → **Mitigation**: `_reject()` is the documented producer in the same package and the citation is prose, not code; no import or reference is created.
- **Risk**: docstring-only changes can look exempt from coverage while the toolchain still runs diff-cover → **Mitigation**: Tests section states the gate runs and why the changed lines are expected covered; if the gate reports the lines uncovered, that is reported rather than suppressed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Docstring citation rewrite (symbol + archived plan path) | Completed | — | 20261222-215801 |  |
| 2 | Deploy hand-off and fast gates | Completed | — | 20261222-215801 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-171934_1_scripts_agent_tool_runner.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-025653_mcpcallrev005_stale-docstring-refs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-112226
- **Evidence revision**: c41e54eacbf2affc772215d858f745ac8da3ed32
- **Related target files**: `scripts/agent/tool_runner.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; broken line verified at `scripts/agent/tool_runner.py:136` against `scripts/agent/tool_preparation.py:36-38`; producer symbol verified at `scripts/agent/tool_preparation.py:197` `:68` | `scripts/agent/tool_runner.py` | Phase 1 | AC-1 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes; broken path verified at `scripts/agent/tool_runner.py:136`, archived file verified at `plans/done/20261023-004538_plan.md` | `scripts/agent/tool_runner.py` | Phase 1 | AC-2 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-003 | Constraints (docstring text only, no new gate); gate scope verified at `rules/tool-gates.md:32` and the live `check_docstrings.py` result | `scripts/agent/tool_runner.py` | Phase 1, Phase 2 | AC-3 | Validation plan row 1 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-171934 -->
