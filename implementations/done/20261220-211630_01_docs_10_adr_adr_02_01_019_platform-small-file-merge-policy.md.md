## Goal

Record the re-verified graph reading for `agent.commands.token_display` with its scan revision in the ADR's Implementation References, together with the artifact consequence list a future merge must carry (test import, manifest row, generated reference row) and the base-class graph consequence recorded as a consequence, not as a current count, without adjusting the candidate table and without writing an approval (REQ-001, REQ-002, REQ-003, REQ-004).

## Scope
**Release unit**: N/A: no release unit

Frozen row 1 of `plans/20261220-135602_cmdrev009_token-display-merge-candidate.md`. One file is modified: this ADR, one appended paragraph in the Implementation References section. The Plan has no test row, so this is the only document of the pass.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `59a475fe1`; full verification 2026-12-21 at HEAD `4a55b0d88` (freshness: no Evidence revision, verify in full): the candidate rule is `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:73-76`, the inventory row is `:233` (`agent/commands/token_display.py` (1685 B), 1, target `agent/commands/cmd_context.py`), as the Plan cited. Module 1575 B at the landing commit (the row records the inventory size 1685 B at `074e87502`), target 9669 B confirmed by `wc -c`; importer import at `scripts/agent/commands/cmd_context.py:25`, composition at `scripts/agent/commands/cmd_context.py:43` (`class _ContextMixin(TokenDisplay, MixinBase)`), test import `tests/agent/commands/test_cmd_context_refactor.py:12`, manifest row `registry/manifests/agent_api.yaml:124`, generated reference row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:55`. The MRO comment the Plan cited at `token_display.py:26` is no longer present: the `cmdrev004` landing at `2a7b753a6` changed the module (import edge at `:7`, `class TokenDisplay(MixinBase)` at `:22`, size 1685 B to 1575 B).
- Graph at the landing HEAD `4a55b0d88`: `agent.commands.token_display` fan-in 1, fan-out 2 (`agent.commands.mixin_base` via `token_display.py:7`, `agent.services.models` via the TYPE_CHECKING import at `token_display.py:10`), no cycle; `agent.commands.mixin_base` fan-in 8. The `cmdrev004` recommended branch the Plan recorded as pending has landed in code at `2a7b753a6`, so the base-class figures are the current reading, not a conditional; the Plan-time scan `bc8a76223` at `f55371bfd` read fan-out 2 as `agent.output_port` plus `agent.services.models` and `mixin_base` fan-in 7. The importer count matches the row (AC-001), so the record is a confirmation of the count with the post-landing size and edge composition.
- No test pins the ADR's candidate content (no `ADR-019` match under `tests/`); the ADR-file-count pins are content-insensitive, so appending one paragraph does not move a pin. The 30-day churn for the ADR file is 2 at HEAD, not the recorded 1; the second commit added the memrev016 re-verification note after this Plan's evidence revision, which does not affect the claim.
- The appended note follows the form already in the ADR after the candidate table (the memrev016 per-candidate paragraph at `:245-256`): scan revision, counts, importer with its import line, then the consequence list. The note is appended after that paragraph, before the Rejected section heading at `:258`, so no existing line of the ADR is edited.
- Cross-plan overlap judgment (Step 8b): the ADR row is targeted by two Frozen Plans in this batch (plans 9 and 10; plans 7 and 8 were archived with their notes not yet written); judged compatible, each appends its own per-candidate note in memo filename order, this Plan next after plan 8; the note for `agent/commands/token_display.py` must not edit another plan's note.

## Design decisions

- Record a confirmation of the importer count, not a correction: the fan-in 1 reading at the landing commit matches the ADR row, so the candidate table is not adjusted (REQ-001, AC-001); the row's size and fan-out composition are pre-landing readings, and the note records the reading at `4a55b0d88` with its scan revision.
- Record the base-class figures as the current reading (REQ-003, revised by full verification): the `cmdrev004` recommended branch landed at `2a7b753a6`, so fan-in 8 and the `mixin_base` edge are stated as current with the landing commit named as the source; the Plan-time conditional wording is superseded because the conditional has resolved.
- Keep the record non-approval (REQ-004): the per-candidate owner approval gate and the passing `uv run lint-imports` baseline (10 kept, 0 broken) remain mandatory before any merge; `UNK-01` stays open with the owner.

## Alternatives considered

- Adjust the candidate table row: rejected, the counts match, and moving a confirmed row would break the ADR's snapshot semantics.
- Record the Plan-time conditional figures as still pending: rejected, the `cmdrev004` recommended branch landed in code at `2a7b753a6`; the note states the post-landing reading and names the landing commit, so it cannot state a graph that no longer exists. The original rejection of the conditional-as-current wording is retained here for traceability of the Plan-time judgment.
- Execute the merge: out of scope for this Plan; approval is the owner's per-candidate decision.

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Procedure

Append one paragraph after the cmdrev008 note for `agent.commands.cmd_tooling` (the per-candidate notes are appended in memo order after the memrev016 paragraph at `:245-256`) in the Implementation References section, before the Rejected section heading at `:258`, in the same paragraph form. It records: re-verified 2026-12-21 at HEAD `4a55b0d88` with `tools/scan_import_graph.py`, `agent.commands.token_display` fan-in 1, fan-out 2 (`agent.commands.mixin_base`, `agent.services.models`), no cycle, 1575 B, single production importer `agent.commands.cmd_context` (`scripts/agent/commands/cmd_context.py:25`), composing at `cmd_context.py:43` (`class _ContextMixin(TokenDisplay, MixinBase)`), confirming the importer count of the row above without adjusting it and naming the row size as the inventory reading at `074e87502`; the consequence list: a merge must update the test import `tests/agent/commands/test_cmd_context_refactor.py:12` (the private name `_token_source_label`, a test-only consumer, not a contract), the manifest row `registry/manifests/agent_api.yaml:124`, and the generated reference row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:55` through `tools/generate_reference_table.py`, not hand edits; the base-class statement: the `cmdrev004` recommended branch landed at `2a7b753a6`, `class TokenDisplay(MixinBase)` at `token_display.py:22`, so `mixin_base` fan-in 8 is the current reading and the approval count must be read after that edge; and the standing gate: per-candidate approval and `uv run lint-imports` at 10 kept, 0 broken. No existing line of the ADR is edited.

