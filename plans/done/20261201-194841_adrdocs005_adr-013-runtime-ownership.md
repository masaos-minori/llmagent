# Plan: docs(adr-013): clarify runtime authorization ownership and consumer identity binding

## Goal
- Rewrite ADR-013's `Data Ownership and Persistence` paragraph so it separates "no persistent authorization database" from "explicit ownership of in-memory runtime authorization state", and replace the risk statement that says the token encodes the consumer identity.

## Priority
Medium

## Scope
- **In-Scope**: the `## Data Ownership and Persistence` paragraph (line 240) and the `### Ongoing Risks` bullet (line 191) in `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`, plus terminology and editorial fixes in the two edited passages.
- **Out-of-Scope**: persisting runtime overrides or generation numbers; replaying audit logs to rebuild authorization state; changing the bearer-token format; introducing JWT, OAuth, or mTLS; changing consumer authorization mappings; editing the `Restart semantics` section (report a mismatch instead of editing it).
- **Dependencies**: `N/A: none`. Sequencing note: scheduled after the High-priority Plans `adrdocs001` to `adrdocs004`; none of them touches this ADR.

## Background
Step 2 verification (2026-12-01):
- Line 240 reads "Not applicable in the DB sense — this ADR governs a control-flow/validation boundary, not persisted state. The audit record (JSON lines, per-call) is the relevant persisted artifact and is covered by INV-05's requirement for no secret logging." — confirmed as quoted.
- Decision Detail 9 (line 89): the one-generation invariant, the immutable `AuthzGeneration` snapshot, the token→principal map, baseline generation 0 at startup publication.
- Decision Detail 10 (line 93): the runtime-only default — the admin endpoint updates `consumer_authorization` at runtime only, no config file write; a restart loses the runtime change unless made in `config/eventbus.toml`.
- Decision Detail 15 (line 113, `Restart semantics`): runtime overrides are never persisted; startup publishes the baseline generation from `config/eventbus.toml`; already accurate and consistent with the planned summary — no mismatch to report (issue assumption confirmed in Step 2).
- Decision Detail 16 (line 115): the EventBus authorization subsystem (`AuthzGeneration` publication in `scripts/eventbus/auth.py`) owns the runtime authorization state; overrides live in process memory only; the baseline source is `config/eventbus.toml`.
- Decision Detail 17 (line 116): audit records are evidence, not state, never replayed to rebuild it.
- Line 191 reads "Consumer identity binding assumes the token encodes the consumer identity." — confirmed as quoted; the adopted model is the token→principal map (line 89) and the explicit `consumer_authorization` mapping (line 197).
- Gate behavior resolved from `tools/check_adr_preservation.py`: the `## Data Ownership and Persistence` rewrite is in `_WARNING_SECTIONS` (`:87-92`) — a decision-item change requiring a sentence-level mapping in the change report, exit 0; line 191 is inside `### Ongoing Risks` under `## Consequences`, outside the ERROR and WARNING section categories, so it is not flagged as a decision-item change.

## Problem
The persistence section reads as if the ADR owns no state, although it defines runtime state and its lifecycle; the risk statement describes a token model (identity embedded in the token) that the ADR does not adopt.

## Reason for Change
Both defects affect the reader's picture of the authorization state model; one review fixes both without a behavior change. Priority Medium per the issue: no decision depends on the wrong wording.

## Implementation Intent
- Rewrite `Data Ownership and Persistence` as a concise summary: ADR-013 owns no persistent authorization database; `config/eventbus.toml` is the baseline system of record; the EventBus authorization subsystem owns the effective `AuthzGeneration` in process memory; runtime overrides are not persisted and are discarded on expiry or restart; restart reconstruction uses only the baseline configuration; audit records are evidence, not a reconstruction source; the full lifecycle stays in `Restart semantics` (do not duplicate it). Keep the INV-05 no-secret-logging point for the audit record.
- Replace line 191 with the issue's given wording: "Consumer identity binding depends on the configured token-to-principal mapping and the explicit `consumer_authorization` mapping. The bearer token itself does not encode the consumer identity."
- Use `token-to-principal`, `runtime-only`, and `process-local` consistently; keep configuration keys and code identifiers exactly; fix punctuation, capitalization, and articles without changing meaning.

