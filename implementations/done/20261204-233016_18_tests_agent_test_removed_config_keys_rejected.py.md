## Goal

Carry out the frozen row 18 change on `tests/agent/test_removed_config_keys_rejected.py` (Modify): Assert the three retired keys are rejected instead of accepted.

## Scope
**Release unit**: single atomic cutover

Phase 3 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 18): Modify. Requirement: REQ-002 (JSONL storage and its configuration key); REQ-004 (pin, manual CRUD and the retired configuration keys). Acceptance criterion: AC-02, AC-04.

## Assumptions

- Verified at the current source: Step 3 consumer scan: 15 references to the retired keys.
- Corrected at this cycle: the recorded 15 references do not reproduce at HEAD; this file held one retired-key reference,
  a comment that read `memory_embed_enabled` as an `AgentConfig` post-init cross-field check. No assertion read the retired
  shape, so the actionable part of the procedure is the assertion change: the three retired keys are now refused as unknown
  production keys, and seven cases cover them (three startup, three reload, one present together), with the reload case
  asserting that the memory sub-config no longer carries those fields. The comment was corrected: the payload key is
  `embed_url`, not `memory_embed_url`, so the key check refuses the payload before the embedding check runs.
- Interpretation recorded at this cycle: the Completion criteria line "contains no reference to the retired names" cannot
  hold together with the procedure line "Assert the three retired keys are rejected", because a rejection assertion must
  name the key. Applied per the procedure and AC-02/AC-04; the frozen row is unchanged.

## Design decisions

N/A: Low blast radius, one function or assertion group, no public-contract, persistence or security impact.

## Alternatives considered

N/A: deletion of the retired reference; no alternative shape is introduced.

## Implementation
### Target file
`tests/agent/test_removed_config_keys_rejected.py`

### Procedure
- Assert the three retired keys are rejected instead of accepted.
- Rewrite the assertions that read the retired shape; keep the retained fixtures and constants.

### Method
Assertion-level rewrite inside this file only; patch targets and imports that name a symbol removed by another row are updated here where this file owns them.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: 15 references to the retired keys.
- Related Tests (frozen row 18): `tests/agent/test_removed_config_keys_rejected.py`.

## Compatibility considerations

N/A: no public contract or persisted shape is changed by this row.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/test_removed_config_keys_rejected.py tests/agent/test_regression_jsonl_config.py tests/shared/test_config_field_types.py tests/test_production_isolation.py tests/agent/commands/test_agent_cmd_config.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `tests/agent/test_removed_config_keys_rejected.py` contains no reference to the retired names this row is responsible for, and AC-02, AC-04 hold.
- The rewritten or newly written test passes the Validation plan commands against the canonical shape.

## Out of Scope

The retained configuration keys and their validators.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the assertion changes described in Implementation > Procedure/Method/Details | Completed | 20261205-093040 | 20261205-093040 | Verified at source before edit: the recorded 15 references do not reproduce; the file had one retired-key reference (a comment). The procedure assertion change was applied: the three retired keys are refused as unknown production keys, so seven cases now cover them, and the comment about the embedding cross-field check was corrected. |
| 2 | Run this test file and confirm the retained behavior is still covered | Completed | 20261205-093040 | 20261205-093040 | This row is the test file itself: three startup cases, three reload cases and one present-together case added, plus the memory sub-config assertion in the reload case. The retained fixtures and constants are unchanged, and the shared minimal payload still carries no retired key. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-093040 | 20261205-093040 | Run of this file: 18 passed (11 before the change). ruff format/check clean; mypy gate scope is scripts/, tests/eventbus and tools, so this file is outside it. Gates pass except the recorded amem009 manifest-drift boundary. Interpretation recorded: the Completion criteria line about containing no reference to the retired names conflicts with the procedure assertion, and the procedure governs. Awaiting end-of-unit full suite and diff-cover. unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-093040 | 20261205-093040 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-002 (JSONL storage and its configuration key); REQ-004 (pin, manual CRUD and the retired configuration keys)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `tests/agent/test_removed_config_keys_rejected.py`
