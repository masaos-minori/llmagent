# Re-confirm the token-display merge candidate at the current HEAD

## Goal
- Confirm the `ADR-019` single-importer candidate row for `agent.commands.token_display` at the current HEAD and record in the ADR's Implementation References the consequence list a future merge must carry (test import, manifest row, generated reference row) and the graph consequence of the base-class decision; no merge is executed and no approval is granted by this Plan.

## Priority
Low

## Scope
- **In-Scope**: the re-verified graph reading for `agent.commands.token_display` with its scan revision; the recorded consequence list (test import path, manifest row, generated reference row); the record that the base-class decision changes the graph before any merge, so the approval count must be read after it.
- **Out-of-Scope**: executing the merge of this module into `scripts/agent/commands/cmd_context.py`; the class-dependency decision recorded in the `cmdrev004` issue of this batch; plan-mode behavior; the `/debug` and `/stats` findings in the same batch; `scripts/agent/commands/__init__.py` (41 B), exempt as a package-identity file.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`): the rule, the exemptions, and the approval gate.
  - **Depends on**: the `cmdrev004` Plan in this batch, phase all, because the recommended branch there adds an import edge that changes this module's fan-out and `mixin_base.py`'s fan-in, so the count used for approval must be read after that change lands.

## Background
`ADR-019` records `agent/commands/token_display.py` (1685 B, 1 importer, target `agent/commands/cmd_context.py`) in the approved-candidate table (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`:222-234, row at `:232`). The ADR's count is a snapshot at revision `074e87502`. Re-verified at HEAD `bc8a762239439419ca6c23223b2be89f70a8d9d6`: `agent.commands.token_display` has fan-in 1 and fan-out 2 (`agent.output_port`, `agent.services.models`), no cycle; the single production importer is `scripts/agent/commands/cmd_context.py:25`, and the composition is at `scripts/agent/commands/cmd_context.py:43` (`class _ContextMixin(MixinBase, TokenDisplay)`). Tests reach the module by path through a private name: `tests/agent/commands/test_cmd_context_refactor.py:12` imports `_token_source_label`; no production code uses that name outside the module. The path-citing artifacts are `registry/manifests/agent_api.yaml:129` and the generated reference row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:56`. The class declares its output port through a comment (`scripts/agent/commands/token_display.py`, `# provided by MixinBase via MRO`) that names `MixinBase`, which it does not inherit; that dependency decision is the `cmdrev004` finding in this batch, and its recommended branch adds an import edge from this module to `agent.commands.mixin_base`, changing this module's fan-out from 2 to 3 and `mixin_base`'s fan-in from 7 to 8. `scripts/agent/commands/cmd_context.py` is 9669 B, so the target is not itself a candidate.

## Problem
The ADR's count is a snapshot at a different revision, and a changed count changes the treatment: a second production importer removes the module from the rule, a zero-importer leaf makes it a dead-code review case. The approval also has no work plan for the artifacts that name the path, and the base-class decision is a graph change that lands before any merge, so a merge plan written from the current inventory can be wrong in two ways: it can assume a test import that must move, and it can assume fan-out that the base decision changes.

## Reason for Change
The review's merge findings are graph-based, so a confirmation at the current HEAD is what makes the ADR row actionable. The consequence list is the part the ADR does not carry and the part that fails silently when a merge happens without it.

## Implementation Intent
Record the re-verified graph reading with its scan revision in the ADR's Implementation References, together with the artifact consequence list, and state the base-class graph consequence as a consequence, not as a current count, without adjusting the candidate table or writing an approval. Do not move, merge, or rename any file.

