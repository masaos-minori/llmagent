## Goal

State the window definition, the first-read rule, the recovery behaviour, and that the two
capacity reasons are now window-based, as active prose in the existing sections
(`REQ-009`, `AC-008`).

## Scope
**Release unit**: window-semantics-contract

- In scope: `docs/24_eventbus/eventbus_10_health_endpoint.md` — the two Degraded Reasons rows and
  one bullet in Metric Semantics.
- Out of Scope elsewhere: the generated reference row (row 7), the manifest (row 8), the code.

## Assumptions

- No `Migration Notes` section: `tools/check_docs_quality.py` rejects that section in an active
  part, so the replaced lifetime behaviour is written as active prose (`REQ-009`).
- The document is 9927 B against the 65536 B `check_docs_structure.py` limit, so the added prose
  needs no size decision.
- The threshold values stay documented as they are: the plan records that the two average
  thresholds are not configuration keys, so `docs/24_eventbus/eventbus_07_configuration-and-
  operations.md` is not touched.

## Design decisions

- Put the window rule in Metric Semantics (line 100), the section that already owns the meaning of
  these two measurements, rather than in Overview, which is the canonical claim block.
- Keep the two Degraded Reasons rows as table rows; only their wording changes.

## Alternatives considered

N/A: single-section wording change with no contract impact.

## Implementation
### Target file
`docs/24_eventbus/eventbus_10_health_endpoint.md`

### Procedure
1. Replace the two Degraded Reasons rows (`docs/24_eventbus/eventbus_10_health_endpoint.md` lines
  58-59).
2. Add one bullet to the Metric Semantics section (line 100, existing bullets at lines 102-103).

### Method
Degraded Reasons rows:
```
| `lock_wait_high` | The windowed average database lock wait exceeds its threshold |
| `query_duration_high` | The windowed average query duration exceeds its threshold |
```
New bullet in Metric Semantics:
```
- `lock_wait_high` and `query_duration_high` compare the windowed average against their thresholds.
  The window is the interval between successive `/health` reads, so the practical window equals the
  monitoring cadence and a long gap between reads covers a longer span. The first read establishes
  the baseline and reports `0.0` with no window-based reason; classification starts at the second
  read. A window with no new observation has no window value, so a reason raised by a burst clears
  on the next read once traffic is quiet, which is the intended recovery behaviour. The recorded
  per-process lifetime behaviour no longer drives these two reasons; `lock_contention_total` stays
  cumulative.
```

### Details
- Keep the existing first bullet at line 102, which states that lock wait and query duration are
  independent measurements; the new bullet follows it.

## Compatibility considerations

The Overview canonical claim at lines 14-17 stays: the response schema, the tiers, and the
readiness gate are unchanged. `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-
delivery.md` (INV-22, Decision Detail 20) is unchanged because the 503 semantics do not change.
`docs/00_index.md` needs no row: this document is already reachable through
`docs/24_eventbus/eventbus_00_document-guide.md` line 39.

## Security considerations

N/A: documentation wording.

## Rollback considerations

N/A: revert the commit together with the release unit.

## Validation plan

- `uv run python tools/check_docs_quality.py` — pass, no `Migration Notes` section in an active part.
- `uv run python tools/check_docs_structure.py docs/24_eventbus/*.md` — pass.
- `uv run python tools/check_docs_content_policy.py --strict` — pass.
- `uv run python tools/detect_stale_references.py docs/24_eventbus/eventbus_10_health_endpoint.md` —
  pass. Corrected in the execution cycle: this does not pass. The checker reads the backticked endpoint
  path `/health` as a source file path and reports `source_missing: Source file does not exist: /health`,
  exit 1, before and after this change (reproduced against `HEAD`). The checker is not selected for
  `docs/*.md` by `rules/tool-gates.md` (its row covers procedure documents), so this is not a gate
  failure for the change; the procedure document itself passes. The `/health` reading is a checker
  limitation, recorded here rather than changed in the document, and an owner decision is needed if the
  checker is expected to skip endpoint paths.

## Completion criteria

- `AC-008` holds for this document: the window definition, the first-read rule, and the recovery
  behaviour are stated, and the two rows name the windowed average.

## Out of Scope

- The generated reference row and the committed manifest (rows 7, 8); the configuration reference
  document; the ADR.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the two reason rows and add the Metric Semantics bullet | Completed | 2026-12-19 | 2026-12-19 | `REQ-009`; the two rows landed in `docs/24_eventbus/eventbus_10_health_endpoint.md` Degraded Reasons table, and the new bullet is the second bullet of Metric Semantics, which moves the slow-consumer bullet down by one line; the Method's "no longer drives" wording is written as "do not use", active prose without past-change narrative |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-19 | 2026-12-19 | `check_docs_quality.py` pass; `check_docs_structure.py` pass; `check_docs_content_policy.py --strict` no issues; size 10620 B against the 65536 B limit |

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
- **Requirement ID**: `REQ-009`, `AC-008` (the health document states the window definition, the first-read rule, the recovery behaviour, and the replaced lifetime behaviour as active prose)
- **Source issue**: issues/done/20261219-100836_hbthr001_eventbus-health-uses-lifetime.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-145930_hbthr001_eventbus-health-uses-lifetime.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-154421
- **Related target files**: `docs/24_eventbus/eventbus_10_health_endpoint.md`
