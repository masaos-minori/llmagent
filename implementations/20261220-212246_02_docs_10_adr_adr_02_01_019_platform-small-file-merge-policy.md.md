## Goal

Record the `ADR-019` status of `scripts/agent/commands/mixin_base.py` in the ADR's Implementation References — outside the candidate rule at fan-in 7, base not mergeable into any mixin — with the scan count at the landing commit, and note fan-in 8 only as the consequence of the `cmdrev004` recommended branch, not as the landing count (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

Frozen row 2 of `plans/20261220-140136_cmdrev010_mixin-base-helper-claim.md`. One file is modified: this ADR, one appended paragraph in the Implementation References section. The Plan has no test row, so this is the second of the two documents of the pass (row 1 is document seq 01).

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `e15baa8d7`: the candidate rule is `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:73-76`, and the ADR names `mixin_base` nowhere, confirming the Plan's statement that the module has no candidate row because it is outside the rule (checked 2026-12-20).
- Graph at HEAD matches the Plan's scan revision `bc8a76223`: `agent.commands.mixin_base` fan-in 7, no cycle; the seven producers are `cmd_config_display.py`, `cmd_config_stats.py`, `cmd_context.py`, `cmd_debug.py`, `cmd_mcp.py`, `cmd_session.py`, `cmd_tooling.py`. Fan-in 8 applies only if the `cmdrev004` recommended branch lands in code, which is recorded as a consequence, not as a current count (AC-003).
- No test pins the ADR's candidate content (no `ADR-019` match under `tests/`); the ADR-file-count pins are content-insensitive, so appending one paragraph does not move a pin. The 30-day churn for the ADR file is 2 at HEAD, not the recorded 1; the second commit added the memrev016 re-verification note after this Plan's evidence revision, which does not affect the claim.
- The appended note follows the form already in the ADR after the candidate table (the memrev016 per-candidate paragraph at `:245-256`): scan revision, counts, then the consequence. The note is appended after the existing per-candidate notes, before the Rejected section heading at `:258`, so no existing line of the ADR is edited.
- Cross-plan overlap judgment (Step 8b): the ADR row is shared with the four Plans archived earlier in this batch (`memrev016` already written; `cmdrev007`, `cmdrev008`, `cmdrev009` notes pending execution); judged compatible, each appends its own per-module note in memo filename order, this Plan last among them, and this note must not edit another plan's note.

## Design decisions

- Record the status as outside the candidate rule rather than as a candidate row: fan-in 7 exceeds one production importer, so no approved-candidate or rejected row applies; the record keeps the "base not mergeable into any mixin" statement the Plan requires (REQ-003).
- Keep the record non-approval: the per-candidate gate is not reached because the module is outside the rule; no approval is written (AC-003 scope).

## Alternatives considered

- Record fan-in 8 as the count: rejected, the `cmdrev004` recommended branch has not landed in code; the count recorded at the landing commit is 7, and 8 appears only as the stated consequence of that branch (AC-003).

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Procedure

Append one paragraph after the existing per-candidate re-verification notes (last is memrev016 at `:245-256` at HEAD `e15baa8d7`) in the Implementation References section, before the Rejected section heading at `:258`, in the same paragraph form. It records: `agent.commands.mixin_base` has no candidate row because it is outside the candidate rule; re-verified 2026-12-20 at HEAD `e15baa8d7` with `tools/scan_import_graph.py`, fan-in 7, no cycle, 823 B, matching the Plan's scan revision `bc8a76223`; the base is not mergeable into any mixin; and fan-in 8 is noted only as the consequence of the `cmdrev004` recommended branch, not as the landing count. No existing line of the ADR is edited.

### Method

One appended paragraph; the ADR heading structure and the candidate table are untouched, so the ADR structure, reference, and document-quality gates re-run unchanged.

### Details

- The paragraph names both readings: the recorded scan revision `bc8a76223` and the landing-commit re-check at `e15baa8d7`, following the ADR's convention of recording counts with their scan revision.
- The consequence figures are introduced with a conditional ("applies only if the decision lands") so the paragraph cannot be read as a current count.

## Compatibility considerations

- No source file is moved or changed by this document; the docstring correction is row 1's document (seq 01) in the same pass, and the commands suite stays green there (AC-004).
- The four earlier sibling plans' notes in this section are not read or edited by this document.

## Security considerations

- N/A: documentation record only.

## Rollback considerations

- N/A: revert the commit; the change is one appended paragraph.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Changed ADR file | `uv run python tools/run_validation_gates.py`; `uv run python tools/check_adr_structure.py`; `uv run python tools/check_adr_reference.py` | All gates Pass; the appended note keeps the Implementation References heading structure (REQ-003) |
| Graph re-verification at landing commit | `uv run python tools/scan_import_graph.py agent.commands.mixin_base` | fan-in 7, matching the recorded status (REQ-003, AC-003) |

## Completion criteria

- The `ADR-019` status recorded for this module matches the scan count at the commit the change lands in (AC-003).
- Fan-in 8 appears only as the stated consequence of the `cmdrev004` recommended branch, not as a current count (REQ-003).

## Out of Scope

- The module docstring and class docstring rewrite (row 1, document seq 01); any merge of `mixin_base.py` or of the mixins that inherit it.
- The `cmdrev004` `TokenDisplay` dependency decision itself, including its base-free branch; the output-port contract in `scripts/agent/output_port.py`.
- The notes belonging to plans `memrev016`, `cmdrev007`, `cmdrev008`, and `cmdrev009`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | N/A: no refactoring; the docstring state was verified at the evidence revision (Plan Phase 1, row 1's concern) | N/A | — | — | N/A: preparation step |
| 3 | Append the `ADR-019` status record with its scan count and the conditional fan-in 8 consequence (REQ-003) | Pending | — | — | Same paragraph form as the existing per-candidate notes; no existing ADR line is edited |
| 4 | Run the validation gates on the changed ADR file and re-run the scan at the landing commit (REQ-003) | Pending | — | — | ADR structure, reference, and document-quality gates; scan must report fan-in 7 at the landing commit |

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
- **Requirement ID**: `REQ-003` (record the `ADR-019` status with the scan count and the conditional consequence)
- **Source issue**: `issues/20261220-115804_cmdrev010_mixin-base-helper-claim.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-140136_cmdrev010_mixin-base-helper-claim.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-212246
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
