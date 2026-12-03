## Goal

Document the new Episodic retention module and its ownership boundary in the DB maintenance chapter, while `prune_old_memories` stays described as removal-pending (REQ-009, REQ-013; AC-04, AC-08).

## Scope
**Release unit**: evidence and governance

## Assumptions

- The file's existing structure is one section per maintenance area: the heading at `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md:17` covers `db/maintenance.py`, and the bullet list under it describes each function's behavior, including the retired `prune_old_memories` at `:24`.
- The new module reference must be added after `scripts/db/episodic_retention.py` exists (Plan row 7), because `tools/check_docs_consistency.py` reports file-path references to files that do not exist.
- The file is 11891 B, below `MAX_SIZE` (`tools/check_docs_structure.py:41`), and has no entry in `tools/_docs_size_exceptions.py`.
- Boundary statement means the dependency direction the import-linter contract enforces: the DB layer may not import from `agent`, `mcp_servers`, or `rag` (`.importlinter:32-38`), which is the same statement the chapter already makes for `db/maintenance.py`.

## Design decisions

- The added content states responsibility and boundary: which data the module owns, that it takes the typed configuration from the owning process, and that derived indexes are brought back in line after a run. It does not catalog functions or signatures, which `skills/DESIGN.md` Docs content policy treats as content to remove.
- `prune_old_memories` at `:24` is not rewritten and not removed: the plan keeps it removal-pending under SHARED-003, and the retired-key fence test reads the governance file's wording, so the sentence must stay truthful as a retired statement.
- The new section names the module the way the chapter already names its modules in headings, which is the file's existing style; the description attached to the heading states design intent, not a per-file one-line summary embedded in a tree or table.

## Alternatives considered

- Documenting the engine only in the boundary chapter (`db_04`): rejected, the plan assigns the module statement to this chapter, which is the one that owns maintenance operations, and moving it would leave the operations chapter stating a retired function with no replacement.

## Implementation
### Target file
`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`

### Procedure
- Add one section after the `db/maintenance.py` section (`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md:17`) for the Episodic retention module: what it owns, the protection precedence and the fail-closed decision as policy, the per-run bounds as policy consequences, and the post-run consistency consequence for the derived indexes.
- Keep the `prune_old_memories` bullet at `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md:24` worded as retired with removal pending, and state that the retention run is the supported path.

### Method

- One new section and no change to the existing bullets, the front matter, or the related-documents links.

### Details

- No numeric values are written here: the periods, batch bound, cycle bound, threshold, and recurrence step live in `config/agent.toml` (Plan row 6), which `skills/DESIGN.md` "No concrete configuration values" requires.
- The consistency statement points at the shared oracle by behavior, not by a new count helper, which is the form `tests/db/test_episodic_retention.py` (Plan row 21) asserts.
- `uv run python tools/check_docs_consistency.py --domain db` is the checker for the file-path reference and the directory-listing completeness, so the module path must exist before the section is added.

## Compatibility considerations

- Existing bullets are unchanged; the addition is additive, so the DB-domain consistency checks stay green.
- The chapter's front matter `related:` list is unchanged, since the referenced documents do not change.

## Security considerations

N/A: documentation only.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| DB docs consistency | `uv run python tools/check_docs_consistency.py --domain db` | Pass (the referenced module exists) |
| Content policy and structure | `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_structure.py` | No new finding |

## Completion criteria

The chapter names the retention module with its responsibility and dependency boundary, states the policy without numeric values, keeps `prune_old_memories` as a retired statement, and the DB-domain checks report no finding.

## Out of Scope

- The engine implementation (Plan row 7) and its public export (Plan row 8).
- The event-type taxonomy and the memory-side policy statement, which are Plan row 29.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the module section and keep the retired bullet | Completed | 20261203-144755 | 20261203-144755 | Step 1 executed. A new numbered subsection 6.1 names the module in the heading form the chapter already uses, states what it owns, the protection precedence and the fail-closed decision as policy, the per-run bounds as policy consequences, and the post-run consistency consequence for the derived indexes. The retired prune_old_memories bullet is unchanged except for stating that the retention run is the supported path. The subsection is numbered 6.1 rather than a new top-level number so the existing 7 and 8 headings are not renumbered, following the chapter's existing 8.1 subsection form. |
| 2 | Run the DB-domain consistency, content-policy, and structure gates | Completed | 20261203-144755 | 20261203-144755 | Step 2 executed. check_docs_consistency --domain db reports no finding, so the file-path reference resolves, and check_docs_structure and check_docs_content_policy pass. No numeric value is written in the new section. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The file-path reference cannot be added before `scripts/db/episodic_retention.py` exists (Plan row 7) | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-009`, `REQ-013` (the DB chapter statement for the new module and the retired path)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`
