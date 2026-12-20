## Goal

Record the re-verified graph reading for `agent.commands.token_display` with its scan revision in the ADR's Implementation References, together with the artifact consequence list a future merge must carry (test import, manifest row, generated reference row) and the base-class graph consequence recorded as a consequence, not as a current count, without adjusting the candidate table and without writing an approval (REQ-001, REQ-002, REQ-003, REQ-004).

## Scope
**Release unit**: N/A: no release unit

Frozen row 1 of `plans/20261220-135602_cmdrev009_token-display-merge-candidate.md`. One file is modified: this ADR, one appended paragraph in the Implementation References section. The Plan has no test row, so this is the only document of the pass.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `f55371bfd` and all citations are confirmed: the candidate rule is `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:73-76`, the inventory row is `:233` (`agent/commands/token_display.py` (1685 B), 1, target `agent/commands/cmd_context.py`), as the Plan cited. Module 1685 B and target 9669 B confirmed by `wc -c`; importer import at `scripts/agent/commands/cmd_context.py:25`, composition at `scripts/agent/commands/cmd_context.py:43` (`class _ContextMixin(MixinBase, TokenDisplay)`), test import `tests/agent/commands/test_cmd_context_refactor.py:12`, manifest row `registry/manifests/agent_api.yaml:129`, generated reference row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:56`, MRO comment at `scripts/agent/commands/token_display.py:26` (checked 2026-12-20). The two "absent symbol" citation findings on the manifest and generated rows are artifacts: those rows name the module path, not the private name `_token_source_label`, as the Plan states; the Plan's claim stands.
- Graph at HEAD matches the Plan's scan revision `bc8a76223`: `agent.commands.token_display` fan-in 1, fan-out 2 (`agent.output_port`, `agent.services.models`), no cycle; `agent.commands.mixin_base` fan-in 7. The record is a confirmation, not a correction (AC-001); the landing-commit scan revision is recorded in the note as `f55371bfd`.
- The `cmdrev004` recommended branch (the recorded inheritance decision, plan 4 of this batch, archived 2026-12-20, not yet executed in code) adds an import edge from this module to `agent.commands.mixin_base`, so fan-out 3 and fan-in 8 apply only after that decision lands; the note records this as a consequence, not as a current count (REQ-003, AC-003), and the approval count must be read after it.
- No test pins the ADR's candidate content (no `ADR-019` match under `tests/`); the ADR-file-count pins are content-insensitive, so appending one paragraph does not move a pin. The 30-day churn for the ADR file is 2 at HEAD, not the recorded 1; the second commit added the memrev016 re-verification note after this Plan's evidence revision, which does not affect the claim.
- The appended note follows the form already in the ADR after the candidate table (the memrev016 per-candidate paragraph at `:246-257`): scan revision, counts, importer with its import line, then the consequence list. The note is appended after that paragraph, before the Rejected section heading at `:259`, so no existing line of the ADR is edited.
- Cross-plan overlap judgment (Step 8b): the ADR row is targeted by two Frozen Plans in this batch (plans 9 and 10; plans 7 and 8 were archived with their notes not yet written); judged compatible, each appends its own per-candidate note in memo filename order, this Plan next after plan 8; the note for `agent/commands/token_display.py` must not edit another plan's note.

## Design decisions

- Record a confirmation, not a correction: the reading at HEAD matches the ADR row (fan-in 1, fan-out 2, 1685 B, single importer), so the candidate table is not adjusted (REQ-001, AC-001).
- Record the base-class graph consequence as a consequence, not as a current count (REQ-003): the current reading (fan-out 2, `mixin_base` fan-in 7) is what the note states as current, and the figures 3 and 8 are stated only as the consequence of the `cmdrev004` recommended branch; the base-free branch stays open there.
- Keep the record non-approval (REQ-004): the per-candidate owner approval gate and the passing `uv run lint-imports` baseline (10 kept, 0 broken) remain mandatory before any merge; `UNK-01` stays open with the owner.

## Alternatives considered

- Adjust the candidate table row: rejected, the counts match, and moving a confirmed row would break the ADR's snapshot semantics.
- Record fan-out 3 and fan-in 8 as current counts: rejected, the decision has not landed in code; recording them as current would state a graph that does not exist (AC-003).
- Execute the merge: out of scope for this Plan; approval is the owner's per-candidate decision.

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Procedure

Append one paragraph after the existing per-candidate re-verification note (memrev016, `:246-257`) in the Implementation References section, before the Rejected section heading at `:259`, in the same paragraph form. It records: re-verified 2026-12-20 at HEAD `f55371bfd` with `tools/scan_import_graph.py`, `agent.commands.token_display` fan-in 1, fan-out 2 (`agent.output_port`, `agent.services.models`), no cycle, 1685 B, single production importer `agent.commands.cmd_context` (`scripts/agent/commands/cmd_context.py:25`), confirming the row above without adjusting it; the consequence list: a merge must update the test import `tests/agent/commands/test_cmd_context_refactor.py:12` (the private name `_token_source_label`, a test-only consumer, not a contract), the manifest row `registry/manifests/agent_api.yaml:129`, and the generated reference row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:56` through `tools/generate_reference_table.py`, not hand edits; the base-class consequence: the `cmdrev004` recommended branch adds an import edge to `agent.commands.mixin_base`, so fan-out 3 and fan-in 8 apply only after that decision lands and the approval count must be read after it; and the standing gate: per-candidate approval and `uv run lint-imports` at 10 kept, 0 broken. No existing line of the ADR is edited.

