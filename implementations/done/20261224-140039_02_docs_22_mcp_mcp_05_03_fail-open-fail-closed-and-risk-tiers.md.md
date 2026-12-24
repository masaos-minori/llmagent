## Goal
State the shell and git posture checks that the table omits (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- One paragraph after the sentence `The table covers the security-boundary settings ...`.

## Assumptions
- Read the target passage and its owner document before editing.

- The Plan was frozen and its evidence re-verified at HEAD b85a53c50.

## Design decisions
- Minimal edit confined to the passages named in Procedure.

## Alternatives considered
- Listing all 17 required check ids in `mcp_05_03`: rejected in the Plan Design (outside the table's stated scope).

## Implementation
### Target file
`docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`

### Procedure
- Insert a paragraph naming the four shell-mcp checks `server.sandbox_contract`, `server.sandbox_option_support`, `server.sandbox_version_policy`, and `server.capability_support`: they are driven by the declared isolation contract and values observed from the backend, not by a configuration setting; `server.sandbox_contract` is `failed` with `contract_version_unsupported` when the declared contract is not self-consistent; the other three are `not_applicable` when their value was not observed and `failed` with the state code when an observed value violates the contract.
- In the same paragraph name the two git-mcp checks `server.read_only_mode` (`not_applicable` when `read_only` is true, `ok` otherwise) and `server.protected_branch_config` (`ok` when the protected-branch rule is installed; `failed` with `dependency_unreachable` when no repository state source is wired); they report guard state, not a setting.

### Method
- Insert with Edit anchored on the sentence that begins `An empty capability-gating allowlist`; cite `scripts/mcp_servers/shell/shell_service_static_helpers.py` and `scripts/mcp_servers/git/git_security.py` as the producers.

### Details
- Do not edit the table rows.

## Compatibility considerations
- Documentation only; no identifier, anchor, or numbered heading changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/22_mcp/*.md"`
- `uv run python tools/check_docs_consistency.py --domain mcp`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The paragraph names all six check ids with the results read from the producers.

## Out of Scope
- The table and other chapters.

- Any file not named as a target of the Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | done |
| 2 | Run the validation checks named in the Validation plan | Completed | — | — | done |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-133844_mcpdoc001_mcp-docs-three-corrections.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134745_mcpdoc001_mcp-docs-three-corrections.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-140039
- **Related target files**: `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`
