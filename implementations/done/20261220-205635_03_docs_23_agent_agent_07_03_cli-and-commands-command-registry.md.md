## Goal

Update the hand-maintained `[usage]` row so the documentation names only error kinds the command layer produces, after the never-raised `CommandParseError` is removed (REQ-004); the derived artifacts change only through regeneration.

## Scope
**Release unit**: decision, the two source removals, the docs row, and the two tests

Frozen row 3 of `plans/20261220-133103_cmdrev006_command-parse-error-unused.md`. One file is modified: this documentation file, one prose row. Its test is the row 5 scan test, which is named by rows 1 and 3, so it does not qualify as a companion of this row and has its own document in this pass; all rows land in one commit per the Issue's instruction.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source at HEAD `345ed8980`: the `[usage]` row is `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:83`, confirmed by the citation check on 2026-12-20; the file carries no generated-block guard, so the row is hand-maintained prose and the edit is legitimate.
- The row stays at behavior level: it states what the operator sees as `[usage]`; the wording keeps "validation/parse error" because a parse failure is raised as `CommandValidationError` per the batch decision, so only the removed class name changes.
- The generated reference row `docs/23_agent/agent_14_reference-api-subpackages-generated.md:47` and the manifest entry `registry/manifests/agent_api.yaml:84-88` (the name and signature lines are `:86-87`) lose the class through `tools/generate_reference_table.py --manifests`, not hand edits; the drift check `--check` confirms.
- The docs-side absence is pinned by the row 5 scan test through `find_retired_name_hits_in_docs`, which skips lines accepted by `is_historical_line`; this Plan's and the procedures' own citations of the removed name are outside the scan roots, so they are allowed by the pattern.

## Design decisions

- Execute the recommended removal branch (`REQ-001`): the row lists only classes with a raise site, matching the registry rendering list in row 2.

## Alternatives considered

- Keep the class name in the row with a note: rejected, `skills/DESIGN.md:76` forbids treating dead code as active behavior, and the documentation claim would be unsatisfiable.

## Implementation
### Target file
`docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`

### Procedure

Rewrite line `:83`: drop `CommandParseError` from the error-kind list; the row becomes `- `[usage]` — emitted by `CommandRegistry` via `OutputPort.write_validation_error` for a command-domain validation/parse error (`CommandValidationError`, `CommandDispatchError`, and subclasses such as `UnknownSubcommandError`).` No other line changes.

### Method

One prose row edit; no other documentation content quotes the removed name, so the documentation-consistency check is a re-run, not a change.

### Details

- The generated artifacts are regenerated in the same commit as the code change (`tools/generate_reference_table.py --manifests` then `--check`), per the Plan's Phase 4; no hand edit is permitted on either file.

## Compatibility considerations

- `tools/check_docs_consistency.py` commands-domain check is re-run; no documentation quality gate counts this row, so no pinned count is affected (checked 2026-12-20).
- The row 5 scan test asserts the post-removal docs state, so this row must land in the same commit as the removals (release unit).

## Security considerations

- N/A: documentation prose change only.

## Rollback considerations

- N/A: revert the commit; the docs row lands with the removals and tests as the Plan's release unit.

## Validation plan

| Check | Command | Expected |
|---|---|---|
| Derived-artifact regeneration | `uv run python tools/generate_reference_table.py --manifests` then `--check` | Passes; the class row disappears through regeneration, no hand edits (REQ-004, T-4) |
| Documentation consistency | `uv run python tools/check_docs_consistency.py` | Green; the row names only produced error kinds (REQ-004, T-2) |
| Full gates | `uv run python tools/run_validation_gates.py` | Passes (REQ-006) |

## Completion criteria

- The docs row `:83` lists only error kinds with a raise site, at behavior level (AC-4).
- The regenerated reference row and manifest no longer name the removed class (AC-4).

## Out of Scope

- `scripts/agent/commands/exceptions.py` (row 1, document seq 01), `scripts/agent/commands/registry.py` (row 2, document seq 02), and both test files (rows 4, 5).
- Hand-editing the generated reference table or the manifest; the canonical-source registration of the command documentation (`MCP-003`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `[usage]` docs row per Implementation > Procedure (REQ-004) | Completed | 20261220-235311 | 20261221-000143 | Decision recorded in the Plan's Design section (`REQ-001`) before this step executes; row `:83` rewritten, no other line changed |
| 2 | Tests per Validation plan | N/A | — | — | N/A: this row's test is the row 5 scan test, which is not a companion (named by two rows) and has its own document |
| 3 | Run the validation sequence (`rules/toolchain.md`) including the gates named in the Validation plan | Completed | — | 20261221-000143 | Regeneration: `generate_reference_table.py --manifests` rewrote `registry/manifests/agent_api.yaml` and the guarded block of `agent_14`, which now omit the class; `--check` green; docs quality, structure, content-policy, consistency-domain agent pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A: this document is the documentation change; derived artifacts are regenerated by the tool, not hand-edited |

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
- **Requirement ID**: `REQ-004` (docs row lists only produced error kinds; derived artifacts regenerated)
- **Source issue**: `issues/20261220-114231_cmdrev006_command-parse-error-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-133103_cmdrev006_command-parse-error-unused.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-205635
- **Related target files**: `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`
