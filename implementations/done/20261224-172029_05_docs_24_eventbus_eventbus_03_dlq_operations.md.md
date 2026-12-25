## Goal

- Satisfy REQ-009: correct the single stale sentence in
  `docs/24_eventbus/eventbus_03_dlq_operations.md:67` so the DLQ operations doc states
  the recorded heartbeat-versus-idle-deadline contract (Plan Phase 1 decision) instead of
  the current wording that leaves the keep-alive reading unrefuted; the code comment now
  sits at `scripts/eventbus/subscribe_route.py:234` and the constructor validation at
  `scripts/eventbus/config.py:231` and `:237` (both landed; Verification section).

## Verification (adversarial, HEAD `a39a7fd9e`)

- The work stands: `docs/24_eventbus/eventbus_03_dlq_operations.md:67` still carries the
  pre-correction wording ("...to keep idle connections alive through proxies and load
  balancers. Heartbeat frames do not alter offsets or delivery state."), which never
  states that heartbeats do not extend the idle deadline — the sentence AC-9 requires.
- Citation drift recorded: the code comment moved `:261-262` → `:234` (refactor
  `526bf505d`/`513014bfe`); the constructor-guard citation `config.py:357` → `:231`
  (idle < 1.0) and `:237` (idle <= heartbeat cross-field).
- This document's original Assumptions bullet 1 phrasing ("heartbeat resets the idle
  window") contradicted its own Details ("the sentence must not claim the heartbeat
  extends the deadline itself") and the Plan's UNK-01 literal reading ("only events
  extend the idle window"); corrected to "heartbeat frames keep the connection alive
  through proxies but do not extend the deadline". The recorded replacement sentence
  (Details) follows the corrected phrasing.
- Executed at memo3: the `:67` sentence replaced with the recorded sentence (single
  edit, no other line of the file changed); `tools/check_docs_quality.py` exit 0 and
  `tools/check_docs_structure.py` "All checks passed" on the edited tree.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The Plan's recorded contract decision (UNK-01, literal reading: only real events
  extend the idle window; heartbeat frames keep the connection alive through proxies but
  do not extend the deadline) is the contract this sentence must state; the code-side
  correction (seq 04 document, landed upstream) and the sibling doc sentence (seq 06
  document) encode the same contract.
- This is a docs-only edit; no code, test, or config change accompanies it, so the
  doc-checker validation row (`rules/tool-gates.md`) is the only gate.

## Design decisions

- Replace the stale sentence at `docs/24_eventbus/eventbus_03_dlq_operations.md:67`
  with one sentence stating the recorded contract, keeping the doc's existing
  structure/formatting (no heading, table, or front-matter changes; the doc checker's
  structural rules apply as-is).

## Alternatives considered

- Rewriting a whole paragraph or adding a new subsection: rejected — the Plan's Required
  Changes name one sentence per doc; a paragraph rewrite would exceed scope and risk the
  doc checker's Migration Notes/structure rules.

## Implementation
### Target file
`docs/24_eventbus/eventbus_03_dlq_operations.md`

### Procedure

1. Locate the stale heartbeat/idle-timeout sentence at
   `docs/24_eventbus/eventbus_03_dlq_operations.md:67` and replace it with the recorded
   sentence (Details): heartbeat frames keep the connection alive through proxies but do
   not extend the deadline; the idle deadline (`sse_idle_timeout`) extends only on real
   traffic and closes a stream that receives no events within the period even while
   heartbeats flow; the constructor validates the two apart
   (`scripts/eventbus/config.py:231`, `:237`).
2. Leave the rest of the document untouched (no heading, table, or front-matter edits).

### Method

- Docs-only sentence edit; validation runs the doc checkers only.

### Details

- Contract source: Plan Phase 1 (UNK-01 literal reading) and the corrected code comment
  at `scripts/eventbus/subscribe_route.py:234` (seq 04 document, landed upstream).
- Sentence must not claim the heartbeat extends the deadline itself — that is the
  contradiction the Plan corrects.
- Recorded replacement sentence (one sentence, same bold-lead paragraph shape as the
  current `:67`): "**SSE Heartbeat:** During the live delivery phase, the server emits
  `: heartbeat\n\n` comments at the configured heartbeat interval so that proxies and
  load balancers do not drop an idle connection; heartbeat frames do not alter offsets
  or delivery state and do not extend the idle deadline, which real events alone
  advance — `sse_idle_timeout` closes a stream that receives no events within the period
  even while heartbeats keep flowing, and startup validation keeps the two values
  apart."

## Compatibility considerations

N/A: docs-only sentence correction; no code, protocol, or config change.

## Security considerations

N/A: no trust-boundary change.

## Rollback considerations

N/A: revert the commit — single-sentence docs edit.

## Validation plan

- `uv run python tools/check_docs_quality.py` — pass (doc structural rules).
- `uv run python tools/check_docs_structure.py` — pass (file size, H1, front matter,
  Keywords/Related Documents, `related:` basenames).
- `uv run python tools/run_validation_gates.py` — docs-row gate passes (AGENTS.md Global
  Rule 9).

## Completion criteria

- `docs/24_eventbus/eventbus_03_dlq_operations.md:67` states the recorded contract in one
  sentence; the doc checkers pass; no other line of the file changed.

## Out of Scope

- Any other sentence or section of this document.
- The sibling sentence in `docs/24_eventbus/eventbus_07_configuration-and-operations.md`
  (seq 06 document).
- Code, test, or config changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the stale sentence at `:67` per Implementation > Procedure/Method/Details | Completed | 20261225 | 20261225 | Recorded replacement sentence applied verbatim; single-sentence edit |
| 2 | Run the validation sequence (`rules/toolchain.md`) — doc checkers | Completed | 20261225 | 20261225 | `check_docs_quality.py` exit 0; `check_docs_structure.py` all checks passed |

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
- **Requirement ID**: REQ-009
- **Source issue**: issues/20261224-111438_eventbus001_sse-generator-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-134115_eventbus001_sse-generator-coverage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-172029
- **Related target files**: `docs/24_eventbus/eventbus_03_dlq_operations.md`