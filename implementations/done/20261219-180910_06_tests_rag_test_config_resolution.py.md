## Goal

Update the capacity test class so the numeric half is exercised through the shipped files and proves owner-copy equality (`REQ-005`, config tests expect the shipped values).

## Scope
**Release unit**: capacity-values-and-config-tests

- In scope: `TestCapacityKeysAcrossTheRagConfigurationFiles` and the capacity-class docstring in `tests/rag/test_config_resolution.py`.
- Out of scope: the five config files themselves (rows 1 to 5); the mdq and Agent config tests (row 7 companion, row 8 companion).

## Assumptions
- The interim pairs are the shipped values this test asserts through the shipped files (Plan `Assumptions`); the interim label lives in the docs rows (`REQ-013`).

## Design decisions

- Load the shipped `config/ingester.toml`, `config/crawler.toml`, and `config/rag_pipeline_mcp_server.toml` through the existing resolution helpers and compare the parsed capacity maps pairwise, so owner-copy equality is proven by the files themselves (`AC-1`), replacing the synthetic-mapping-only assertions the docstring pins today (`tests/rag/test_config_resolution.py:10-13`).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`tests/rag/test_config_resolution.py`

### Procedure
1. Update the class docstring (lines 10-13, 459, 487) so it no longer states that the numeric half is synthetic while the values are open: the values are shipped interim values (interim label lives in the docs rows).
2. Rewrite the capacity class (line 438) to parse the three shipped RAG files and assert: the eight keys are present in each, the pairs equal the interim values, and the two copies equal the owner map.
3. Keep any still-valid synthetic-mapping cases for validator direction behavior; do not delete coverage that does not depend on the shipped state.

### Method
Use the same load path the production code uses (`scripts/rag/config_resolution.py` `resolve_capacity_values`) or the loader the file already imports for the shipped-file cases; assert pairwise map equality rather than key names only.

### Details
- The direction rule (`free_disk_warning_mb` above critical) is validated by `scripts/shared/config_validator.py` (`_check_capacity_keys`, line 266); the shipped pairs satisfy it, so direction tests stay synthetic (a critical-violating pair must not be shipped in a config file).

## Compatibility considerations

This row only passes after rows 2 to 4 land (Phase 1 before Phase 2); running it against the pre-change files fails by design — the release unit ships both phases together.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/test_config_resolution.py -q` — shipped-file equality and parsed pairs pass (`AC-1`).

## Completion criteria

- The capacity class proves the shipped values and owner-copy equality through the shipped files, and no assertion still pins the unconfigured shipped state (`AC-1`).

## Out of Scope

- Agent and mdq config test expectations (row 1 and row 5 companions); validator implementation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the capacity class and docstring to the shipped-file shape (`REQ-005`) | Completed | 2026-12-19 | 2026-12-19 | Class rewritten: shipped-map equality + validator copy-rule passes on shipped maps; synthetic direction/drift cases kept. Files: `tests/rag/test_config_resolution.py`, `tools/_contract_manifests.py`, `scripts/rag/config_resolution.py` (comment) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | targeted 40 passed, ruff clean; end-of-unit run found contract-drift gate failure (capacity keys parsed in TOML now, DTOs intentionally carry no capacity fields), recorded as documented exceptions in `tools/_contract_manifests.py` and re-passed; end-of-unit full-suite: 20272 passed, 10 skipped (remaining reference-table staleness fixed by manifest regeneration, 34 passed on re-run) |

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
- **Requirement ID**: `REQ-005` (config tests exercise the shipped values through the shipped files)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `tests/rag/test_config_resolution.py`
