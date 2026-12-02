# Implementation Procedure: docs/22_mcp/mcp_01_tool_ownership_matrix.md

## Goal
- Rewrite the hand-authored ownership table rows (`:26`, `:27`, `:35`, `:36`, `:40-43`) and the hand-authored
  vocabulary definitions after the table (`:61`, `:62`, `:64`, `:68`) so effective risk is attributed to the
  producer-declared `agent_safety_tier` instead of a configuration map (`REQ-002`: single risk source; `REQ-007`:
  hand-authored rows only). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02. `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so each cited line was re-checked against current source.
- `:62`, `:64`, `:68` were not enumerated by the Issue but carry the same defect class and are outside the
  `AUTO-GENERATED` guard block (`:84-99`), so AC-001 cannot hold without rewriting them (Plan correction).
- The rewrite changes risk values, not only wording: with the declared tier as the single source, rows for tools
  whose tier maps to `none` (`:26` file write tools, `:40` GitHub `WRITE_SAFE` tools) can no longer claim `medium`,
  and rows for `WRITE_DANGEROUS` tools state `medium` plus the surviving escalation conditions. Values are taken
  from `_TIER_TO_RISK` (`scripts/agent/tool_policy.py:78-83`) and the verified declared tiers.
- The row-level tier values are as declared in the producers: file write tools `WRITE_SAFE`
  (`scripts/mcp_servers/file/write_tools.py:34`, `:52`, `:70`, `:88`), `delete_file`/`delete_directory`
  `WRITE_DANGEROUS` (`scripts/mcp_servers/file/delete_tools.py:35`, `:53`), `git_add`/`git_commit` `WRITE_SAFE`
  (`scripts/mcp_servers/git/git_tools.py:189`, `:219`), `git_checkout`/`git_pull`/`git_push` `WRITE_DANGEROUS`
  (`scripts/mcp_servers/git/git_tools.py:257`, `:295`, `:333`), GitHub write tools `WRITE_SAFE`
  (`scripts/mcp_servers/github/tools_repository.py:121`, `scripts/mcp_servers/github/tools_issues.py:136`) and
  `WRITE_DANGEROUS` (`scripts/mcp_servers/github/tools_pull_requests.py:138`, `:171`, `:187`,
  `scripts/mcp_servers/github/tools_file.py:107`, `:124`, `:140`).
- The `AUTO-GENERATED` Server Port & Tool Reference block (`:84-99`) is not edited; the rows above it are
  hand-authored and editable (AC-004).

## Design decisions
- Name the declared tier as the risk source and defer the evaluation order to the canonical policy document
  `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` instead of restating the order in this matrix.
- Escalation is named as a condition, not as a rule table: protected-path escalation
  (`scripts/agent/tool_policy.py:315-345`) and high-risk-branch escalation (`scripts/agent/tool_policy.py:346-372`)
  apply only to tools whose tier maps above `none`.

## Alternatives considered
N/A: wording rewrite with no design alternative; the single-risk-source contract is fixed by `REQ-002`.

## Implementation
### Target file
`docs/22_mcp/mcp_01_tool_ownership_matrix.md`

### Procedure
- Rewrite the approval column of the hand-authored rows `:26`, `:27`, `:35`, `:36`, `:40-43` so each states the
  risk derived from the tool's declared tier, with the escalation condition named where the row previously claimed
  a rule-based level.
- Rewrite `:61` so the tier vocabulary names the declared `agent_safety_tier`; rewrite `:62` so approval risk comes
  from the tier mapping only; rewrite `:64` so no per-tool rule entry is described as raising a tool above its tier
  default and the "reflects `config/agent.toml`" claim is replaced by the deferral to the canonical policy document;
  rewrite `:68` so the approval flow names `classify_risk()` and no `cfg.approval` map.

### Method
- Read `scripts/agent/tool_policy.py:453-476` and `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`
  (read only, must not change) for the contract the rewritten rows must defer to.
- Confirm the row shape stays a table row and the definitions stay bullet or paragraph lines, so
  `check_docs_content_policy.py` does not read the text as a config-file inventory correspondence entry or a
  default-value restatement.
- `scripts/agent/config_dataclasses.py:296-303` is the evidence that `ApprovalConfig` has no field for either map;
  it is a reference, not a target.

### Details
- Keep the `Fail-safe:` wording where the row already carries it; do not add a mapping table to this file.
- Do not write any path-key name as a live config key; the removal history stays in the migration mapping rows
  (`REQ-006`).

## Compatibility considerations
- `tests/tools/test_generate_reference_table.py` reads the manifest and the guarded block only; the hand-authored
  rows are not generated, so the test is unaffected (`REQ-008`).

## Security considerations
N/A: documentation text only; no trust-boundary or approval behavior change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check` — reports no manifest-vs-block drift, and the edit stays
  outside `:84-99` (AC-004).
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict`,
  `uv run python tools/check_docs_consistency.py --domain mcp` — pass on the changed file (AC-002).
- `uv run pytest tests/tools/test_generate_reference_table.py` — pass unchanged (row's Related Tests).
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/22_mcp/mcp_01_tool_ownership_matrix.md` returns nothing after
  the rewrite, and `rg -n "cfg\.approval\.(tool_safety_tiers|approval_risk_rules)" docs/` returns nothing (AC-001).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/tool-gates.md`, REQ-008).

## Completion criteria
- No row or definition in this file presents either key as a live input, and every stated risk level follows from
  the declared tier mapping plus the named escalation conditions (AC-001, AC-004).
- The generated block is byte-identical and the deferral to the canonical policy document remains (AC-002).

## Out of Scope
- The `AUTO-GENERATED` block `:84-99` (`REQ-007`).
- `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` and the migration mapping rows (read only,
  `REQ-006`).
- `scripts/agent/config_dataclasses.py` (row 1 of the Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-190735 | 20261202-190824 | hand-authored rows and definitions only Files: docs/22_mcp/mcp_01_tool_ownership_matrix.md |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | 20261202-190824 | 20261202-190916 | includes `generate_reference_table.py --check` all named checkers pass on the changed file; generate_reference_table --check no drift; named test 33 passed; AC-001 rg empty; check_docs_content_policy --strict: 1 warning at mcp_04_03:85 pre-existing at baseline (verified via stash), outside diff scope includes `generate_reference_table.py --check` all named checkers pass on the changed file; generate_reference_table --check no drift; named test 33 passed; AC-001 rg empty; check_docs_content_policy --strict: 1 warning at mcp_04_03:85 pre-existing at baseline (verified via stash), outside diff scope; end-of-batch full suite: 17417 passed / 4 skipped / 2 failed (test_inprocess_checks pre-existing baseline failure at fd82602b0, plans/ has no top-level .md; dlq promotion flaky, passed on isolated re-run); diff-cover pass (no coverable diff lines) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this document is the documentation change |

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
- **Requirement ID**: `REQ-002` (single risk source), `REQ-007` (hand-authored rows editable, guard block not), `REQ-008` (gates)
- **Source issue**: `issues/done/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160608
- **Related target files**: `docs/22_mcp/mcp_01_tool_ownership_matrix.md`
