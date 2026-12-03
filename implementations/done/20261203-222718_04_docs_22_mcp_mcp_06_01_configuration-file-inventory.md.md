## Goal

Add File server configuration key ownership entries to the configuration inventory document (REQ-004, key ownership without copied values).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- UNK-02: the full File key set is enumerated from the three config models at implementation time (`scripts/mcp_servers/file/read_models.py`, `write_models.py`, `delete_models.py`); report any key not proven rather than guessing.
- The TOML files remain the value authority; the inventory documents ownership and rules, not values.

## Design decisions

- Entries name the owning TOML, the validating code model, validation rules, and restart behavior; no concrete values are duplicated.

## Alternatives considered

- N/A: docs-only addition.

## Implementation
### Target file
`docs/22_mcp/mcp_06_01_configuration-file-inventory.md`

### Procedure
- Add a File server key ownership section; the current file lists only the `config/` directory contents (lines 72-76) with no File key entries.

### Method
- For each key defined by `FileReadConfig`, `FileWriteConfig`, `FileDeleteConfig`, record: owning TOML (`config/file_read_mcp_server.toml`, `config/file_write_mcp_server.toml`, `config/file_delete_mcp_server.toml`), the validating model, validation rules, and the restart behavior.
- At minimum cover `allowed_dirs` and `max_write_bytes`; enumerate the rest from the models.

### Details
- Do not copy concrete values; the TOMLs are the authority (issue constraint, `skills/DESIGN.md` Docs content policy).

## Compatibility considerations

- N/A: docs-only change.

## Security considerations

- N/A; allowed-directory paths are sensitive values and must not be copied into the document.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_security_validation.py` passes; key names match the models.
- `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/run_validation_gates.py`; no findings.

## Completion criteria

- Every enumerated File key has a named owner, validation rule, and restart behavior with no duplicated defaults; checkers report no findings (AC-3).

## Out of Scope

- Key sets of non-File servers; value tables; the combined `22_mcp_all` document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261203-231741 | 20261203-231826 | Files: docs/22_mcp/mcp_06_01_configuration-file-inventory.md; File server key ownership subsection added under Layer 2; all model keys enumerated (UNK-02 resolved) |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261203-231826 | 20261203-231826 | run_validation_gates fast Pass; check_docs_consistency --domain mcp Pass; targeted tests 50 passed |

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
- **Requirement ID**: `REQ-004` (File configuration key ownership)
- **Source issue**: `issues/20261130-093456_filemcp004_file-posture-config-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-161710_filemcp004_file-posture-config-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-222718
- **Related target files**: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
