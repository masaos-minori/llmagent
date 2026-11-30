## Goal

Record the decision in the ADR that owns the obligation (REQ-001, the approval of the extended scope; REQ-002, the invariant text and its evidence): name `git_add` and `git_commit` in INV-03, cite the HEAD-destination cases in the `### Automated Tests` row, close the Known Deviations entry, and add the task-level approval bullet.

## Scope
**Release unit**: decision record with its derived outputs

Plan row 3, Phase 2. Runs after procedure 01, because the `### Automated Tests` row cites node ids that must exist for `check_adr_invariant_matrix.py`.

## Assumptions
- The approval is recorded as a task-level approval decision with no reviewer name and no date (AC-1); no existing ledger entry covers ADR-012 INV-03, so no ledger reference may be written — `check_adr_structure.py` rejects a pending bullet that cites no existing ledger entry, which is why the bullet is written as a recorded approval, not as a pending-amendment form.
- The Invariant number stays INV-03, so the index row is edited in place (procedure 05) and no new matrix row appears.
- Wording must not imply that `git_add`/`git_commit` gain a command-specific guard, which Decision Detail #4 (`:57`) says they do not have: the extension is the same destination rule applied to the branch they change.
- The body citations must be covered by the index row that names INV-03, so this document and procedure 05 land in the same release unit.

## Design decisions
- `## Known Deviations` becomes `Not applicable` and the MCP-005 bullet is deleted, in the same change as the ledger entry removal in procedure 04, which is what `check_known_deviation_sync.py` (`GV-022`) requires.

## Alternatives considered
- A new Invariant (INV-11): rejected by the Plan, it splits one mechanism across two invariants and needs a new matrix row and manifest row.
- An Approval Ledger entry: rejected, Part 5 records pending approvals and this decision is approved.

## Implementation
### Target file
`docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`

### Procedure
- INV-03 (`:132`): add `git_add` and `git_commit` to the tools the protected-branch rule covers, stated as the branch the operation changes.
- `### Automated Tests` INV-03 row (`:169`): add the two node ids procedure 01 creates and `TestHeadDestinationProtection` from `tests/mcp_servers/git/test_repository_state.py`.
- `## Known Deviations` (heading `:181`, bullet `:183`): replace the bullet with `Not applicable`.
- `### Approval Record` (`:196-205`): append one task-level approval bullet naming this Plan.

### Method
- The row's existing citations stay; only the new node ids are appended, in the row's existing citation style (full repository path plus `::` node id).
- The approval bullet records the decision, its date as a decision record, and the Plan path; it names no individual reviewer and no approval date.

### Details
- Do not write code detail (symbol names, file paths of implementation) or configuration values such as branch names into the ADR text; the rationale is the destination rule, already described in Decision Detail #4 and in `docs/22_mcp/mcp_04_05_git.md`.
- The file is 26277 B against the 32768 B docs limit, so no size exception entry is needed.

## Compatibility considerations
Three pre-commit hooks read this file (`check_adr_structure.py`, `check_adr_invariant_matrix.py`, `check_known_deviation_sync.py`); none of them changes behavior here.

## Security considerations
N/A: documentation of an existing enforcement, no behavior change.

## Rollback considerations
N/A: revert the commit — the ADR edit must revert together with procedure 04's entry removal.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_known_deviation_sync.py`.
- `rules/tool-gates.md` docs rows: `check_docs_quality.py`, `check_docs_structure.py`, `check_docs_content_policy.py`, `check_docs_japanese.py`, `check_docs_consistency.py --domain mcp`.

## Completion criteria
`## Known Deviations` reads `Not applicable`, INV-03 names the five write tools, the `### Automated Tests` row cites the HEAD-destination cases, the approval bullet exists and cites this Plan, and the three ADR checkers report no finding.

## Out of Scope
No change to Decision Details, to the Invariant numbering, to `config/adr_authority.toml`, or to the governance ledger entry (procedure 04); no test change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the four edits to the ADR | Pending | — | — | |
| 2 | Run the ADR checkers and the docs gates named above | Pending | — | — | |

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
- **Requirement ID**: `REQ-001` (record the approval decision), `REQ-002` (invariant text and its verification evidence)
- **Source issue**: `issues/20261130-092947_adrr018_mcp005-head-protection-scope.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261130-184047_adrr018_mcp005-head-protection-scope.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-210826
- **Related target files**: `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