## Requirements
- `REQ-001`: Rewrite the `Data Ownership and Persistence` paragraph (line 240) as the concise summary above; derive every statement from text already in the ADR (Decision Details 9, 10, 15, 16, 17, and the Authentication Mechanism, Authorization Model, Persistence Semantics, and Restart Semantics sections); do not duplicate the full lifecycle that stays in `Restart semantics`; keep the DB limitation visible.
- `REQ-002`: Replace line 191 with the issue's given replacement wording; no wording may imply JWT claims, embedded identity attributes, audit replay, or persisted runtime overrides.
- `REQ-003`: Terminology and editorial consistency in the edited passages: `token-to-principal`, `runtime-only`, `process-local` used consistently; configuration keys (`config/eventbus.toml`, `consumer_authorization`, `auth_token`) and code identifiers (`AuthzGeneration`, `scripts/eventbus/auth.py`, `log_authorization_change`, `log_privileged_action`) kept exactly; punctuation, capitalization, and articles fixed without changing meaning.
- `REQ-004`: No authentication or authorization behavior change; no Decision Detail or invariant changed; preserve invariant IDs, front matter, and generated guard blocks.
- `REQ-005`: Run `tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_docs_content_policy.py`, and `uv run python tools/run_validation_gates.py` and report results; carry the sentence-level mapping for the `## Data Ownership and Persistence` change (WARNING category from tool source); stop and report if the `Restart semantics` section contradicts the new summary (Step 2 check found no contradiction).

