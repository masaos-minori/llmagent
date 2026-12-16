## Goal

- Correct the one doc listing of the facade: drop `save_diagnostic(content)` from the AgentSession Primary API line (`docs/23_agent/agent_12_reference-api.md:182`) and state the ownership boundary in one sentence - diagnostic writes are owned by the context's `DiagnosticStore`; the facade persists messages only (REQ-006).

## Scope

**Release unit**: doc correction and gates

## Assumptions

- Verified at HEAD 146f02001: the AgentSession section spans `:179-190` (heading `## AgentSession` at `:179`, Primary API line at `:182` listing `start()`, `save(role, content)`, `save_diagnostic(content)`, ...); `agent_13` and `agent_14` are generated and do not list the method (the manifest records class-level signatures only), so regeneration is expected to be a no-op.
- `docs/23_agent/agent_09_01_data-layer-session-db.md:27-96` documents the `session_diagnostics` table with no constructor contract naming `diagnostics_cfg` - no conflict (Unresolved Question 2 resolved); it stays untouched.
- Re-verified at execution time 2026-12-16 (HEAD 9c094999f): the AgentSession section spans `:179-191` and the Primary API line is still `:182`, listing `start()`, `save(role, content)`, `save_diagnostic(content)`, `fetch_messages(session_id)`; the ownership sentence becomes a new bullet between the Primary API line and the Skip Counters line. `agent_13`/`agent_14` carry no `AgentSession` method rows (the `--check` gate run confirms at execution).
- Commit order is the Plan's Implementation steps and Release unit 1: commit 1 combines phases 2 and 3 (production deletion plus the facade-test replacement) so the suite is green at every commit; commit 2 (phase 4) is the doc edit. Phase 1 is the baseline capture plus the REQ-003 stop-condition scan, phase 5 the gate run.
- Verified at HEAD 146f02001: no commits between evidence revision e18fd3440 and HEAD touch the four target files, the sole production `AgentSession` construction site is `scripts/agent/context.py:431` (no `diagnostics_cfg`), and the three live `DiagnosticStore` sites (`scripts/agent/orchestrator.py:91`, `scripts/agent/repl.py:83`, `scripts/agent/services/session_transition.py:97`) are absent from this Plan's diff.

## Design decisions

- Land after commit 1 (Release unit 2): the sentence describes the state the code commit creates; the doc edit is a single line removal plus one sentence in the same section (no method catalogs, Plan Design decision).

## Alternatives considered

- Edit the generated indexes too: rejected - they do not list the method; the gate step runs `tools/generate_reference_table.py --check` and regenerates only on reported drift (`UNK-02`).

## Implementation

### Target file
`docs/23_agent/agent_12_reference-api.md`

### Procedure

1. In commit 2 (Plan phase 4): remove `save_diagnostic(content), ` from the `:182` Primary API line and add the one ownership sentence to the AgentSession section bullets.
2. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/generate_reference_table.py --check`; report the check result and regenerate with `--manifests` only on drift.

### Method

- One list-item removal plus one sentence; no structural doc changes.

### Details

- `UNK-01` (scan) and `UNK-02` (drift) outcomes are reported in the phase-5 completion report together with the store census.

## Compatibility considerations

- `agent_13`/`agent_14` stay absent from the diff unless the check reports drift (AC-5); the `agent_13` regeneration the `sessrev009` procedure runs in its own gate step is independent (Plan Risks bullet 3).

## Security considerations

- Documentation only.

## Rollback considerations

- Commit 2 reverts alone (Release unit 2).

## Validation plan

- `agent_12:182` no longer lists the method and the ownership sentence is present (AC-5).
- `uv run python tools/check_docs_quality.py`: green (AC-5).
- `git diff -- docs/23_agent/agent_13_reference-api-generated.md docs/23_agent/agent_14_reference-api-subpackages-generated.md`: empty unless the check reported drift (AC-5).

## Completion criteria

- The reference API names only live methods for `AgentSession` and records the store-ownership boundary (REQ-006; AC-5).

## Out of Scope

- `agent_09_01`, `agent_13`/`agent_14` beyond the check outcome, and method catalogs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Drop the method from the Primary API line and add the ownership sentence in commit 2 | Completed | — | 2026-12-16 | REQ-006; commit e514b4a06; Plan step 4 |
| 2 | Run the docs gates and the reference-table check; regenerate only on drift | Completed | — | 2026-12-16 | AC-5; docs gates clean; UNK-02 no drift, no regeneration |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261214-111825_sessrev001_remove-save-diagnostic-facade.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-183513_sessrev001_remove-save-diagnostic-facade.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-060700
- **Related target files**: `docs/23_agent/agent_12_reference-api.md`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 9c094999f: the AgentSession section spans `:179-191` and the Primary API line is still `:182` byte-identical with `save_diagnostic(content)` listed (annotation bullet); `agent_09_01` confirmed unchanged with no `diagnostics_cfg` constructor contract.
- Executed in commit e514b4a06: `save_diagnostic(content), ` removed from the `:182` line and the one-sentence `**Ownership:**` bullet added between the Primary API line and the Skip Counters line - the section's only structural change (no method catalogs).
- Gates in the commit: `check_docs_quality.py` and `check_docs_consistency.py --domain agent` clean; UNK-02 outcome - `generate_reference_table.py --check` reports no drift, so `agent_13`/`agent_14` were not regenerated and stayed absent from the diff (AC-5). Full gates Pass at base 9c094999f; the REQ-007 census (four `DiagnosticStore` sites at HEAD, the dead `session.py` one removed; `orchestrator.py:92`, `repl.py:83`, `services/session_transition.py:98` live paths byte-identical) reported in the plan's step-5 note (`orchestrator.py:91-92` at the execution anchors).
