## Goal

Accept an optional tracker in the memory ingestion service and pass it to `save_event` (`REQ-007`, the memory-path write gate).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the service constructor (`__init__`, line 55) and the `save_event` call in `scripts/agent/memory/ingestion.py`.
- Out of scope: `scripts/agent/memory/write_ops.py` (gate owner, unchanged); the construction site (row 14).

## Assumptions
- `write_ops.save_event` already accepts the optional `capacity` keyword (`scripts/agent/memory/write_ops.py`); no gate code changes.

## Design decisions

- Store the tracker on the service instance from an optional `capacity` keyword (default `None`, same shape as the other gate rows) and forward it on every `save_event` call, matching `write_ops.save_event`'s existing keyword (line 118).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`scripts/agent/memory/ingestion.py`

### Procedure
1. Add an optional `capacity` parameter to `__init__` (`scripts/agent/memory/ingestion.py:55`) and keep it on the instance.
2. At the `save_event` call (`scripts/agent/memory/ingestion.py:139`), pass `capacity=self.<stored tracker attribute>`.

### Method
Keyword pass-through only; the persist path and dedup logic are untouched.

### Details
- The gate is `write_ops`' refusal (`_refuse_if_critical`, `MEMORY_STORE_KEY = "session"`, `scripts/agent/memory/write_ops.py:26`): the memory path is guarded with the session-store level, which the monitor records.

## Compatibility considerations

`tests/agent/memory/test_memory_layer.py` calls the service without a tracker today; the default keeps those cases passing (Plan `Assumptions`).

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Row 18's wiring test (memory gate): critical refuses, ok admits.
- Phase gate: `uv run pytest tests/agent/memory/test_memory_layer.py -q`.

## Completion criteria

- A memory persist through the service reaches the `save_event` refusal gate with the recorded level (`AC-2` for the memory path of `session.sqlite`).

## Out of Scope

- Where the tracker comes from (rows 9, 10, 14); `write_ops` internals.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Accept and forward the tracker (`REQ-007`) | Completed | 2026-12-19 | 2026-12-19 | keyword-only `capacity` on `MemoryIngestionService.__init__` (docstring note added), forwarded at the `save_event` call |
| 2 | Add or update tests per Validation plan | N/A | — | — | wiring tests are row 18's document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff/mypy clean; `tests/agent/memory/test_memory_layer.py` 45 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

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
- **Requirement ID**: `REQ-007` (tracker reaches the memory save gate)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/agent/memory/ingestion.py`