## Requirements
- `REQ-001`: Record the re-verification of `agent.commands.token_display` at scan revision `bc8a762239439419ca6c23223b2be89f70a8d9d6`: fan-in 1, fan-out 2 (`agent.output_port`, `agent.services.models`), no cycle, 1685 B, single production importer `scripts/agent/commands/cmd_context.py:25`. The reading matches the ADR row, so it is recorded as a confirmation, not a correction.
- `REQ-002`: Record the artifacts a future merge must update: the test import `tests/agent/commands/test_cmd_context_refactor.py:12` (private name `_token_source_label`, a test-only consumer, not a contract), the manifest row `registry/manifests/agent_api.yaml:129`, and the generated reference row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:56` (regenerated by `tools/generate_reference_table.py --manifests` then `--check`, not hand-edited).
- `REQ-003`: Record the base-class graph consequence as a consequence, not as a current count: the `cmdrev004` recommended branch adds an import edge to `agent.commands.mixin_base`, so fan-out 3 and `mixin_base` fan-in 8 apply only after that decision lands, and the approval count must be read after it.
- `REQ-004`: Keep the record non-approval: the per-candidate owner approval gate and the passing `uv run lint-imports` baseline (10 kept, 0 broken at the evidence revision) remain mandatory before any merge is executed; the target `scripts/agent/commands/cmd_context.py` (9669 B) is not itself a candidate.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify the Implementation References section to add the re-verified reading for `agent/commands/token_display.py` with its scan revision, the artifact consequence list, and the base-class graph consequence | The ADR inventory must carry the current graph reading, which is how the ADR already treats its counts | REQ-001, REQ-002, REQ-003, REQ-004; AC-001, AC-002, AC-003, AC-004 | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`: candidate rule `:73-76`, inventory row `:233` (`agent/commands/token_display.py` (1685 B), 1, target `agent/commands/cmd_context.py`) (checked in Step 3) | `tests/`: no test cites this ADR by content (no `ADR-019` match under `tests/`, checked in Step 3); ADR structure gates apply | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/commands/token_display.py` | The candidate module; the record describes its graph position, size, the private `_token_source_label`, and the `MixinBase` MRO comment; read only | REQ-001, REQ-002, REQ-003 |
| `scripts/agent/commands/cmd_context.py` | The single production importer (`:25`) and the composition (`:43`); read only | REQ-001, REQ-004 |
| `scripts/agent/commands/mixin_base.py` | The base the base-class decision concerns (fan-in 7 at the evidence revision, fan-in 8 after the `cmdrev004` recommended branch); read only | REQ-003 |
| `tests/agent/commands/test_cmd_context_refactor.py` | The test import path (`:12`) a future merge must move; not modified by this Plan | REQ-002 |
| `registry/manifests/agent_api.yaml` | Path-citing manifest row (`:129`) a future merge must regenerate; not hand-edited, not modified by this Plan | REQ-002 |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Derived generated reference row (`:56`) naming the path; regenerated only | REQ-002 |

## Acceptance Criteria
- `AC-001`: The recorded scan reading in the ADR matches, or explicitly corrects, the ADR row; at the evidence revision it matches (REQ-001).
- `AC-002`: The consequence list, including the test import path, is recorded in the ADR (REQ-002).
- `AC-003`: The base-class graph consequence is recorded as a consequence, not as a current count (REQ-003).
- `AC-004`: No source file is moved or changed, and no approval is written (REQ-004).

## Tests
- No behavior test: the Plan changes no code (all Requirements); token display output must not change, and this Plan changes no behavior.
- Validation items: `uv run python tools/scan_import_graph.py agent.commands.token_display agent.commands.cmd_context agent.commands.mixin_base` re-run at the commit the record lands in (REQ-001); `uv run lint-imports` reports 10 kept, 0 broken as the baseline a future merge is compared against (REQ-004); the ADR structure and reference gates run on the changed doc file (REQ-001, REQ-004).

## Documentation Impact
The target doc is the ADR itself, already the single `Implementation Target Files` row (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, Implementation References), driven by REQ-001, REQ-002, and REQ-003. The command documentation describes what `/context` prints and does not name the module, so it needs no change; the manifest row and the generated reference row are derived artifacts regenerated by tool, not hand-edited.

## Assumptions
- No test pins the ADR's candidate content (no `ADR-019` citation under `tests/` at the evidence revision); the ADR-file-count pins are content-insensitive, so adding a reference note does not move a pin.
- All citations for this row were re-verified 2026-12-20 at HEAD `f55371bfd` and confirmed: ADR inventory row `:233` (`agent/commands/token_display.py` (1685 B), 1, target `agent/commands/cmd_context.py`), module 1685 B, target 9669 B, importer import `scripts/agent/commands/cmd_context.py:25`, composition `:43`, test import `tests/agent/commands/test_cmd_context_refactor.py:12`, manifest row `registry/manifests/agent_api.yaml:129`, generated reference row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:56`, MRO comment at `scripts/agent/commands/token_display.py:26`; graph at HEAD matches the Plan's scan revision `bc8a76223`: fan-in 1, fan-out 2 (`agent.output_port`, `agent.services.models`), no cycle, `mixin_base` fan-in 7. The two "absent symbol" findings on the manifest and generated rows are artifacts: those rows name the module path, not the private name `_token_source_label`, as the Plan states. The `cmdrev004` recommended branch (the recorded inheritance decision, plan 4 of this batch, archived 2026-12-20) has not landed in code yet, so the current reading stays fan-out 2 and fan-in 7; the figures 3 and 8 apply only after that procedure executes. The 30-day churn count for the ADR file is 2 at HEAD, not the recorded 1; the second commit added the memrev016 re-verification note after this Plan's evidence revision, which does not affect the claim.
- The recommended branch for the base-class decision is `MixinBase` inheritance (the `cmdrev004` Plan in this batch); the fan-out 3 and fan-in 8 figures are recorded only as the consequence of that branch, not as current counts, and the base-free branch remains open there.
- Overlap judgment (Step 8b): the ADR target row is shared with the `cmdrev010` Plan still Frozen in this batch (`cmdrev007`, `cmdrev008`, and `cmdrev009`'s predecessors in memo order were archived after their procedures were generated, and their per-candidate notes are not yet written to the ADR); judged compatible — each Plan appends its own per-candidate note to the Implementation References, no design contradiction on the file, execute in memo filename order (this Plan next after plan 8), each note appended without editing another plan's note. The memrev016 contribution is already in the file at HEAD.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner approves this specific merge | No approval record exists; the ADR records the rule and inventory only | Owner decision on the per-candidate gate; recommended branch is to record the confirmation and consequence list without executing any merge (this Plan's only change), leaving approval open | False |
| UNK-02 | Whether `_token_source_label` stays private with a test reaching it through the module path, or moves to an exposed name | No repository statement of intent; a private name is not part of a declared public surface, so the test is a test-only consumer | Owner decision at merge time; recommended branch is to keep it private until the merge, since no production consumer exists | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Documentation-only; read by the ADR structure/reference gates | 2 | 1 | None: documentation-only, no deployed file affected |

## Design
Path A (single documentation row, direct verification of the candidate and its immediate dependencies). The record is appended to the ADR's Implementation References as a per-candidate re-confirmation, in the form the ADR already uses for its inventory (count with scan revision), plus the consequence list the ADR row lacks (test import, manifest row, generated reference row) and an explicit statement that the base-class decision is a graph change landing before any merge: the recorded fan-out 2 and `mixin_base` fan-in 7 are the current reading, and the `cmdrev004` recommended branch would make them 3 and 8, so the approval count must be re-read after that decision lands. The candidate table itself is not adjusted because the count matches. A future merge plan is written from this record and must keep `skills/DESIGN.md` at 10 kept contracts, 0 broken, re-run at the approved merge.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Re-run `tools/scan_import_graph.py` for the candidate, its target, and the base at the commit the record lands in and confirm it matches the ADR row before writing (REQ-001; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Add the re-confirmation note with its scan revision, the artifact consequence list, and the base-class graph consequence to the Implementation References section (REQ-001, REQ-002, REQ-003; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run `uv run python tools/run_validation_gates.py` on the changed file (ADR structure, reference, and document quality gates); no deployment scripts are affected (REQ-004; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Gate check on the changed document | `uv run python tools/run_validation_gates.py`; `uv run python tools/check_adr_structure.py`; `uv run python tools/check_adr_reference.py` | All gates Pass; the added note keeps the Implementation References heading structure |
| `agent.commands.token_display` | Graph re-verification at the landing commit | `uv run python tools/scan_import_graph.py agent.commands.token_display agent.commands.cmd_context agent.commands.mixin_base` | fan-in 1, fan-out 2 (`agent.output_port`, `agent.services.models`), no cycle, matching the recorded note |
| Import contracts | Baseline for a future merge | `uv run lint-imports` | 10 kept, 0 broken |

## Risks
- **Risk**: a merge plan written from the current inventory assumes the pre-decision fan-out and `mixin_base` fan-in as post-merge graph facts → **Mitigation**: the base-class consequence is recorded separately as a consequence, not as a current count, and the approval count is read after the `cmdrev004` decision lands (REQ-003).
- **Risk**: the test-only consumer of the private name is treated as a public contract during the merge → **Mitigation**: the record states it is a test-only consumer (REQ-002), and behavior must not change (constraint restated in Tests).
- **Risk**: the added note breaks the ADR heading structure or its cited-file references → **Mitigation**: the ADR structure and reference gates run on the changed file (Phase 3).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run scan at landing commit, confirm match | Completed | — | 20261221-002841 | Match already recorded at `bc8a76223` |
| 2 | Add re-confirmation note, consequence list, and base-class consequence to Implementation References | Completed | — | 20261221-002841 |  |
| 3 | Run validation gates on the changed ADR file | Completed | — | 20261221-002841 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-211630_01_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 1,2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261220-115803_cmdrev009_token-display-merge-candidate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-135602
- **Evidence revision**: bc8a762239439419ca6c23223b2be89f70a8d9d6 — the HEAD at which the evidence was verified
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Background, Acceptance Criteria (scan output at landing commit); `scan_import_graph.py` output at `bc8a76223` | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 1, 2 | AC-001 | scan re-run at landing commit | Confirmed by repository evidence |
| REQ-002 | Background (test import `:12`, manifest row `:129`, generated row `:56`); Required Changes | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-002 | recorded citations in this Plan; no behavior test | Explicit in code / Confirmed by repository evidence |
| REQ-003 | Background (MRO comment, base decision); Acceptance Criteria; Dependencies (`cmdrev004`) | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-003 | ADR structure gate | Explicit in code |
| REQ-004 | Constraints, Testing Expectations (`lint-imports` baseline), Unresolved Questions, size measurements | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2, 3 | AC-004 | `uv run lint-imports` (10 kept, 0 broken); ADR gates | Needs confirmation |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-211630 -->