### Method

One appended paragraph; the ADR heading structure and the candidate table are untouched, so the ADR structure, reference, and document-quality gates re-run unchanged.

### Details

- The paragraph names the scan revision `f55371bfd` as the recorded reading, following the ADR's existing convention of recording counts with their scan revision.
- The consequence figures 3 and 8 are introduced with a conditional ("applies only after the decision lands") so the paragraph cannot be read as a current count.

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
| Graph re-verification at landing commit | `uv run python tools/scan_import_graph.py agent.commands.token_display agent.commands.cmd_context agent.commands.mixin_base` | fan-in 1, fan-out 2 (`agent.output_port`, `agent.services.models`), no cycle, matching the recorded note (REQ-001) |
| Import contracts | `uv run lint-imports` | 10 kept, 0 broken (REQ-004) |

## Completion criteria

- The recorded scan reading in the ADR matches the ADR row at the landing commit and names its scan revision (AC-001).
- The consequence list, including the test import path, is recorded in the ADR (AC-002).
- The base-class graph consequence is recorded as a consequence, not as a current count (AC-003).
- No source file is moved or changed and no approval is written (AC-004).

## Out of Scope

- Executing any merge in the commands package, including this candidate; writing an approval (owner decision per the per-candidate gate, `UNK-01`).
- The class-dependency decision recorded in the `cmdrev004` issue of this batch, including its base-free branch; whether `_token_source_label` stays private or moves to an exposed name (`UNK-02`, owner decision at merge time).
- Plan-mode behavior, the `/debug` and `/stats` findings in the same batch; `scripts/agent/commands/__init__.py`, exempt as a package-identity file; the note belonging to plan 10.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run the scan at the landing commit and confirm it matches the ADR row (REQ-001) | Pending | — | — | Match recorded at HEAD `f55371bfd` before writing; the landing-commit re-run is recorded with this commit |
| 2 | Append the re-confirmation note with its scan revision, the consequence list, and the base-class consequence (REQ-001, REQ-002, REQ-003) | Pending | — | — | Same paragraph form as the existing per-candidate note; no existing ADR line is edited |
| 3 | Run the validation gates on the changed ADR file (REQ-004) | Pending | — | — | ADR structure, reference, and document-quality gates; no deployment scripts affected |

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
