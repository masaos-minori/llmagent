## Goal
Confirm the regenerated guarded table and add the one sentence stating why the removed-key guidance is kept.

## Scope
**Release unit**: N/A: not part of a release unit
In scope: the guarded block (lines 272-275 at plan time, regenerated in procedure 3) and one sentence between the `## Removed Key Migration Reference (auto-generated)` heading and the guard start comment. Out of scope: the content between the guard comments (never hand-edited) and every other section.

## Assumptions
- Decision (recommended default, resolved in the Plan): keep the removed-key hints and the generated table on the strength of the owner-approved 2026-12-06 ADR-015 amendment; an owner reversal is a Plan amendment before this procedure runs.
- Execution order: 2 (test first, then the source), 3 (regenerate), 4 (confirm the table, add the sentence), 5 (security row). The generator rewrites the manifest and the guarded block in one run; procedure 3 runs it and procedure 4 confirms and edits around the block.
- Plan Step 8b overlap judgment: no other Frozen Plan targets these files.

## Design decisions
- The sentence states the policy once: the four former keys carry a replacement hint so an operator with an older configuration is pointed to the current source; the hint is guidance only, nothing is read, migrated, or rewritten, and a removed key is rejected as an unknown key.

## Alternatives considered
N/A: the Plan fixes the approach (keep, correct at the single source, regenerate).

## Implementation
### Target file
`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Procedure
Confirm the three rows name the producer-declared field, then insert the sentence above the guard start.

### Method
`rg -n "declared by each tool" docs/23_agent/agent_08_01_configuration-loading-agent-config.md` for the rows; exact-text insertion for the sentence; run the generator once more to confirm the block is unchanged.

### Details
Insert after the heading line and before `<!-- AUTO-GENERATED: generate_reference_table.py agent-config-migration-reference -->`: `A configuration key that was removed from the schema is rejected at load as an unknown key. The four former keys below carry a replacement hint so an operator with an older configuration is pointed to the current source; the hint is guidance only, and no key is read, migrated, or rewritten.`

## Compatibility considerations
N/A: error-hint wording and documentation only; unknown-key rejection and its error prefix are unchanged.

## Security considerations
N/A: wording of an error hint and documentation only; no trust boundary or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- The table rows for `approval_dry_run_tools`, `approval_resource_keys`, and `tool_safety_tiers` name the producer-declared field and none names `config/tool_catalog.toml`.
- The sentence exists once, outside the guard comments.
- `uv run python tools/generate_reference_table.py --manifests` leaves the file unchanged; `uv run python tools/check_docs_structure.py` reports no issue.

## Completion criteria
- The block is generated and current, and the reason sentence is present once.

## Out of Scope
- Any other line of the file.
- The generator domain `agent_config_migration`, `tools/_agent_config_migration.py`, the ADR-015 lists, `schemas/contract_manifest.json`, and `tools/TOOL_DESCRIPTIONS.md`.
- `config/agent.toml`, production configuration, and `/opt/llm`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the regenerated rows and add the reason sentence | Completed | 20261219-220011 | 20261219-220011 | Edited in the 2026-12-19 batch run; generator run twice, second run changed nothing; check_contract_drift.py: No drift found. |
| 2 | Run the generator again and the docs structure checker | Completed | 20261219-220011 | 20261219-220011 |  |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/done/20261219-092850_adrclean004_removed-key-migration-table.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-212606_adrclean004_removed-key-migration-table.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-214118
- **Related target files**: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
