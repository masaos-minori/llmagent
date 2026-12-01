# docs(adr-013): clarify runtime authorization ownership and consumer identity binding

## Priority
Medium

## Summary
In `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`, replace the incomplete `Data Ownership and Persistence` paragraph with a summary that separates "no persistent authorization database" from "explicit ownership of in-memory runtime authorization state", and correct the risk statement that says the token encodes the consumer identity. Documentation only.

## Background
Evidence (Explicit in docs, 2026-12-01):
- `## Data Ownership and Persistence` (line 238-240) says only "Not applicable in the DB sense — this ADR governs a control-flow/validation boundary, not persisted state", then names the audit record.
- The ADR defines the one-generation invariant with an immutable `AuthzGeneration` snapshot (Decision Detail 9, line 89), the runtime-only default of the admin endpoint (Decision Detail 10, line 93), and the ownership of runtime authorization state by the EventBus authorization subsystem (`AuthzGeneration` publication in `scripts/eventbus/auth.py`, Decision Detail 16, line 115).
- `### Ongoing Risks` (line 188) says at line 191 "Consumer identity binding assumes the token encodes the consumer identity", while the adopted model uses the token-to-principal map and a separate `consumer_authorization` mapping (lines 89 and 197).

## Problem
The persistence section reads as if the ADR owns no state, although it defines runtime state and its lifecycle; the risk statement describes a token model (identity embedded in the token) that the ADR does not adopt.

## Reason for Change
Both defects affect the reader's picture of the authorization state model. One review of authentication, authorization, persistence, and restart semantics fixes both without a behavior change. The priority is Medium: no decision depends on the wrong wording.

## Implementation Intent
- Rewrite `Data Ownership and Persistence` as a concise summary: ADR-013 owns no persistent authorization database; `config/eventbus.toml` is the baseline system of record; the EventBus authorization subsystem owns the effective `AuthzGeneration` in process memory; runtime overrides are not persisted and are discarded on expiry or restart; restart reconstruction uses only the baseline configuration; audit records are evidence, not a reconstruction source; the full lifecycle stays in `Restart semantics` (do not duplicate it).
- Replace line 191 with: "Consumer identity binding depends on the configured token-to-principal mapping and the explicit `consumer_authorization` mapping. The bearer token itself does not encode the consumer identity."
- Use `token-to-principal`, `runtime-only`, and `process-local` consistently; keep configuration keys and code identifiers exactly; fix punctuation, capitalization, and articles without changing meaning.

## Target Files or Areas
- `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`

## Required Changes
- Edit the two passages as above, checking each statement against the Authentication Mechanism, Authorization Model, Persistence Semantics, and Restart Semantics sections and Decision Details 9, 10, and 16.

## Constraints
- No authentication or authorization behavior changes; nothing may imply JWT claims, embedded identity attributes, audit replay, or persisted runtime overrides.
- Preserve configuration keys, code identifiers, invariant IDs, front matter, and generated guard blocks.
- Do not change a Decision Detail or an invariant.

## Acceptance Criteria
- The ADR distinguishes the absence of a persistent authorization DB from ownership of runtime state, and the new section agrees with `Authorization generation`, `Persistence semantics`, and `Restart semantics`.
- The ADR no longer says the token encodes the consumer identity, and the risk statement matches the token-to-principal and `consumer_authorization` model.
- The Markdown stays valid and the ADR checks pass.

## Testing Expectations
- Search for `Not applicable in the DB sense` and `encodes the consumer identity`; the first is replaced with text that keeps the DB limitation and adds runtime ownership, and the second is gone.
- Run `tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_docs_content_policy.py`, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
This issue is the documentation change.

## Out of Scope
- Persisting runtime overrides or generation numbers; replaying audit logs to rebuild authorization state.
- Changing the bearer-token format; introducing JWT, OAuth, or mTLS; changing consumer authorization mappings.

## Dependencies
- None. Schedule after the High-priority issues `adrdocs001` to `adrdocs004`.

## Unresolved Questions
- 不明: whether `tools/check_adr_preservation.py` treats the rewritten section as a decision-item change; the implementer runs it and reports.
- Assumption: the Restart semantics section is already accurate; the implementer checks it against the new summary and reports a mismatch instead of editing it.

## AI Implementation Instruction
- Edit only the two passages; derive each statement from text already in the ADR.
- Stop and report if the Restart semantics section contradicts the new summary.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261201-174059
- **Related target files**: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
