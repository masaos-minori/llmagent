## Goal

- Satisfy REQ-009: the single stale sentence this document targeted in
  `docs/24_eventbus/eventbus_07_configuration-and-operations.md` already states the
  recorded heartbeat-versus-idle-deadline contract (Plan Phase 1 decision) at the
  corrected line `:59`; the work reduces to verification and archiving (Verification
  section). The code comment it once contradicted now sits at
  `scripts/eventbus/subscribe_route.py:234` and the constructor validation at
  `scripts/eventbus/config.py:231` and `:237`.

## Verification (adversarial, HEAD `a39a7fd9e`)

- Already satisfied: `docs/24_eventbus/eventbus_07_configuration-and-operations.md:59`
  currently reads "`sse_idle_timeout` closes a `/subscribe` connection that receives no
  events within the period, and `sse_heartbeat_interval` controls the keep-alive
  comments." — which states the recorded contract exactly (no-events window,
  keep-alive-only heartbeat). No edit needed; this document's work is verification and
  archiving, and its Procedure step 1 becomes "confirm the sentence still matches"
  (re-verified at this HEAD).
- Citation drift recorded: the code comment moved `:261-262` → `:234` (refactor
  `526bf505d`/`513014bfe`); the constructor guards are at `config.py:231` (idle < 1.0)
  and `:237` (idle <= heartbeat), not `:357`.
- The original Assumptions phrasing "heartbeat resets the idle window" contradicted the
  Plan's UNK-01 literal reading and this document's own Details; corrected to "only real
  events extend the idle window; heartbeat frames keep the connection alive through
  proxies but do not extend the deadline".

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The Plan's recorded contract decision (UNK-01, literal reading: only real events
  extend the idle window; heartbeat frames keep the connection alive through proxies but
  do not extend the deadline) is the contract this sentence must state; the code-side
  correction (seq 04 document, landed upstream) and the sibling doc sentence (seq 05
  document) encode the same contract.
- This is a docs-only edit; no code, test, or config change accompanies it, so the
  doc-checker validation row (`rules/tool-gates.md`) is the only gate.

## Design decisions

- Keep the contract sentence at
  `docs/24_eventbus/eventbus_07_configuration-and-operations.md:59` as-is (it already
  states the recorded contract), keeping the doc's existing structure/formatting (no
  heading, table, or front-matter changes; the doc checker's structural rules apply
  as-is). If a future edit regresses it, restore the recorded sentence shape.

## Alternatives considered

- Rewriting a whole paragraph or adding a new subsection: rejected — the Plan's Required
  Changes name one sentence per doc; a paragraph rewrite would exceed scope and risk the
  doc checker's Migration Notes/structure rules.

## Implementation
### Target file
`docs/24_eventbus/eventbus_07_configuration-and-operations.md`

### Procedure

1. Confirm the contract sentence at
   `docs/24_eventbus/eventbus_07_configuration-and-operations.md:59` still matches the
   recorded contract (verified at HEAD `a39a7fd9e`: "`sse_idle_timeout` closes a
   `/subscribe` connection that receives no events within the period, and
   `sse_heartbeat_interval` controls the keep-alive comments."). If a future edit
   regresses it, replace it with the recorded sentence in Details.
2. Leave the rest of the document untouched (no heading, table, or front-matter edits).

### Method

- Docs-only sentence edit; validation runs the doc checkers only.

### Details

- Contract source: Plan Phase 1 (UNK-01 literal reading) and the corrected code comment
  at `scripts/eventbus/subscribe_route.py:234` (seq 04 document, landed upstream).
- Sentence must not claim the heartbeat extends the deadline itself — that is the
  contradiction the Plan corrects.
- Recorded sentence (keep as-is unless it regresses): "`sse_idle_timeout` closes a
  `/subscribe` connection that receives no events within the period, and
  `sse_heartbeat_interval` controls the keep-alive comments."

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

- `docs/24_eventbus/eventbus_07_configuration-and-operations.md:59` states the recorded
  contract (verified at HEAD `a39a7fd9e`); the doc checkers pass; no line of the file
  changed.

## Out of Scope

- Any other sentence or section of this document.
- The sibling sentence in `docs/24_eventbus/eventbus_03_dlq_operations.md` (seq 05
  document).
- Code, test, or config changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm the contract sentence at `:59` matches the recorded contract | Completed | 20261225 | 20261225 | Verified at HEAD `a39a7fd9e`; sentence already correct |
| 2 | Run the validation sequence (`rules/toolchain.md`) — doc checkers | Completed | 20261225 | 20261225 | `check_docs_quality.py` exit 0; `check_docs_structure.py` all checks passed; `:59` re-verified at memo3 execution (sentence intact, no edit needed) |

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
- **Related target files**: `docs/24_eventbus/eventbus_07_configuration-and-operations.md`