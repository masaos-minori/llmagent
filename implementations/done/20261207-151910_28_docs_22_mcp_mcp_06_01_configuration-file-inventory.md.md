## Goal
Record that the shell server configuration section has a declared key set and that unknown keys are rejected, and that defaults apply only when a key is absent (REQ-009).

## Scope
**Release unit**: fail-closed posture set
One source Markdown document, the configuration documentation source. Documentation-only.

## Assumptions
- The existing shell sandbox note (`docs/22_mcp/mcp_06_01_configuration-file-inventory.md:126-131`) is correct and is not rewritten; the missing statement is the declared-key-set behavior for the shell section.
- `reject_unknown_keys` and `RULE_UNKNOWN_KEY` come from `scripts/shared/config_field_types.py:262` and are used today for `_MCP_SERVER_KEYS` (`scripts/shared/mcp_config.py:410`); the shell declared key set is added by row 3, which this document describes.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` rejects Migration Notes wording inside an active section.
- The Plan-level gate recorded in the Notes cells.

## Design decisions
- Add one paragraph to the Configuration Value Ownership section: the shell section's key set is declared, an unknown key is rejected, and an explicit invalid value is a contract violation rather than a value that falls back to a default.
- Keep the document's existing convention that default values live in the models and config files, not in the document, so the paragraph names the behavior and the source module, not the values.

## Alternatives considered
- List every shell key in the document: rejected, because the document explicitly does not own default values, and a value list would drift against the config files.

## Implementation
### Target file
`docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
### Procedure
1. Add the declared-key-set and unknown-key-rejection statement for the shell section in the Configuration Value Ownership section (`docs/22_mcp/mcp_06_01_configuration-file-inventory.md:118-125`).
2. State that defaults apply only to an absent key, and that an explicit `0`, empty, negative, or `None` value is refused as a contract violation.
3. Point to `scripts/mcp_servers/shell/shell_models.py` as the source of the shell key set and to `scripts/shared/config_field_types.py` as the shared validator, following the document's existing source pointers.

### Method
Prose addition in an existing section; no table change, so the table-format rules apply unchanged.

### Details
- Executed 2026-12-08. One paragraph was added to the Configuration Value Ownership section: the declared key set `_SHELL_CONFIG_KEYS` plus the `dedup` and `control` tables the shared server layer reads, `reject_unknown_keys()` by name, absent-key-only defaults, and the contract-violation cases for the positive-number and non-empty fields, including the fields that still allow an empty value. No default values are listed beyond the contract categories, per the document's existing ownership rule. Gate results: `check_docs_quality.py`, `check_docs_consistency.py --domain mcp`, `check_docs_content_policy.py --strict`, and `check_docs_structure.py` report no finding for this file.
- The document's Keywords section is not extended for a single sentence; `check_docs_structure.py` checks the Keywords section presence, not its contents.
- The file stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The statement describes the behavior row 3 implements and the test row 15 pins, so the document and the code land in the same release unit.
- No generated block in this file, so `generate_reference_table.py --check` reports no drift from this row.

## Security considerations
- A silent default is a policy bypass: an operator who sets `max_timeout_sec = 0` expecting a refusal gets the default instead, which is what the statement closes (REQ-009, AC-7).

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/generate_reference_table.py --check`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The configuration documentation source states the shell section's declared key set, unknown-key rejection, and absent-key-only defaults (REQ-009, AC-7).

## Out of Scope
- The comment rewrite in `config/shell_mcp_server.toml` (row 11).
- The reason-code vocabulary and the fail-closed list (`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, row 29).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: the declared-key-set paragraph added with the absent-key-only rule and the contract-violation cases; docs quality, consistency, content-policy, and structure gates pass. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed; documentation-only row, no test. Executed 2026-12-08: the declared-key-set paragraph added with the absent-key-only rule and the contract-violation cases; docs quality, consistency, content-policy, and structure gates pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - Plan-level gate, owner chose to proceed. Executed 2026-12-08: the declared-key-set paragraph added with the absent-key-only rule and the contract-violation cases; docs quality, consistency, content-policy, and structure gates pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | Gated: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md phase all - this row is the documentation change. the documentation change this row describes; docs gates pass (2026-12-08). |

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
- **Requirement ID**: REQ-009 (declared key set, unknown-key rejection, absent-key-only defaults)
- **Source issue**: `issues/20261202-145115_shellmcp001_shell-fail-closed-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-022245_shellmcp001_shell-fail-closed-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-151910
- **Related target files**: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
