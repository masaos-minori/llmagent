## Goal

Record the re-verified graph reading for `agent.commands.cmd_tooling` with its scan revision in the ADR's Implementation References, together with the artifact consequence list a future merge must carry (mixin map line, test import path, taxonomy baseline row, surviving names), without adjusting the candidate table and without writing an approval (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: N/A: no release unit

Frozen row 1 of `plans/20261220-135224_cmdrev008_cmd-tooling-merge-candidate.md`. One file is modified: this ADR, one appended paragraph in the Implementation References section. The Plan has no test row, so this is the only document of the pass.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `6c4f9b523` and all citations are confirmed: the candidate rule is `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:73-76`, the inventory row is `:232` (`agent/commands/cmd_tooling.py` (1349 B), 1, target `agent/commands/registry.py`), as the Plan cited. Module 1349 B confirmed by `wc -c`; graph at HEAD: `agent.commands.cmd_tooling` fan-in 1, fan-out 1 (`agent.commands.mixin_base`), no cycle; importer import at `scripts/agent/commands/registry.py:37`, mixin map entry at `:15` (map block `:10-17`), composition block `:52-59`; test import `tests/agent/commands/test_agent_cmd_tooling.py:12`; baseline row `tools/test_taxonomy_baseline.txt:12` records the test module (checked 2026-12-20). The three "absent symbol" citation findings on the baseline row are artifacts: the row names the test file, not the symbols, as the Plan states; the Plan's claim stands.
- The graph reading matches the Plan's scan revision `bc8a76223`, so the record is a confirmation, not a correction (AC-001); the landing-commit scan revision is recorded in the note as `6c4f9b523`.
- The target `scripts/agent/commands/registry.py` is 7533 B at the landing commit, far above the 2 KB limit, so it is not itself a candidate (REQ-003); `agent.commands.mixin_base` (fan-in 8 at `4a55b0d88`, fan-in 7 at the Plan scan `bc8a76223` before the `cmdrev004` decision landed in code at `2a7b753a6`) is outside the candidate rule by the importer count.
- Full verification 2026-12-21 at HEAD `4a55b0d88` (freshness: re-verify changed files): the module and all citations confirmed — rule `:73-76`, row `:232`, 1349 B, fan-in 1, fan-out 1 (`agent.commands.mixin_base`), no cycle, importer import `registry.py:37`, mixin map entry `:15` (map block `:10-17`), composition block `:52-59`, test import `tests/agent/commands/test_agent_cmd_tooling.py:12`, baseline row `tools/test_taxonomy_baseline.txt:12`, surviving names `_ToolingMixin` (`cmd_tooling.py:17`) and `_cmd_plan` (`cmd_tooling.py:20`). The only moves: registry size 7597 B at `6c4f9b523` shrank to 7533 B at the cmdrev006 archive, and `mixin_base` fan-in moved 7 to 8 when `cmdrev004` landed; both conclusions stand. The note records the reading re-verified at `4a55b0d88`, matching the Plan scan `6c4f9b523` (`bc8a76223`).
- No test pins the ADR's candidate content (no `ADR-019` match under `tests/`); the ADR-file-count pins are content-insensitive, so appending one paragraph does not move a pin. The 30-day churn for the ADR file is 2 at HEAD, not the recorded 1; the second commit added the memrev016 re-verification note after this Plan's evidence revision, which does not affect the claim.
- The appended note follows the form already in the ADR after the candidate table (the memrev016 per-candidate paragraph at `:245-256`): scan revision, counts, importer with its import line, then the consequence list. The note is appended after that paragraph, before the Rejected section heading at `:258`, so no existing line of the ADR is edited.
- Cross-plan overlap judgment (Step 8b): the ADR row is targeted by three Frozen Plans in this batch (plans 8, 9, 10; plan 7 was archived with its note not yet written); judged compatible, each appends its own per-candidate note in memo filename order, this Plan next after plan 7; the note for `agent/commands/cmd_tooling.py` must not edit another plan's note.

## Design decisions

- Record a confirmation, not a correction: the reading at HEAD matches the ADR row (fan-in 1, fan-out 1 to `mixin_base`, 1349 B, single importer), so the candidate table is not adjusted (REQ-001, AC-001).
- Keep the record non-approval (REQ-003): the per-candidate owner approval gate and the passing `uv run lint-imports` baseline (10 kept, 0 broken) remain mandatory before any merge; `UNK-01` stays open with the owner.
- Keep the module name question open (`UNK-02`): the recommended branch is to keep the current name until the gated merge decision is made; rename without merge is out of scope.

## Alternatives considered

