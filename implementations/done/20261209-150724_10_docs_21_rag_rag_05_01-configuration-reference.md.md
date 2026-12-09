## Goal

Add `allowed_private_hosts` (new) and `max_body_bytes` (new) to the crawler key list in `docs/21_rag/rag_05_01-configuration-reference.md` and record the `respect_robots` default decision (REQ-002, REQ-003, REQ-005, REQ-007, AC-4).

## Scope
**Release unit**: recorded robots default with its documentation

- Documentation only; the keys are defined by the configuration row.

## Assumptions

- `docs/00_index.md` already maps RAG configuration parameters to this document, so no new task row is needed.
- The documented keys must match `config/crawler.toml`, which the config-drift gate compares.

## Design decisions

- At most 2 bullets: extend the existing crawler key list with the two keys and state the recorded `respect_robots` default as a decision, not as an open question.

## Alternatives considered

- Documenting the keys only in the pipeline document — rejected, the configuration reference is the canonical key list for the config-drift gate.

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
- Add `allowed_private_hosts` (new) to the crawler key list with its empty default and the statement that it is an explicit per-host allowlist, fail-closed when unset.
- Add `max_body_bytes` (new) with the 2 MiB default and the statement that the body is read under this bound before parsing.
- State the recorded decision that `respect_robots` stays opt-in `false`, and keep the full policy detail pointing to the crawler pipeline document.

### Method

- Keep the existing bullet style of the `config/crawler.toml` section; no new section.

### Details

- Both keys are required keys, so the wording must say they are required, matching `scripts/rag/ingestion/crawler.py` validation; the tuple change was approved by the 2026-12-09 amendment and is carried by procedure 11.

## Compatibility considerations

- This file is also targeted by `plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md`, whose documented configuration rules are recorded as compatible with this Plan's two additive key entries (`max_body_bytes` (new) conforms to its numeric range rules; `allowed_private_hosts` (new) is a string-list key outside that vocabulary). Implement in that plan's order or after it, and confirm the wording does not contradict its rules.

## Security considerations

- The document states the fail-closed default, so the escape hatch cannot be read as an automatic exception.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py`, which selects the documentation checkers for a `docs/` change, including `tools/check_docs_consistency.py --domain rag` (config keys compared against `config/crawler.toml`).
- Expected outcome: pass, with no config drift between the documented keys and the shipped file.

## Completion criteria

- Both keys appear in the crawler key list with their defaults, and the `respect_robots` decision is recorded as a decision.
- The config-drift gate reports no drift for `config/crawler.toml`.

## Out of Scope

- The values an operator puts in the allowlist; the pipeline document's policy section; `docs/91_security/security_01_architecture-and-trust-boundaries.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the key entries and the recorded decision described in Implementation > Procedure | Completed | 20261209-184511 | 20261209-184511 | `allowed_private_hosts` (empty default, explicit per-host allowlist, fail-closed when unset), `max_body_bytes` (2097152, bounded read before parsing), `respect_robots` stays opt-in `false`; detail points to the crawler pipeline document |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261209-184511 | 20261209-184511 | docs checkers Pass; the config-drift comparison against `config/crawler.toml` is covered by the gates run (Pass) |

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
- **Requirement ID**: REQ-002 (allowlist key), REQ-003 (body-size key), REQ-005 (recorded `respect_robots` default), REQ-007 (documentation update); AC-4
- **Source issue**: `issues/20261125-093153_ragrem008_rag-crawler-security-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-150724
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
