# Add the Validator for the Canonical Per-Session Event Limit

## Goal

Add the validator for the configurable per-session event limit so the key is checked by the same rule the
reload path uses (`REQ-004`, canonical configuration keys).

## Scope
**Release unit**: Canonical schema with its inventories

- Only `scripts/agent/services/config_validators.py` changes: one validator for the new Memory key.
- The key declaration, the dataclass field, the builder read, and the registry entry are separate rows of
  the same unit.

## Assumptions

- The key name follows the name the Agent spec records (`UNK-04`); the range rule is a positive integer and
  no upper bound is invented, because the approved text names no maximum.
- The existing Memory validators stay unchanged.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-04`: the key name is `memory_max_events_per_session` with default 20, and the policy field is `max_events_per_session`.

## Design decisions

- The validator composes the same type rule the registry entry declares, so the validator and the registry
  reference one rule object rather than two definitions.

## Alternatives considered

- Validate the limit inside the extraction policy: rejected, the value is a configuration field, and the
  reload contract validates configuration at the configuration boundary.

## Implementation
### Target file
`scripts/agent/services/config_validators.py`

### Procedure
- Add the validator for the per-session event limit field on `MemoryConfig`.
- Keep the existing Memory validators, including the retention and pin validators, unchanged.

### Method

- Follow the shape of the neighboring integer validators (`validate_memory_max_pinned`) so the rejection
  message and the type rule are produced the same way.

### Details

- Only the range check is added here: a zero or negative limit is rejected, no maximum is asserted.
- The parity test row pins this validator through the field registry, so the message text is part of the
  contract.

### Companion test files
N/A: no companion for this row; the parity test row (seq 39,
tests/agent/services/test_config_reload_parity.py) has its own document.
## Compatibility considerations

- The registry entry must reference the validator added here, so the two rows land in the same unit.
- Step 3b deviation (maintainer decision 2026-12-02): this file is in a generated-reference domain, so the
  new validator must appear in `registry/manifests/agent_api.yaml` and in the generated docs block for
  `tools/generate_reference_table.py --check` to pass. The Plan assigns that block refresh to the amem009
  pass and names neither file as a target row, so the generator is run for this row and the regenerated
  files are committed with it.
  - Step 3b deviation (2026-12-02, maintainer decision): the regenerated subpackage index reached 40860 bytes
    against the recorded ceiling of 40691, so `tools/_docs_size_exceptions.py` re-accepts it at 40860 with the dated
    comment naming this procedure. The generator itself is not changed.

## Security considerations

- N/A: no trust-boundary change; the validator rejects out-of-range values only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/services/test_config_reload_parity.py`
- Expected: both entry points accept a valid value and reject an out-of-range value with the same message.
- Full sequence per `rules/toolchain.md` with `uv run python tools/run_validation_gates.py`.

## Completion criteria

- The new key has a validator that composes the declared type rule, and the parity test covers it.

## Out of Scope

- Enforcing the limit during extraction (`scripts/agent/memory/extract.py`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the validator for the per-session event limit | Completed | 20261202-075231 | 20261202-075256 | Files: scripts/agent/services/config_validators.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-172541 | 20261202-172541 | ruff/mypy/lint-imports/bandit/module-size pass; targeted tests 544 passed; regenerated manifest and docs block committed with the member. Unit A end-of-unit run: 35 failed / 17372 passed / 4 skipped, diff-cover 95% (allowed red attributed to row 47 and the recorded flaky case). Gates pass. |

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
- **Requirement ID**: `REQ-004` (canonical configuration keys for the per-session event limit)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/agent/services/config_validators.py`