- Adjust the candidate table row: rejected, the counts match, and moving a confirmed row would break the ADR's snapshot semantics.
- Execute the merge: out of scope for this Plan; approval is the owner's per-candidate decision.

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Procedure

Append one paragraph after the cmdrev007 note for `agent.commands.models` (appended earlier in memo order after the memrev016 per-candidate paragraph at `:245-256`) in the Implementation References section, before the Rejected section heading at `:258`, in the same paragraph form. It records: re-verified 2026-12-21 at HEAD `4a55b0d88` with `tools/scan_import_graph.py`, matching the Plan scan `6c4f9b523`, `agent.commands.cmd_tooling` fan-in 1, fan-out 1 (`agent.commands.mixin_base`), no cycle, 1349 B, single production importer `agent.commands.registry` (`scripts/agent/commands/registry.py:37`), confirming the row above without adjusting it; the consequence list: a merge must update the mixin map line `scripts/agent/commands/registry.py:15`, the test import path `tests/agent/commands/test_agent_cmd_tooling.py:12`, and the taxonomy baseline row `tools/test_taxonomy_baseline.txt:12`; the surviving names are `_ToolingMixin` as the mixin class name and `_cmd_plan` as the handler, and the module name `cmd_tooling.py` stops matching once the file is removed; and the standing gate: per-candidate approval and `uv run lint-imports` at 10 kept, 0 broken. No existing line of the ADR is edited.

### Method

One appended paragraph; the ADR heading structure and the candidate table are untouched, so the ADR structure, reference, and document-quality gates re-run unchanged.

### Details

- The paragraph names the scan revision `4a55b0d88` as the recorded reading, following the ADR's existing convention of recording counts with their scan revision, and cites the Plan-time scan `6c4f9b523` it matches.
- The mixin map is source-docstring content, so its update belongs to a future merge, not to this Plan (Documentation Impact).

## Compatibility considerations

- No source file is moved, renamed, or changed (AC-003); the mixin map, the test import path, and the baseline row are unaffected until a future approved merge.
- The two sibling plans sharing this ADR row append their own notes later in memo order; this document does not create, read, or edit their notes.

## Security considerations

- N/A: documentation record only.

## Rollback considerations

- N/A: revert the commit; the change is one appended paragraph.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Changed ADR file | `uv run python tools/run_validation_gates.py`; `uv run python tools/check_adr_structure.py`; `uv run python tools/check_adr_reference.py` | All gates Pass; the appended note keeps the Implementation References heading structure (REQ-001, REQ-003) |
| Graph re-verification at landing commit | `uv run python tools/scan_import_graph.py agent.commands.cmd_tooling agent.commands.registry agent.commands.mixin_base` | fan-in 1, fan-out 1 (`mixin_base`), no cycle, matching the recorded note (REQ-001) |
| Import contracts | `uv run lint-imports` | 10 kept, 0 broken (REQ-003) |

## Completion criteria

- The recorded scan reading in the ADR matches the ADR row at the landing commit and names its scan revision (AC-001).
- The consequence list, including the test import path and the surviving names, is recorded in the ADR (AC-002).
- No source file is moved, renamed, or changed and no approval is written (AC-003).

## Out of Scope

- Executing any merge in the commands package, including this candidate; writing an approval (owner decision per the per-candidate gate, `UNK-01`); renaming the module without a merge (`UNK-02`).
- Plan-mode tool blocking behavior and the tool registry's safety tiers; the `/debug` and `/stats` findings in the same batch.
- `scripts/agent/commands/__init__.py`, exempt as a package-identity file; the notes belonging to plans 9 and 10.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-run the scan at the landing commit and confirm it matches the ADR row (REQ-001) | Completed | 2026-12-21 | 2026-12-21 | Re-run at HEAD `4a55b0d88`: fan-in 1, fan-out 1 (`mixin_base`), no cycle, 1349 B, matches `6c4f9b523` |
| 2 | Append the re-confirmation note with its scan revision and the consequence list (REQ-001, REQ-002) | Completed | 2026-12-21 | 2026-12-21 | Appended after the cmdrev007 note in memo order; no existing ADR line edited |
| 3 | Run the validation gates on the changed ADR file (REQ-003) | Completed | 2026-12-21 | 2026-12-21 | Gates Pass; `check_adr_structure.py` and `check_adr_reference.py` clean for this file; `lint-imports` 10 kept, 0 broken |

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
- **Requirement ID**: `REQ-001` (record the re-verified reading), `REQ-002` (record the consequence list), `REQ-003` (keep the record non-approval)
- **Source issue**: `issues/20261220-115802_cmdrev008_cmd-tooling-merge-candidate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-135224_cmdrev008_cmd-tooling-merge-candidate.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-211320
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
