# Remove the shared-helper claim from the mixin base that provides no helpers

## Goal
- Correct the two claims in `scripts/agent/commands/mixin_base.py` to what the module actually provides (annotations only, no helpers), state the single-declaration rule for the classes that inherit the base, and record its `ADR-019` status with the scan count, without proposing a merge.

## Priority
Medium

## Scope
- **In-Scope**: the class docstring correction (remove the shared-helper claim), the module docstring correction (annotation rule stated for the classes that inherit the base, written in a way that states the exception), the recorded `ADR-019` status with the scan count at the landing commit.
- **Out-of-Scope**: the `TokenDisplay` dependency decision tracked in the `cmdrev004` finding of this batch; any merge of `mixin_base.py` or of the mixins that inherit it; the output-port contract in `scripts/agent/output_port.py`; adding a helper, changing an annotation, or changing an inheritance.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) for the candidate rule and the exemptions; the `cmdrev004` Plan in this batch, which decides whether the annotation rule holds for every mixin.
  - **Depends on**: the `cmdrev004` Plan in this batch, phase all, because the docstring wording must be written after that decision or in a way that states the exception; this Plan takes the stated-exception wording so it does not have to wait for the decision.

## Background
`scripts/agent/commands/mixin_base.py`:3-6 states that the module is the common type-annotation base for all `CommandRegistry` mixin classes and that "Each mixin inherits MixinBase so that the _ctx: AgentContext annotation is declared exactly once rather than repeated in every mixin body". The class docstring (`:20-25`) adds "Provides shared helpers used across multiple mixins" (`:24`). `MixinBase` has no methods: the class body is `_ctx: AgentContext` and `_out: OutputPort = CliOutputPort()` (`:27-28`). Seven production modules inherit it (fan-in 7 at scan revision `bc8a762239439419ca6c23223b2be89f70a8d9d6`): `cmd_debug.py`, `cmd_config_display.py`, `cmd_context.py`, `cmd_session.py`, `cmd_config_stats.py`, `cmd_mcp.py`, `cmd_tooling.py`. `TokenDisplay` is the composed class that does not inherit it (the `cmdrev004` finding). The module is 823 B with fan-in 7, so it is outside the `ADR-019` candidate rule and the base must not be merged into any mixin. The generated reference row (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:51`) states only the annotation-base responsibility, which matches the code; the extra claim is in the source docstring. `registry/manifests/agent_api.yaml:104-107` records the class by file path.

## Problem
The docstring describes a responsibility the module does not have. A reader who expects shared behavior from the base looks for it and finds none, and the single-declaration rule the same docstring states is the rule the module itself cannot enforce for a class that does not inherit it. The helper claim reads as active behavior with no implementation.

## Reason for Change
The annotation rule is the module's actual contract. Keeping a helper claim makes the module's ownership ambiguous, and it is the kind of statement that survives after the code it described is removed. Correcting it keeps the base's contract equal to what the base provides, which also makes the composition exception readable as an exception rather than as compliance.

## Implementation Intent
Change the class docstring to the annotations the base declares and the module docstring to the single-declaration rule stated for the classes that inherit the base. Do not add a helper: the choice is to remove the claim, not to implement it. Do not move the module, which stays outside the candidate rule at the current count. Record the `ADR-019` status with the scan count at the landing commit.

## Requirements
- `REQ-001`: Remove the shared-helper claim from the class docstring; the class docstring states only what the class declares (`_ctx` declared once so mixin subclasses satisfy the type checker without repeating it).
- `REQ-002`: State the single-declaration rule for the classes that inherit the base, not for every mixin; the wording states the exception (the composed `TokenDisplay` does not inherit) so it remains true regardless of the `cmdrev004` decision.
- `REQ-003`: Record the `ADR-019` status of `scripts/agent/commands/mixin_base.py` — outside the candidate rule at fan-in 7 at scan revision `bc8a762239439419ca6c23223b2be89f70a8d9d6`, base not mergeable into any mixin — in the ADR's Implementation References, and note fan-in 8 as the consequence of the `cmdrev004` recommended branch, not as the landing count.
- `REQ-004`: Change no behavior: add no helper, change no annotation, change no inheritance; the `CliOutputPort()` default and its override by `CommandRegistry.__init__` do not change; `uv run pytest tests/agent/commands/` stays green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/mixin_base.py` | Modify the module docstring (`:3-6`) and the class docstring (`:20-25`) to state current behavior only | Both state responsibilities the module does not carry: helper claim at `:24`, "all mixin classes" / "Each mixin inherits" at `:3,5` | REQ-001, REQ-002; AC-001, AC-002 | `scripts/agent/commands/mixin_base.py`: helper claim `:24` (`Provides shared helpers used across multiple mixins`), body annotations `:27-28` (checked in Step 2); no test pins either docstring (no docstring match under `tests/`, checked in Step 3) | `tests/agent/commands/test_command_blocking_offload.py` (mentions the base in a comment at `:74` only, not a pin); commands suite stays green | Verified |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify the Implementation References section to add the `ADR-019` status record for `agent/commands/mixin_base.py` with its scan count | The ADR inventory must carry the current graph reading, which is how the ADR already treats its counts | REQ-003; AC-003 | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`: candidate rule `:73-76` (checked in Step 3); mixin_base has no candidate row because it is outside the rule | `tests/`: no test cites this ADR by content (no `ADR-019` match under `tests/`, checked in Step 3); ADR structure gates apply | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/token_display.py` | The composition exception referenced by the corrected wording; read only | REQ-002 |
| `scripts/agent/commands/registry.py` | `CommandRegistry.__init__` overrides the output port; the unchanged contract that the docstring must not contradict | REQ-004 |
| `registry/manifests/agent_api.yaml` | Manifest rows `:104-107` record the class by file path; must stay consistent, regenerated not hand-edited | REQ-001, REQ-002 |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Generated reference row `:51` states only the annotation-base responsibility, which matches the code; re-checked, not edited | REQ-001, REQ-002 |

## Acceptance Criteria
- `AC-001`: No claim in the module names behavior the module does not provide (REQ-001).
- `AC-002`: The annotation rule matches the classes that inherit the base, including the one that does not (REQ-002).
- `AC-003`: The `ADR-019` status recorded for this module matches the scan count at the commit the change lands in (REQ-003).
- `AC-004`: No source behavior changes and `uv run pytest tests/agent/commands/` stays green (REQ-004).

## Tests
- No behavior test: the change is a docstring correction with no observable behavior (REQ-001, REQ-002).
- Documentation consistency check for the commands domain (`tools/check_docs_consistency.py`) and the reference-table gate (`uv run python tools/generate_reference_table.py --check`) (REQ-001, REQ-002).
- `uv run pytest tests/agent/commands/` stays green; no new lint or type-check findings (REQ-004).
- Scan re-run at the landing commit: `uv run python tools/scan_import_graph.py agent.commands.mixin_base` reports fan-in 7, matching the recorded status (REQ-003).

## Documentation Impact
No documentation content change: the claim is in the source docstring, which is the place to fix. The generated reference row already states the correct responsibility, so it is re-checked rather than edited. No documentation page describes base-class helpers. The only documentation change is the recorded `ADR-019` status, carried by the second `Implementation Target Files` row (REQ-003), which is the ADR's own Implementation References.

## Assumptions
- No test pins the mixin_base docstrings; the only test reference is a comment (`tests/agent/commands/test_command_blocking_offload.py:74`), not a pin.
- No test pins the ADR's candidate content (no `ADR-019` citation under `tests/` at the evidence revision); the ADR-file-count pins are content-insensitive.
- The `cmdrev004` recommended branch (`MixinBase` inheritance) is not assumed to land; the corrected wording states the exception so it is true under either branch.
- Citation drift from the issue, reported not adopted: the class is at `:19` (issue cites `:18-24`), the helper claim at `:24`, the body at `:27-28` (issue cites `:26-28`).
- Overlap judgment (Step 8b): the ADR target row is shared with the Plans archived earlier in this batch (`memrev016`, `cmdrev007`, `cmdrev008`, `cmdrev009`), whose per-candidate notes are generated but not yet written to the ADR; judged compatible — each Plan appends its own per-module note to the Implementation References, no design contradiction on the file, execute in memo filename order (this Plan last among them). The memrev016 contribution is already in the file at HEAD.
- All citations for this row set were re-verified 2026-12-20 at HEAD `e15baa8d7` and confirmed: `scripts/agent/commands/mixin_base.py` module docstring claims at `:3` and `:5`, class at `:19`, class docstring `:20-25`, helper claim at `:24`, body annotations at `:27-28`, module 823 B, graph fan-in 7 no cycle, the seven inheriting modules confirmed by grep (`cmd_config_display.py`, `cmd_config_stats.py`, `cmd_context.py`, `cmd_debug.py`, `cmd_mcp.py`, `cmd_session.py`, `cmd_tooling.py`), `TokenDisplay` names the base only in a comment (`scripts/agent/commands/token_display.py:26`) and does not inherit it, test comment `tests/agent/commands/test_command_blocking_offload.py:74`, generated reference row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:51`, manifest rows `registry/manifests/agent_api.yaml:104-107`, and the ADR has no `mixin_base` row anywhere, as the Plan states (checked in Step 3). The 30-day churn count for the ADR file is 2 at HEAD, not the recorded 1; the second commit added the memrev016 re-verification note after this Plan's evidence revision, which does not affect the claim.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the base is intended to carry shared behavior in the future; decides removal versus implementing the claim | Nothing in the repository states a plan for helpers, so the claim has no source | Owner decision; recommended branch is removal of the claim (this Plan's Implementation Intent), stating current behavior only, with no historical note | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/mixin_base.py` | Modify | Docstring-only; seven inheriting modules read the base as annotations, no behavior change | 4 | 3 | None: agent package file, no deploy.sh step affected |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Documentation-only; read by the ADR structure/reference gates | 2 | 1 | None: documentation-only, no deployed file affected |

## Design
Path A (two target rows, direct verification of the target files and their immediate dependencies). The class docstring keeps only the annotation responsibility; the module docstring states the single-declaration rule for the classes that inherit the base and names the exception, so the wording is decision-independent while the `cmdrev004` decision is open. The chosen shape is removal of the claim, not implementation: no method is added and the class body is untouched. The output-port default and its `CommandRegistry.__init__` override are unchanged. The generated reference table is a derived artifact regenerated by tool, not hand-edited.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] N/A: no refactoring; the docstring state is verified at the evidence revision
2. **Phase 2: Core Logic Implementation**
   - [ ] Rewrite the class docstring (remove the helper claim, state the annotation responsibility) and the module docstring (annotation rule stated for inheriting classes with the exception named) (REQ-001, REQ-002; `scripts/agent/commands/mixin_base.py`)
