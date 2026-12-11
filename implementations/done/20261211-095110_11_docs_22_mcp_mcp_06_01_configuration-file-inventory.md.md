## Goal
Record the two termination-window keys of `config/git_mcp_server.toml` with their defaults, so the inventory names the keys an operator tunes (REQ-006, AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Lightweight fill: a documentation-only row.
- The Plan's evidence for this row says the inventory has a row for `config/git_mcp_server.toml`; at HEAD it has none, git appears only in the non-empty-keys rule at `docs/22_mcp/mcp_06_01_configuration-file-inventory.md:39` and in the per-server limits sentence at `:125`. This row therefore creates the git key-ownership entry the Plan assumes, which is recorded here as a Plan evidence mismatch rather than a scope change.
- The inventory's own rule at `:81` says no concrete values are duplicated for file servers; the `[dedup]` table at `:95` nevertheless records code defaults and shipped values, so this row follows the table pattern: code default plus shipped value.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — the completed policy-config-contract plan wrote the load-time rule and the remote-identity wording for this file, and the tests-docs-sync plan re-checks it after this Plan.

## Design decisions
- The entry states the accepted range, because the model row rejects a negative at load and the inventory is where a range is recorded.
- The two keys are recorded as a pair with their stage, so a reader can see which window bounds which step.

## Alternatives considered
- Extending only the per-server limits sentence at `:125`: rejected, that sentence names limits without defaults or ranges, so the negative-value rule would have no recorded home.

## Implementation
### Target file
`docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
### Procedure
Add a `config/git_mcp_server.toml` entry to the key-ownership list at `docs/22_mcp/mcp_06_01_configuration-file-inventory.md:85-87` naming `GitConfig` (`scripts/mcp_servers/git/git_models.py`), with `termination_grace_seconds` (new) and `final_wait_seconds` (new) as range 1 and above, code default 3, shipped value 3, and the negative-value rule enforced at load. Landed as an update to the entry that already exists in the `### git-mcp key ownership` subsection: both keys added to the key list at `:97`, and the rule stated as a new bullet at `:98` (positive number, code default 3.0, shipped 3.0, refused at load). (Completed)

Correction at implementation time: the Details claim that the key-ownership list names only the three file-server files at `:85-87` is stale — the git entry exists at `:97`, so this row extended it rather than adding a new entry. The rule as implemented is narrower than "negative value is rejected": `_positive_window` (`git_models.py:116-133`) accepts an int or float and rejects `bool`, returns the default for an absent key or an explicit `None` (the optional-real reading, not a contract violation), and raises `ConfigFieldTypeError` only for a value that is not greater than zero, so an explicit `0` is refused as well. Range "1 and above" is therefore stated as "must be a positive number", and the `None` case is spelled out so the row does not read as contradicting the positive-number contract paragraph at `:141`.
### Method
Keep the entry's existing shape: model name, owning module, then the keys; the two window keys are listed with the range and the stage that reports a failure, matching the style the `[dedup]` table uses for ranges.
### Details
Current text: the key-ownership list names only `config/file_read_mcp_server.toml` (`:85`), `config/file_write_mcp_server.toml` (`:86`), and `config/file_delete_mcp_server.toml` (`:87`); git appears at `:39` (non-empty `protected_branches`) and at `:125` (git `max_log_entries` is a per-server limit set in the owning file). Corrected at implementation time: those citations are from revision `31b542d65`; at current HEAD git appears at `:40` (non-empty `protected_branches`) and `:133` (`max_log_entries`), and the key-ownership list already carries a git entry at `:97` in its own `### git-mcp key ownership` subsection, so the procedure's premise that the list names only the three file-server entries does not hold.

## Compatibility considerations
Readers reach this page through the MCP task mapping in `docs/00_index.md`; the shipped values for every other key are unchanged, and no generated block is edited.

## Security considerations
N/A: documentation only; the recorded rule keeps config load as the fail-closed boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Checker | `uv run python tools/run_validation_gates.py` | Markdown, link, and generated-reference checks pass; the git entry names both keys with the documented defaults |
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Repo scan | `uv run pytest tests/ -m repo_scan` | `tools/check_docs_quality.py` reports no finding for the changed lines |

## Completion criteria
The inventory carries a git key-ownership entry with both window keys, their defaults, and the negative-value rule.

## Out of Scope
The field declarations in `scripts/mcp_servers/git/git_models.py` and the shipped values in `config/git_mcp_server.toml` (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-012449 | 20261212-012449 | Landed at :97 (existing entry extended) and new bullet :98; Details citations corrected. Stale claim: the list already had a git entry. |
| 3 | Run the validation sequence (`rules/toolchain.md`), including the `repo_scan` docs checker | Completed | 20261212-012449 | 20261212-012449 | Documentation-only row: the test step does not apply. |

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
- **Requirement ID**: `REQ-006` (the windows are configuration), AC-6
- **Source issue**: `issues/done/20261207-121307_gitreview003_git-push-timeout-reconcile.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-080921_gitreview003_git-push-timeout-reconcile.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-095110
- **Related target files**: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
