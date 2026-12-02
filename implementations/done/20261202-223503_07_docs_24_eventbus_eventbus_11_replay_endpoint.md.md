# Implementation Procedure: docs/24_eventbus/eventbus_11_replay_endpoint.md

## Goal
- Name `get_latest_available_seq` (new) as the implementation reference for the retained-history bounds sentence, so the documented upper bound has an implementation behind it (REQ-005 documentation sync).

## Scope
**Release unit**: read-path change and its generated reference outputs

## Assumptions
- Evidence taken from the Plan's recorded revision `f7f7fcce38266111dfb769029b691db3ca98057f`; `check_evidence_freshness.py` reports this file unchanged since that revision.
- Step 3a correction: the Plan's row 7 evidence cited line 68 for the symbol reference; line 68 states both bounds and line 70 names `get_earliest_available_seq` as the enforcing implementation. The insertion point is the bounds sentence at line 68, and the reference style is the one line 70 already uses.
- The 410 response-body sentence at line 70 stays unchanged: it pins the body as exactly three keys, and this Plan does not add the upper bound to it (UNK-04).
- The file is 3902 B, under `MAX_SIZE` 32768 B.

## Design decisions
- The reference names the getter in `scripts/eventbus/retention.py` only, not a route, because the value is a read-path bound with no HTTP behavior of its own and no endpoint reports it.

## Alternatives considered
N/A: documentation-only change, no design alternative.

## Implementation
### Target file
`docs/24_eventbus/eventbus_11_replay_endpoint.md`

### Procedure
- In the bounds sentence at `docs/24_eventbus/eventbus_11_replay_endpoint.md:68`, add the implementation reference for the upper bound.

### Method
- Name the symbol as `get_latest_available_seq` in `scripts/eventbus/retention.py`, in the same parenthetical reference style `docs/24_eventbus/eventbus_11_replay_endpoint.md:70` uses for `get_earliest_available_seq`, so both bounds cite the same module.

### Details
- State where the value is reported (`/health` `retention` snapshot, per procedure 06) in the same sentence, so a reader is not left to infer which surface carries it. Do not restate the HTTP 410 rule or the offset rule.

## Compatibility considerations
- `tools/check_docs_consistency.py --domain eventbus` resolves `scripts/` function references, so this row must run after procedure 01 creates the symbol; otherwise the reference cannot resolve.
- The ADR bounds claim in `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md:98` and `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md:199` stay unchanged: their wording stays true with a read-path implementation (Plan consumer scan).

## Security considerations
N/A: documentation text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py docs/24_eventbus/eventbus_11_replay_endpoint.md` — passes (AC-005); companion validation row `tests/tools/test_check_docs_structure.py`.
- `uv run python tools/check_docs_consistency.py --domain eventbus` — the new symbol reference resolves against `scripts/eventbus/retention.py`.

## Completion criteria
- The bounds sentence names `get_latest_available_seq` as the implementation reference, and the cited symbol exists in the repository (AC-005).

## Out of Scope
- Adding `latest_available_seq` to the 410 response body or changing the three-key pin.
- The replay and subscribe check-order and side-effect-free sentences at line 70, which this Plan does not touch.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the implementation reference for the upper bound in the bounds sentence at line 68 | Completed | 20261203-003600 | 20261203-003700 | Plan Phase 3; REQ-005; run after procedure 01; Files: docs/24_eventbus/eventbus_11_replay_endpoint.md; bounds sentence gains the get_latest_available_seq implementation reference in the same reference style as line 70, and states that the value is reported through the /health retention snapshot |
| 2 | Run the documentation checkers (`check_docs_structure.py`, `check_docs_consistency.py --domain eventbus`) | Completed | 20261203-003600 | 20261203-003755 | rules/tool-gates.md rows for docs and domain checks; check_docs_structure.py all checks passed; check_docs_consistency.py --domain eventbus reports no issues; the HTTP 410 and offset sentences unchanged |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no standalone Unknown or Risk issue file is filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (update the pins this Plan changes)
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-215952_amem004_eventbus-retention-registry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-223503
- **Related target files**: `docs/24_eventbus/eventbus_11_replay_endpoint.md`
