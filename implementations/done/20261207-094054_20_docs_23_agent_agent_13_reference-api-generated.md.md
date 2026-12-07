## Goal
Regenerate the generated Agent API reference so it no longer lists the removed duplicate `AuditUnavailableError` (REQ-002, REQ-006). Documentation-only, produced by the generator.

## Scope
**Release unit**: N/A: not part of a release unit
One generated document; never edited by hand.

## Assumptions
- The reference row for the class comes from the docstrings of `scripts/agent/tool_exceptions.py`; it disappears when the class is removed by the first procedure of this Plan, which MUST be applied first.
- `uv run python tools/generate_reference_table.py --check` reported no drift before the change (Plan Step 3), so any diff after regeneration comes from this Plan's code rows.

## Design decisions
- Fix a defect in generated output only by running the generator; do not hand-edit generated blocks (`skills/DESIGN.md`).

## Alternatives considered
N/A: the Plan prescribes rewording to the contract-record model.

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`
### Procedure
1. After the `scripts/agent/tool_exceptions.py` procedure is applied, run `uv run python tools/generate_reference_table.py`.
2. Confirm `git diff` for `docs/23_agent/agent_13_reference-api-generated.md` shows only the removal of the `AuditUnavailableError` row (and any row whose docstring this Plan's other code rows changed).
3. Run `uv run python tools/generate_reference_table.py --check` and confirm no drift.

### Method
Run the generator; commit its output. No manual edit.

### Details
- If the generator also rewrites other generated documents because of this Plan's code rows, those diffs are expected fallout of the same change and are reported, not reverted.
- Correction: the generator requires `--type`; it was run as `--type agent` for this target file. The manifest copies the reference table reads were stale from this Plan's code rows, so `--manifests` was also run as the checker instructed; the resulting diff is the same two removals (the duplicate exception row in `agent_api.yaml`, the retired posture check in `health_contracts.yaml`). No hand edit was made.

## Compatibility considerations
N/A: prose only; no front matter, link target or contract changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check` reports no drift.
- `uv run python tools/check_docs_structure.py docs/23_agent/agent_13_reference-api-generated.md`.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The reference no longer lists the removed class and the generator check is clean (REQ-002, REQ-006).
- No hand edit was made (REQ-002).

## Out of Scope
- Any change to the generator or to other generated references not affected by this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-113144 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0), plus tool_exceptions.py listed as uncommitted because this Plan's code row 01 removed the class before this generator run, as this row assumes. Generator run with --type agent (the tool requires --type, recorded as a correction in Details); the manifests it reads were stale from rows 01 and 02, so --manifests was also run as the checker instructed. The diff is exactly the two removals: the AuditUnavailableError row in the reference table and agent_api.yaml, and server.audit_log_writable for file_delete in health_contracts.yaml. No hand edit. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | 20261207-133843 | generate_reference_table.py --check: no drift found. check_docs_structure on the target: all checks passed. run_validation_gates: all listed gates pass, including generate_reference_table_check and check_workitem_structure. Completion criteria met: the reference no longer lists the removed class and no hand edit was made. Full suite run for the batch-close gate (this row is not part of a release unit, so the plan-batch boundary run applies): 17652 passed, 4 skipped, 0 failed, 249.75 s with -n logical and the section 7 marker filter. diff-cover on the working diff: 100 percent on the added executable line (scripts/mcp_servers/file/delete_service.py). The pre-existing docs failure reported at HEAD 7df285b9c3aa does not reproduce. Full-suite run recorded here; the batch close stays with the other rows, which are still Pending. Verification re-run 20261207-134709 (freshness exit 1 re-verify): all claims confirmed against current source. Single AuditUnavailableError definition at scripts/audit_store/client.py:42; reference row and agent_api.yaml entry removed; health_contracts.yaml file_delete entry cleared, remaining server.audit_log_writable belongs to the github block. Generator --check no drift; check_docs_structure passed; no hand edit; diff is the removal only. AC-1/AC-3 rg hits are live names (build_write_audit_fields, _write_audit_log, the negative assertion in test_file_delete_health_posture.py), not retired-file claims. No correction needed. |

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
- **Requirement ID**: REQ-002 (regenerated reference after the duplicate exception is removed) and REQ-006 (generated-reference check is clean)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