### Method

One appended paragraph; the ADR heading structure and the candidate table are untouched, so the ADR structure, reference, and document-quality gates re-run unchanged.

### Details

- The paragraph names the scan revision `4a55b0d88` as the recorded reading, following the ADR's existing convention of recording counts with their scan revision, and cites the Plan-time scan `bc8a76223` at `f55371bfd` as the superseded conditional reading.
- The base-class figures are stated as current because the `cmdrev004` branch landed at `2a7b753a6`; the paragraph names that commit as the source of the edge so the reading is traceable.

## Compatibility considerations

- No source file is moved or changed (AC-004); the test import, the manifest row, and the generated reference row are unaffected until a future approved merge; token display output does not change in this pass.
- The sibling plan sharing this ADR row appends its own note later in memo order; this document does not create, read, or edit its note.

## Security considerations

- N/A: documentation record only.

## Rollback considerations

- N/A: revert the commit; the change is one appended paragraph.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Changed ADR file | `uv run python tools/run_validation_gates.py`; `uv run python tools/check_adr_structure.py`; `uv run python tools/check_adr_reference.py` | All gates Pass; the appended note keeps the Implementation References heading structure (REQ-001, REQ-004) |
| Graph re-verification at landing commit | `uv run python tools/scan_import_graph.py agent.commands.token_display agent.commands.cmd_context agent.commands.mixin_base` | fan-in 1, fan-out 2 (`mixin_base`, `services.models`), no cycle, `mixin_base` fan-in 8, matching the recorded note (REQ-001, REQ-003) |
| Import contracts | `uv run lint-imports` | 10 kept, 0 broken (REQ-004) |

## Completion criteria

- The recorded scan reading in the ADR matches the ADR row at the landing commit and names its scan revision (AC-001).
- The consequence list, including the test import path, is recorded in the ADR (AC-002).
- The base-class figures are recorded as the current reading with the landing commit `2a7b753a6` named as the source of the edge (REQ-003, revised by full verification).
- No source file is moved or changed and no approval is written (AC-004).

## Out of Scope

- Executing any merge in the commands package, including this candidate; writing an approval (owner decision per the per-candidate gate, `UNK-01`).
- The class-dependency decision recorded in the `cmdrev004` issue of this batch, including its base-free branch; whether `_token_source_label` stays private or moves to an exposed name (`UNK-02`, owner decision at merge time).
- Plan-mode behavior, the `/debug` and `/stats` findings in the same batch; `scripts/agent/commands/__init__.py`, exempt as a package-identity file; the note belonging to plan 10.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run the scan at the landing commit and confirm it matches the ADR row (REQ-001) | Completed | 2026-12-21 | 2026-12-21 | Re-run at HEAD `4a55b0d88`: fan-in 1, fan-out 2 (`mixin_base`, `services.models`), no cycle, `mixin_base` fan-in 8; importer count matches the row, size and edge composition recorded as post-landing |
| 2 | Append the re-confirmation note with its scan revision, the consequence list, and the base-class consequence (REQ-001, REQ-002, REQ-003) | Completed | 2026-12-21 | 2026-12-21 | Appended after the cmdrev008 note in memo order; base-class figures stated as current with `2a7b753a6` named as the edge source |
| 3 | Run the validation gates on the changed ADR file (REQ-004) | Completed | 2026-12-21 | 2026-12-21 | Gates Pass; `check_adr_structure.py` and `check_adr_reference.py` clean for this file; `lint-imports` 10 kept, 0 broken |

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
- **Requirement ID**: `REQ-001` (record the re-verified reading), `REQ-002` (record the consequence list), `REQ-003` (record the base-class consequence as a consequence), `REQ-004` (keep the record non-approval)
- **Source issue**: `issues/20261220-115803_cmdrev009_token-display-merge-candidate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-135602_cmdrev009_token-display-merge-candidate.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-211630
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