## Implementation Target Files
**Freeze status**: Frozen (Step 8b validation passed for every row; see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Modify: rewrite the `Data Ownership and Persistence` paragraph (`:240`) and the `Ongoing Risks` bullet (`:191`); terminology and editorial fixes in the two edited passages | The paragraph contradicts Decision Details 9, 10, 15, 16, 17; the risk bullet describes a token model the ADR does not adopt | `REQ-001`–`REQ-005` / `AC-001`–`AC-004` | Lines 240 and 191 confirmed as quoted (Step 2); Decision Details 9, 10, 15, 16, 17 confirmed at `:89,93,113,115,116`; `consumer_authorization` usage at `:197` confirmed (Step 2); `check_adr_preservation.py:87-92` WARNING category confirmed; `Restart semantics` consistency confirmed (Step 2) | N/A: no Python target; no test citations in the edited passages | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` (sections outside the target passages) | The Authentication Mechanism, Authorization Model, Persistence Semantics, Restart Semantics sections and Decision Details 9, 10, 16 are the derivation source for every statement in the rewrite; `Restart semantics` must be checked against the new summary, not edited | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` / `REQ-001`, `REQ-005` |
| `tools/check_adr_preservation.py` | Gate-behavior evidence for `REQ-005`: `## Data Ownership and Persistence` is a WARNING-category decision-item change requiring the sentence-level mapping; the `## Consequences` bullet is not an ERROR/WARNING category | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` / `REQ-005` |

## Acceptance Criteria
- `AC-001`: The ADR distinguishes the absence of a persistent authorization DB from ownership of runtime state, and the new section agrees with `Authorization generation`, `Persistence semantics`, and `Restart semantics` (`REQ-001`).
- `AC-002`: The ADR no longer says the token encodes the consumer identity, and the risk statement matches the token-to-principal and `consumer_authorization` model (`REQ-002`).
- `AC-003`: The Markdown stays valid and the ADR checks pass, with the sentence-level mapping for the persistence-section change reported (`REQ-005`).
- `AC-004`: No behavior change, no Decision Detail or invariant changed, no wording implying JWT claims, embedded identity attributes, audit replay, or persisted runtime overrides (`REQ-002`, `REQ-004`).

## Tests
- `T-001`: Search for `Not applicable in the DB sense` and `encodes the consumer identity`; the first is replaced with text that keeps the DB limitation and adds runtime ownership, and the second is gone (`REQ-001`, `REQ-002`).
- `T-002`: Check the `Restart semantics` section against the new summary; report any mismatch instead of editing it (`REQ-001`, `REQ-005`); Step 2 pre-check found no contradiction.
- `T-003`: Run `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_preservation.py`, `uv run python tools/check_docs_content_policy.py`, and `uv run python tools/run_validation_gates.py`; report each result (`REQ-005`).

## Documentation Impact
N/A: this Plan's target file is itself the documentation change; no other document requires updating.

## Assumptions
- The `Restart semantics` section is already accurate; confirmed in Step 2 (DD-15 at line 113 matches the planned summary) — re-checked at implementation time; a mismatch is reported, not edited.
- Every sentence of the rewrite can be derived from text already in the ADR; falsifiable by the sentence-level mapping in the change report.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tools/check_adr_preservation.py` treats the rewritten section as a decision-item change | None remaining: `## Data Ownership and Persistence` is in `_WARNING_SECTIONS` (`check_adr_preservation.py:87-92`) → WARNING with sentence-level mapping, exit 0; the `### Ongoing Risks` bullet sits under `## Consequences` (`:188` heading inside `## Consequences` at `:170`), outside the checked categories | Resolved from tool source (checked in Step 2); confirm by running the tool at implementation time per the issue's instruction | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |

## Design
- Wording-only status clarification: the persistence paragraph gains runtime-ownership statements already decided by Decision Details 9, 10, 15, 16, 17, without duplicating the `Restart semantics` lifecycle; the risk bullet is corrected to the adopted token-to-principal model. No behavior, schema, or security decision is introduced. No design decision is left open.

## Implementation steps
1. **Phase 1: Rewrite Data Ownership and Persistence** (REQ-001; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`)
   - [ ] Replace the paragraph at `:240` with the concise summary; keep the DB limitation and the audit-record evidence point; do not duplicate `Restart semantics` (`REQ-001`; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`).
2. **Phase 2: Replace the risk bullet** (REQ-002; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`)
   - [ ] Replace line 191 with the issue's given replacement wording (`REQ-002`; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`).
3. **Phase 3: Terminology and editorial pass** (REQ-003; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`)
   - [ ] Apply the terminology and editorial fixes in the two edited passages; keep configuration keys and code identifiers exactly (`REQ-003`; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`).
4. **Phase 4: Verification and gate report** (REQ-004, REQ-005; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`)
   - [ ] Run `T-001` searches, `T-002` consistency check, and the `T-003` checkers; report each result with the sentence-level mapping; stop and report if `Restart semantics` contradicts the new summary (`REQ-004`, `REQ-005`; `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Text search | `rg -F "Not applicable in the DB sense" docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` and `rg -F "encodes the consumer identity" docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | The first phrase is replaced (DB limitation kept plus runtime ownership); the second has no match |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | ADR structure gate | `uv run python tools/check_adr_structure.py` | Pass (exit 0) |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Preservation gate | `uv run python tools/check_adr_preservation.py` | WARNING for the `## Data Ownership and Persistence` change with the sentence-level mapping to Decision Details 9, 10, 15, 16, 17; no ERROR |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Content policy gate | `uv run python tools/check_docs_content_policy.py` | Pass (exit 0) |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Path-keyed gates for the changed docs file | `uv run python tools/run_validation_gates.py` | Pass for all matched rows |

## Risks
- **Risk**: the rewrite could state runtime-ownership claims beyond what the ADR already decides (e.g., implying persisted generations or audit replay) → **Mitigation**: derive every sentence from Decision Details 9, 10, 15, 16, 17; the sentence-level mapping in the change report is the check.
- **Risk**: `tools/check_adr_preservation.py` reports the persistence-section change as a decision-item WARNING, which the constraint "Do not change a Decision Detail or an invariant" might seem to forbid → **Mitigation**: the rewrite restates decisions already recorded (the mapping names the Decision Detail for each sentence); it adds no new decision, and the gate accepts a WARNING with mapping.
- **Risk**: the new summary could duplicate the `Restart semantics` lifecycle and later drift from it → **Mitigation**: keep the summary at one-sentence-per-point form and point to `Restart semantics` for the full lifecycle.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: rewrite Data Ownership and Persistence (`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`) | Completed | — | 20261202-092030 |  |
| 2 | Phase 2: replace the risk bullet (`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`) | Completed | — | 20261202-092030 |  |
| 3 | Phase 3: terminology and editorial pass (`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`) | Completed | — | 20261202-092030 |  |
| 4 | Phase 4: verification and gate report (`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`) | Completed | — | 20261202-092030 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded at plan generation | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-212033_01_docs_10_adr_adr_02_04_013_eventbus-authentication-authorization.md.md | 1,2,3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-174059_adrdocs005_adr-013-runtime-ownership.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-194841
- **Evidence revision**: 5957ae6ac6e25df96dffa323f6f286b78627f70e
- **Related target files**: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; line 240 as quoted and Decision Details 9, 10, 15, 16, 17 confirmed (Step 2) | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | 1 | AC-001 | T-001, T-002 | Confirmed by repository evidence |
| REQ-002 | Implementation Intent; line 191 as quoted; adopted model at `:89` and `:197` confirmed (Step 2) | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | 2 | AC-002, AC-004 | T-001 | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | 3 | AC-003 | T-003 | Explicit in issue |
| REQ-004 | Constraints | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | 4 | AC-004 | T-003 | Explicit in issue |
| REQ-005 | Testing Expectations; gate categories confirmed from tool source (Step 2) | `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | 4 | AC-003 | T-003 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-212033 -->
