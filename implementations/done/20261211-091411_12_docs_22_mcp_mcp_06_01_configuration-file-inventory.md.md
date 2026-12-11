## Goal
Record the config-load validation rule for `allowed_repo_paths` and the wording of the remote list in the configuration inventory (REQ-001, load-time rule; REQ-003, remote-list wording).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Documentation is current-specification-only English; the inventory row for `config/git_mcp_server.toml` is the place the load-time rule belongs.
- `conf.d/git-mcp` carries comments only and no policy value, so it is read, not edited, and needs no inventory row change (the Plan's UNK-03 resolution).
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency with the push-verification plan on the same inventory row.

## Design decisions
- The inventory states which stage reports the failure (config load), so an operator sees the stage the rule belongs to.

## Alternatives considered
N/A: documentation-only row.

## Implementation
### Target file
`docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
### Procedure
Add the load-time rule (absolute, canonical, no duplicates, must exist) and align the remote-list wording with the canonical-identity comparison.
### Method
State the `~` handling as the recorded rule: a `~` entry is canonicalized at load, and a relative or duplicate entry fails at load.
### Details
Current inventory text does not name a load-time validation stage for roots.

## Compatibility considerations
No generated block is edited; the shipped values are unchanged.

## Security considerations
The rule keeps config load as the fail-closed boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` | Checker | `uv run python tools/run_validation_gates.py` plus the `repo_scan` docs checker | Markdown, link, and generated-reference checks pass |

## Completion criteria
The inventory names the load-time rule, the stage that reports it, and the remote-identity wording.

## Out of Scope
The condition-code vocabulary and the schema-generation rules (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-160408 | 20261211-160408 | The inventory had no row for config/git_mcp_server.toml, as the Details claimed, so this row added a git-mcp key-ownership subsection under Layer 2: the key set GitConfig owns, and the load-time rule stated as the stage that reports it (absolute and already canonical, no duplicate of an earlier entry, must exist at load, a leading ~ canonicalized at load; the failure names the field path and the rule, never the value; the stored canonical form is what posture, availability, and request time read). Aligned the remote-list wording with the canonical-identity comparison and added the mcp_05_01 related entry for the links this row uses. Verified against GitConfig and GitConfig.from_dict/_canonical_roots; conf.d/git-mcp carries comments only (UNK-03), so it was read and not edited, and no shipped value changed. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261211-160408 | 20261211-160408 | `tools/check_docs_quality.py` plus the `repo_scan` docs checker. check_docs_quality.py, check_docs_structure.py on the changed file, check_docs_content_policy.py --strict, check_docs_consistency.py --domain mcp, generate_reference_table.py --check, and the fast run_validation_gates.py pass. No generated block is edited. |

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
- **Requirement ID**: `REQ-001` (load-time root validation), `REQ-003` (canonical remote identity)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
