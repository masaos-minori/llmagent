## Goal
Assert that the new keys reach the typed model through the section builder and that the reload payload
renders the section (REQ-001, REQ-004, REQ-005).

## Scope
- Add one builder test class and one payload-rendering case to `tests/agent/test_config_builders.py`.
- No production code change in this row.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The class follows the per-section pattern of `tests/agent/test_config_builders.py:202`
  (`TestBuildMemoryConfig`); the new class is `TestBuildRepositoryContextConfig` (new).
- The shared overrides in `tests/agent/_config_test_defaults.py` are merged when the case reaches
  `ProductionConfigValidator`, per that module's docstring.
- A source entry fixture is a dict mapping, matching the row 4 builder's `_get_dict` path.

## Design decisions
- The builder case asserts resolved defaults only; validator rules are asserted in row 18's path, so this
  file does not duplicate validator assertions.
- The payload case asserts flat-key rendering through `agent_config_payload`
  (`scripts/agent/config_builders.py:238`), the shape the reload candidate reads.

## Alternatives considered
- Asserting the section through the integration config test only. Rejected: the plan's Validation plan row
  1 assigns the builder and payload cases to this file.

## Implementation
### Target file
`tests/agent/test_config_builders.py`

### Procedure
1. Add `TestBuildRepositoryContextConfig` (new) after `TestBuildMemoryConfig` at
   `tests/agent/test_config_builders.py:214` (202 before this cycle's import block grew): defaults case and
   overrides-applied case, in the file's existing assertion shape (`tests/agent/test_config_builders.py:88`).
   - Correction (Step 3a, 2026-12-01): the class is at `tests/agent/test_config_builders.py:279` under a new
     section-comment group, and it carries two source-entry cases because the entry is a list the builder
     builds per entry. A module-level `_REPO_CONTEXT_DEFAULTS` mirror (`tests/agent/test_config_builders.py:270`)
     was added beside the group so the defaults case uses the file's `for key, value in ..._DEFAULTS.items()`
     shape rather than five separate assertions.
2. Add the payload-rendering case for the five keys beside the existing build_agent_config cases near
   `tests/agent/test_config_builders.py:410`.
   - Correction (Step 3a, 2026-12-01): the case is at `tests/agent/test_config_builders.py:488` in
     `TestBuildAgentConfig`. It builds `AgentConfig` directly from `MIN_DB_CONFIG` and
     `MIN_MAINTENANCE_CONFIG` instead of through `build_agent_config`, because the accepted-key set that makes
     the build path accept the five keys is row 28's and the shared fixture is red until then; asserting the
     flat payload plus the section builder re-reading it keeps the case green now and pins the same contract.
   - Note (2026-12-01): the module docstring names the new builder so the file's own scope list stays accurate.

### Method
- Keep both additions in the file's existing per-section grouping so the diff stays inside the module's
  pattern.

### Details
- No existing assertion changes; the new source-list case uses a single in-fixture entry.

## Compatibility considerations
- Additive; no other test file is affected.

## Security considerations
N/A: fixture values are synthetic paths and limits, not repository paths.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/test_config_builders.py -v` (Validation plan row 1).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- The builder case passes with an empty source list, the overrides case passes, and the payload case shows
  the five keys in the flat payload.

## Out of Scope
- The accepted-key set (rows 28 and 29), the classification case (row 20), loader behavior (row 21).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the builder class and the payload-rendering case | Completed | 20261201-162733 | 20261201-162733 | class at :279 with 4 cases plus the defaults mirror; payload case at :488 builds AgentConfig directly because the accepted-key set is row 28's |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | fast gates pass except the stale-manifest gate; targeted run 112 passed, 1 red is the existing renderer roundtrip case failing on the accepted-key set (known condition, re-run at batch end) Batch-end re-run 112 passed, 0 failed; the round-trip case is green with row 28's key set. Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 3 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | — | — | N/A: no docs/ row in this Plan (amem009 owns it) |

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
- **Requirement ID**: `REQ-001`, `REQ-004`, `REQ-005`
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `tests/agent/test_config_builders.py`
