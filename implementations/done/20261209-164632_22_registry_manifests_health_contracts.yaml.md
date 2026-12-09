## Goal
Regenerate the health-contract manifest so it no longer lists `server.audit_log_writable` (`REQ-003`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 4; after row 21. The file is generated from `scripts/shared/security/posture_contract.py` and is never edited by hand (Plan Constraints).
- Adversarial finding (Step 3): the Plan text named plain `tools/generate_reference_table.py`, which writes no manifest; the write path is `--manifests`, which writes every manifest. `--check` reported no drift before the change, and `health_contracts` has no guarded doc block, so only this file may change. The Plan was corrected.

## Design decisions
- Regenerate, then read the diff: the only change must be the removed id under the `github` entry.

## Alternatives considered
Edit the YAML by hand: rejected, the drift check (`--check`) and ADR-015 INV-01 forbid it.

## Implementation
### Target file
`registry/manifests/health_contracts.yaml`

### Procedure
1. Run `uv run python tools/generate_reference_table.py --check` first and confirm `No drift found` for the other manifests (read-only).
2. After row 21 landed, run `uv run python tools/generate_reference_table.py --manifests`.
3. Run `git status --short`: only `registry/manifests/health_contracts.yaml` may be modified by this step; if another manifest changed, stop and report it (an additional target file discovery) instead of keeping it.

### Method
- `git diff registry/manifests/health_contracts.yaml` must show exactly one removed line, `- server.audit_log_writable`.

### Details
- Then run `uv run python tools/generate_reference_table.py --check`: it must print `No drift found`.

## Compatibility considerations
Generated artifact; consumers read the check list through the posture contract.

## Security considerations
N/A: generated metadata.

## Rollback considerations
N/A: revert the commit, or regenerate from the previous contract.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`
- `uv run pytest tests/tools/test_generate_reference_table.py -v`

## Completion criteria
- The manifest has no `server.audit_log_writable`; `--check` passes; no other file changed.

## Out of Scope
Hand edits of the manifest; other manifests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate with `--manifests` and inspect the diff | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |
| 2 | Run `--check` and the generator test | Completed | 20261210-003849 | 20261210-003849 | Closed 2026-12-10 in memo3 batch: Phase 4 landed; 749 pytest passed (github/posture/manifest); ruff/mypy/module-size/lint-imports/config-comment clean |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `registry/manifests/health_contracts.yaml`
