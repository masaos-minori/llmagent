## Goal

Replace the ingester capacity dormancy paragraph with the activated behavior, interim status, and revision trigger (`REQ-013`, the RAG config doc reflects the wired entry point).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the dormancy paragraph (line 56) in `docs/21_rag/rag_05_01-configuration-reference.md`.
- Out of scope: the key tables and the rest of the file; `config/ingester.toml` itself (row 2).

## Assumptions

- Overlap with the embedw001 plan on this file is a sequencing dependency, not a conflict: embedw001 documents the `embed_workers` key in its own section; this row rewrites only the capacity paragraph (Plan `Assumptions` compatibility note).

## Design decisions

- State what is now true: the ingester reads the capacity keys from its own file, samples `rag.sqlite` at startup, and the tracker guards the batch entry (`ingest_all` refusal at critical); the values are interim with the revision trigger (measured corpus growth at ingest completion) recorded (`REQ-013` wording contract).
- Drop the dangling SHARED-006 citation in the rewritten paragraph — the register entry is removed by row 29 (and `check_known_deviation_sync` failure mode 4 would report it as an ERROR once removed).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
1. Rewrite `docs/21_rag/rag_05_01-configuration-reference.md:56` per the decisions above.
2. Keep the owner/copy sentence (crawler and read-side copies exist for validation) accurate: the copies still carry no tracker wiring of their own.

### Method
Intent-level prose; no new key tables (Plan Documentation Impact constraint).

### Details
N/A: one paragraph plus its register citation.

## Compatibility considerations
N/A: additive or text-only change; the re-runs in the Validation plan cover existing behavior.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` (docs gates: `check_docs_consistency.py`, `check_known_deviation_sync.py` through the docs wave) — no finding.

## Completion criteria

- No sentence in this file states the capacity keys are read by no code path, and no SHARED-006 citation remains (`AC-3`, `AC-4` docs half).

## Out of Scope

- The `[embedding]` keys documentation (embedw001 Plan); the governance register (row 29).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the dormancy paragraph (`REQ-013`) | Completed | 2026-12-19 | 2026-12-19 | Line 56 replaced: ingester consumes its own keys, startup sample of `rag.sqlite`, `ingest_all` refusal at critical, interim status + revision trigger; SHARED-006 citation dropped; owner/copy sentence kept (copies carry no tracker wiring of their own) |
| 2 | Run the docs gates (`rules/tool-gates.md`) | Completed | 2026-12-19 | 2026-12-19 | `check_known_deviation_sync` and the docs wave re-run after rows 27-31 in one `run_validation_gates.py` pass: no finding (no SHARED-006 citation remains in this file) |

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
- **Requirement ID**: `REQ-013` (RAG config reference capacity paragraph reflects activation)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