3. **Phase 3: Core Logic Implementation (second target row)**
   - [ ] Add the `ADR-019` status record for `agent/commands/mixin_base.py` with its scan count at the landing commit, and the fan-in 8 consequence of the `cmdrev004` recommended branch as a consequence, not a current count (REQ-003; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)
4. **Phase 4: Deployment & Verification**
   - [ ] Run the commands test suite, the documentation consistency check, the reference-table check, and `uv run python tools/run_validation_gates.py`; no deployment scripts are affected (REQ-004, REQ-003; `scripts/agent/commands/mixin_base.py`, `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/commands/mixin_base.py` | Regression: commands suite unchanged | `uv run pytest tests/agent/commands/` | Green |
| `scripts/agent/commands/mixin_base.py` | Gate check on the changed source file | `uv run python tools/run_validation_gates.py`; `uv run python tools/check_docs_consistency.py`; `uv run python tools/generate_reference_table.py --check` | Pass; no new lint or type-check findings; generated row `:51` stays consistent |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Gate check on the changed document | `uv run python tools/run_validation_gates.py`; `uv run python tools/check_adr_structure.py`; `uv run python tools/check_adr_reference.py` | All gates Pass; the status record keeps the Implementation References heading structure |
| `agent.commands.mixin_base` | Graph re-verification at the landing commit | `uv run python tools/scan_import_graph.py agent.commands.mixin_base` | fan-in 7, matching the recorded status |
| Import contracts | Baseline unchanged | `uv run lint-imports` | 10 kept, 0 broken |

## Risks
- **Risk**: the corrected wording contradicts the outcome of the open `cmdrev004` decision → **Mitigation**: the wording states the exception instead of asserting "all mixins inherit", so it holds under both branches.
- **Risk**: the claim is "fixed" by implementing helpers, changing behavior → **Mitigation**: the Implementation Intent and AC-004 lock the choice to removal, no method, no annotation, no inheritance change.
- **Risk**: the added ADR note breaks the ADR heading structure or its cited-file references → **Mitigation**: the ADR structure and reference gates run on the changed file (Phase 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Preparation (N/A) | N/A | — | — | |
| 2 | Rewrite class and module docstrings | Completed | — | 20261221-005912 |  |
| 3 | Add ADR-019 status record with scan count | Completed | — | 20261221-005912 |  |
| 4 | Run suite, consistency, reference-table, and gates | Completed | — | 20261221-005912 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-212246_01_scripts_agent_commands_mixin_base.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261220-212246_02_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261220-115804_cmdrev010_mixin-base-helper-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-140136
- **Evidence revision**: bc8a762239439419ca6c23223b2be89f70a8d9d6 — the HEAD at which the evidence was verified
- **Related target files**: `scripts/agent/commands/mixin_base.py`, `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background (`:24` helper claim), Implementation Intent, Acceptance Criteria | `scripts/agent/commands/mixin_base.py` | 2 | AC-001 | consistency check, reference-table check | Explicit in code |
| REQ-002 | Background (`:3,5`), Acceptance Criteria, Dependencies (`cmdrev004`) | `scripts/agent/commands/mixin_base.py` | 2 | AC-002 | consistency check; exception wording under both branches | Explicit in code |
| REQ-003 | Background (fan-in 7 scan), Required Changes, Acceptance Criteria | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 3 | AC-003 | scan re-run at landing commit; ADR gates | Confirmed by repository evidence |
| REQ-004 | Constraints, Testing Expectations, Acceptance Criteria | `scripts/agent/commands/mixin_base.py` | 4 | AC-004 | `uv run pytest tests/agent/commands/`; lint/type checks | Explicit in code |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-212246 -->
