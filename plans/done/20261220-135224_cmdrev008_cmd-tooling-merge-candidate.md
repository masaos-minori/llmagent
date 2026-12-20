# Re-confirm the plan-mode mixin merge candidate at the current HEAD

## Goal
- Confirm the `ADR-019` single-importer candidate row for `agent.commands.cmd_tooling` at the current HEAD and record in the ADR's Implementation References the consequence list a future merge must carry (mixin map line, test import path, taxonomy baseline row, surviving names); no merge is executed and no approval is granted by this Plan.

## Priority
Low

## Scope
- **In-Scope**: the re-verified graph reading for `agent.commands.cmd_tooling` with its scan revision; the recorded consequence list (mixin map line, test import path, taxonomy baseline row, the names that stop matching after a merge).
- **Out-of-Scope**: executing any merge in the commands package; renaming the module without a merge; plan-mode tool blocking behavior and the tool registry's safety tiers; the `/debug` and `/stats` findings in the same batch; `scripts/agent/commands/__init__.py` (41 B), exempt as a package-identity file.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`): the rule, the exemptions, and the per-candidate approval gate; `ADR-003` for the tool-registry authority that plan mode depends on. No ordering dependency on another Plan or Issue.

## Background
`ADR-019` records `agent/commands/cmd_tooling.py` (1349 B, 1 importer, target `agent/commands/registry.py`) in the approved-candidate table (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`:222-234, row at `:231`). The ADR's count is a snapshot at revision `074e87502`. The module owns one handler, `_cmd_plan` (`scripts/agent/commands/cmd_tooling.py:16-38`); the module name says "tooling" while the content is plan mode, and the registry's mixin map states the same (`scripts/agent/commands/registry.py:15`: `cmd_tooling.py — _ToolingMixin: /plan`). `CommandRegistry` composes the mixin at `scripts/agent/commands/registry.py:52-59`, and the class docstring states the mixin map must be kept in sync with the base class list (`:10-17`). Tests import the module by path (`tests/agent/commands/test_agent_cmd_tooling.py:12`); `tools/test_taxonomy_baseline.txt:12` records that test module. The target `scripts/agent/commands/registry.py` is 7597 B, far above the 2 KB limit, so it is not itself a candidate.

## Problem
The ADR's count is a snapshot at a different revision and the decision depends on it: a second production importer removes the module from the rule, a zero-importer leaf makes it a dead-code review case. The name mismatch is part of the decision, not a wording problem: a merge into `scripts/agent/commands/registry.py` resolves it by removing the file, so a merge plan must say which names survive (the mixin class name, the handler, the test import path). Nothing records that today.

## Reason for Change
The review's merge findings are graph-based, so a confirmation at the current HEAD is what makes the ADR row actionable. The consequence list is the part the ADR does not carry and the part that fails silently when a merge happens without it.

## Implementation Intent
Record the re-verified graph reading with its scan revision in the ADR's Implementation References, together with the consequence list, without adjusting the candidate table or writing an approval. Do not move, merge, or rename any file.

## Requirements
- `REQ-001`: Record the re-verification of `agent.commands.cmd_tooling` at scan revision `bc8a762239439419ca6c23223b2be89f70a8d9d6`: fan-in 1, fan-out 1 (`agent.commands.mixin_base`), no cycle, 1349 B, single production importer `scripts/agent/commands/registry.py:37`. The reading matches the ADR row, so it is recorded as a confirmation, not a correction.
- `REQ-002`: Record the artifacts a future merge must update: the mixin map line `scripts/agent/commands/registry.py:15`, the test import path `tests/agent/commands/test_agent_cmd_tooling.py:12`, the taxonomy baseline row `tools/test_taxonomy_baseline.txt:12`, and the names that survive the merge (`_ToolingMixin` as mixin class name, `_cmd_plan` as handler; the module name `cmd_tooling.py` stops matching once the file is removed).
- `REQ-003`: Keep the record non-approval: the per-candidate owner approval gate and the passing `uv run lint-imports` baseline (10 kept, 0 broken at the evidence revision) remain mandatory before any merge is executed; the target `scripts/agent/commands/registry.py` (7597 B) is not itself a candidate.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify the Implementation References section to add the re-verified reading for `agent/commands/cmd_tooling.py` with its scan revision and the artifact consequence list | The ADR inventory must carry the current graph reading, which is how the ADR already treats its counts | REQ-001, REQ-002, REQ-003; AC-001, AC-002, AC-003 | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`: candidate rule `:73-76`, inventory row `:232` (`agent/commands/cmd_tooling.py` (1349 B), 1, target `agent/commands/registry.py`) (checked in Step 3) | `tests/`: no test cites this ADR by content (no `ADR-019` match under `tests/`, checked in Step 3); ADR structure gates apply | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/cmd_tooling.py` | The candidate module; the record describes its graph position, size, and handler `_cmd_plan` (`:16-38`); read only | REQ-001, REQ-002 |
| `scripts/agent/commands/registry.py` | The single production importer (`:37`), the mixin map (`:10-17`, line `:15`), and the composition (`:52-59`); read only | REQ-001, REQ-002 |
| `scripts/agent/commands/mixin_base.py` | The base the module inherits (fan-out 1 target, fan-in 7, outside the candidate rule); read only | REQ-001 |
| `tests/agent/commands/test_agent_cmd_tooling.py` | The test import path (`:12`) a future merge must update; not modified by this Plan | REQ-002 |
| `tools/test_taxonomy_baseline.txt` | The recorded test-module row (`:12`) a future merge must update; not modified by this Plan | REQ-002 |

## Acceptance Criteria
- `AC-001`: The recorded scan reading in the ADR matches, or explicitly corrects, the ADR row; at the evidence revision it matches (REQ-001).
- `AC-002`: The consequence list, including the test import path and the surviving names, is recorded in the ADR (REQ-002).
- `AC-003`: No source file is moved, renamed, or changed, and no approval is written (REQ-003).

## Tests
- No behavior test: the Plan changes no code (all Requirements).
- Validation items: `uv run python tools/scan_import_graph.py agent.commands.cmd_tooling agent.commands.registry agent.commands.mixin_base` re-run at the commit the record lands in (REQ-001); `uv run lint-imports` reports 10 kept, 0 broken as the baseline a future merge is compared against (REQ-003); the ADR structure and reference gates run on the changed doc file (REQ-001, REQ-003).

## Documentation Impact
The target doc is the ADR itself, already the single `Implementation Target Files` row (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, Implementation References), driven by REQ-001 and REQ-002. The command documentation describes `/plan` behavior and does not name the module, so it needs no change; the mixin map in the source docstring is the place that names the file and is part of the merge consequence list (source change, out of this Plan's scope).

## Assumptions
- The recorded grep claims were re-verified 2026-12-20 at HEAD `6c4f9b523` and all citations for this row are confirmed: ADR inventory row `:231` is `agent/commands/models.py` and row `:232` is `agent/commands/cmd_tooling.py` (1349 B); `cmd_tooling` fan-in 1, fan-out 1 (`agent.commands.mixin_base`), no cycle; importer import at `scripts/agent/commands/registry.py:37`, mixin map entry at `:15` (map block `:10-17`), composition block `:52-59`; test import `tests/agent/commands/test_agent_cmd_tooling.py:12`; baseline row `tools/test_taxonomy_baseline.txt:12` records the test module. The two "absent symbol" citation findings on the baseline row are artifacts: the row names the test file, not the symbols, as the Plan states. The graph reading matches the Plan's scan revision `bc8a76223`, so the record stays a confirmation. The 30-day churn count for the ADR file is 2 at HEAD, not the recorded 1; the second commit added the memrev016 re-verification note after this Plan's evidence revision, which does not affect the claim.
- Nothing in the repository states whether other tool-related handlers are intended to join this module; the name question is left to the owner (see UNK-02), and the recommended branch is to keep the current name until the gated merge decision is made.
- Overlap judgment (Step 8b): the ADR target row is shared with the `cmdrev009` and `cmdrev010` Plans still Frozen in this batch (`cmdrev007` was archived after its procedures were generated, and its per-candidate note is not yet written to the ADR); judged compatible — each Plan appends its own per-candidate note to the Implementation References (`agent/commands/cmd_tooling.py`, `agent/commands/token_display.py`, `agent/commands/mixin_base.py`), no design contradiction on the file, execute in memo filename order (this Plan next after `cmdrev007`, each note appended without editing another plan's note). The memrev016 contribution is already in the file at HEAD.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner approves this specific merge | No approval record exists; the ADR records the rule and inventory only | Owner decision on the per-candidate gate; recommended branch is to record the confirmation and consequence list without executing any merge (this Plan's only change), leaving approval open | False |
| UNK-02 | Whether the module keeps a name that says "tooling" if the merge does not happen | No repository statement of intended future membership of other tool handlers | Owner decision; recommended branch is to keep the current name (rename without merge is out of scope and the name and the merge are the same gated decision) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Documentation-only; read by the ADR structure/reference gates | 2 | 1 | None: documentation-only, no deployed file affected |

## Design
Path A (single documentation row, direct verification of the candidate and its immediate dependencies). The record is appended to the ADR's Implementation References as a per-candidate re-confirmation, in the form the ADR already uses for its inventory (count with scan revision), plus the consequence list the ADR row lacks: the mixin map line, the test import path, the taxonomy baseline row, and the surviving names after a merge (`_ToolingMixin`, `_cmd_plan`; the module name itself disappears with the file). The candidate table itself is not adjusted because the count matches. A future merge plan is written from this record and must keep `skills/DESIGN.md` at 10 kept contracts, 0 broken, re-run at the approved merge.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Re-run `tools/scan_import_graph.py` for the candidate, its target, and the base at the commit the record lands in and confirm it matches the ADR row before writing (REQ-001; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Add the re-confirmation note with its scan revision and the artifact consequence list to the Implementation References section (REQ-001, REQ-002; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run `uv run python tools/run_validation_gates.py` on the changed file (ADR structure, reference, and document quality gates); no deployment scripts are affected (REQ-003; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Gate check on the changed document | `uv run python tools/run_validation_gates.py`; `uv run python tools/check_adr_structure.py`; `uv run python tools/check_adr_reference.py` | All gates Pass; the added note keeps the Implementation References heading structure |
| `agent.commands.cmd_tooling` | Graph re-verification at the landing commit | `uv run python tools/scan_import_graph.py agent.commands.cmd_tooling agent.commands.registry agent.commands.mixin_base` | fan-in 1, fan-out 1 (`mixin_base`), no cycle, matching the recorded note |
| Import contracts | Baseline for a future merge | `uv run lint-imports` | 10 kept, 0 broken |

## Risks
- **Risk**: a merge plan written without the consequence list updates no mixin map, test import path, or taxonomy baseline row → **Mitigation**: the consequence list and the surviving names are recorded in the ADR (REQ-002).
- **Risk**: the added note breaks the ADR heading structure or its cited-file references → **Mitigation**: the ADR structure and reference gates run on the changed file (Phase 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run scan at landing commit, confirm match | Completed | — | 20261221-002544 | Match already recorded at `bc8a76223` |
| 2 | Add re-confirmation note and consequence list to Implementation References | Completed | — | 20261221-002544 |  |
| 3 | Run validation gates on the changed ADR file | Completed | — | 20261221-002544 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-211320_01_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261220-115802_cmdrev008_cmd-tooling-merge-candidate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-135224
- **Evidence revision**: bc8a762239439419ca6c23223b2be89f70a8d9d6 — the HEAD at which the evidence was verified
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background, Acceptance Criteria (scan output at landing commit); `scan_import_graph.py` output at `bc8a76223` | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1, 2 | AC-001 | scan re-run at landing commit | Confirmed by repository evidence |
| REQ-002 | Background (mixin map `:15`, test import `:12`, taxonomy row `:12`, handler `:16-38`); Required Changes | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-002 | recorded citations in this Plan; no behavior test | Explicit in code / Confirmed by repository evidence |
| REQ-003 | Constraints, Testing Expectations (`lint-imports` baseline), Unresolved Questions, registry size measurement | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2, 3 | AC-003 | `uv run lint-imports` (10 kept, 0 broken); ADR gates | Needs confirmation |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-211320 -->
