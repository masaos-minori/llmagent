## Goal
Describe the one path normalization and the stages that read it, and the canonical remote-identity comparison, in the access-control document (REQ-002, one normalization; REQ-003, identity comparison).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Documentation is current-specification-only English; the task mapping in `docs/00_index.md` "Document References by Task" names this document for the MCP security model.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): none recorded for this row.

## Design decisions
- The document states the fail-closed rule once and names the four stages that read the same value, instead of restating the rule per stage.

## Alternatives considered
N/A: documentation-only row.

## Implementation
### Target file
`docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`
### Procedure
Add the load-time normalization rule and the remote-identity comparison, and record the accepted remote forms as the decision: `https://` and `ssh://` accepted, `file://` and local paths refused at authorization.
### Method
State the decision as a rule with its reason (a local path can point outside `allowed_repo_paths`), not as a code description.
### Details
Current text describes the allowlist check without naming a single normalization owner.

## Compatibility considerations
No generated guard block is edited.

## Security considerations
The recorded decision keeps remote authorization fail closed for unsupported forms.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md` | Checker | `uv run python tools/run_validation_gates.py` plus the `repo_scan` docs checker | Markdown, link, and generated-reference checks pass |

## Completion criteria
The document names one normalization, the stages that read it, and the accepted remote forms.

## Out of Scope
The condition-code vocabulary and the schema-generation rules (other rows of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-160020 | 20261211-160020 | Rewrote the git-mcp allowlist section to name the single normalization owner (repository_state.py::normalize_path()), state the load-time rule once (~ expanded at load, relative/non-canonical, duplicate, and nonexistent entries refused at load, error names the field path and the rule and never the value), and name the four stages that read the stored canonical value without re-normalizing it (config load, security posture, tool-availability report, request-time containment). Added an allowed_remote_urls (git-mcp) subsection under Repository Control with the canonical-identity comparison as a rule and the recorded decision (https:// and ssh:// accepted; file:// and a schemeless local path refused) with its reason (a local path can point outside allowed_repo_paths). Verified against source: git_models._canonical_roots, git_security._resolve_repo_path + is_within_allowed_paths, git_server._build_security_posture and _git_tool_availability, format_output.remote_identity. The old text did not name a normalization owner, as the Details claimed. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261211-160020 | 20261211-160020 | `tools/check_docs_quality.py` plus the `repo_scan` docs checker. check_docs_quality.py, check_docs_structure.py on the changed file, check_docs_content_policy.py --strict, check_docs_consistency.py --domain mcp, and generate_reference_table.py --check all pass; the fast run_validation_gates.py run passes. No condition-code or schema wording is added here (Out of Scope). |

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
- **Requirement ID**: `REQ-002` (one path normalization), `REQ-003` (canonical remote identity)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`
