## Goal
- Rewrite ADR-013's `Data Ownership and Persistence` paragraph so it separates the absence of a persistent authorization database from explicit ownership of in-memory runtime authorization state, and replace the `Ongoing Risks` statement that says the token encodes the consumer identity (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit

- Target file: the `Data Ownership and Persistence` paragraph (line 240, section heading at line 238) and the `Ongoing Risks` bullet (line 188 heading, bullet at line 191) of `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`; terminology and editorial fixes in the two edited passages (`REQ-003`).
- Verified against current source in this pass: line 240 reads "Not applicable in the DB sense — this ADR governs a control-flow/validation boundary, not persisted state. The audit record (JSON lines, per-call) is the relevant persisted artifact and is covered by INV-05's requirement for no secret logging."; line 191 reads "Consumer identity binding assumes the token encodes the consumer identity."; line 197 uses the explicit `consumer_authorization` mapping. Decision Details confirmed at lines 89 (one-generation `AuthzGeneration` snapshot, token→principal map), 93 (runtime-only default, no config file write), 113 (`Restart baseline`), 115 (ownership of runtime authorization state), 116 (audit records are evidence, not state).
- Gate behavior re-confirmed from tool source: `_ERROR_SECTIONS` is `("Known Deviations", "Approval")` and `_WARNING_SECTIONS` at `tools/check_adr_preservation.py:87-92` includes `Data Ownership and Persistence`; WARNING means exit 0 with a sentence-level mapping in the change report. `### Ongoing Risks` (`:188`) sits under `## Consequences` (`:170`), outside both categories, so the risk-bullet replacement is not a flagged decision-item change.
- `Restart semantics` (DD-15 at line 113) is checked against the new summary, not edited; the Step 2 check found no contradiction (`REQ-005`).
- Cited identifiers are kept exactly: `config/eventbus.toml`, `consumer_authorization`, `auth_token`, `AuthzGeneration`, `scripts/eventbus/auth.py`, `log_authorization_change`, `log_privileged_action` (`REQ-003`). No test citations exist in the edited passages.

## Assumptions
- Every sentence of the rewrite is derived from text already in the ADR (Decision Details 9, 10, 15, 16, 17 and the Authentication Mechanism, Authorization Model, Persistence Semantics, Restart Semantics sections); no runtime-ownership claim beyond those decisions, and no wording implying JWT claims, embedded identity attributes, audit replay, or persisted runtime overrides (`REQ-001`, `REQ-002`).
- The rewrite is a decision restatement, so `check_adr_preservation.py` reports it as a WARNING decision-item change with exit 0 rather than an ERROR (`REQ-004`, `REQ-005`) — falsifiable by running the tool at implementation time.
- If `Restart semantics` contradicts the new summary, stop and report instead of editing it (`REQ-005`).
- Step 2 start conditions: no blocking Unknown (UNK-01 `False`), no dependency (`N/A: none`), no Plan-level target overlap (`check_plan_target_overlaps.py`: no findings).

## Design decisions
- Summary form: the persistence paragraph states one point per sentence and points to `Restart semantics` for the full lifecycle, so the two sections cannot drift apart.
- The DB limitation stays visible in the rewritten paragraph, alongside the runtime-ownership statements, so the section is not read as "the ADR owns no state" (`REQ-001`).
- The risk bullet is replaced with the issue's given wording rather than rephrased, so it states the adopted token-to-principal and `consumer_authorization` model (`REQ-002`).

## Alternatives considered
- N/A: wording-only clarification from decisions already recorded; no alternative was needed.

## Implementation
### Target file
`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`

### Procedure
1. Replace the `Data Ownership and Persistence` paragraph at line 240 with the concise summary; keep the DB limitation and the audit-record evidence point; do not duplicate `Restart semantics` (`REQ-001`).
2. Replace the `Ongoing Risks` bullet at line 191 with the issue's given replacement wording (`REQ-002`).
3. Apply the terminology and editorial fixes in the two edited passages; keep configuration keys and code identifiers exactly (`REQ-003`).
4. Run the text searches, the `Restart semantics` consistency check, and the named checkers; report each result with the sentence-level mapping; stop and report if `Restart semantics` contradicts the new summary (`REQ-004`, `REQ-005`).

### Verification findings (2026-12-02)

- Premise confirmed against the target file at this pass: the Data Ownership and Persistence paragraph read
  "Not applicable in the DB sense", the Ongoing Risks bullet read "assumes the token encodes the consumer
  identity", and the Decision Details read as recorded (9 one-generation snapshot and the token→principal map,
  10 runtime-only default with no config file write, 13 TTL semantics and carried-over expiry, 14 expiry sweep
  removing expired grants, 15 restart baseline reconstructed from config/eventbus.toml, 16 ownership of runtime
  authorization state in process memory, 17 audit records as evidence not state). Positions recorded at
  procedure generation are pre-change positions; the two passages are replaced by this cycle.
- Cross-section consistency check: the new summary agrees with Authorization generation, Persistence semantics,
  and Restart semantics, so no contradiction was reported and Restart semantics was not edited. The clause
  "discarded on expiry" rests on Decision Detail 14; the other clauses restate Decision Details 10, 15, 16,
  and 17. The sentence-level mapping is recorded here.
- Gate results as expected and reported, not passed silently: check_adr_preservation.py reports one WARNING for
  the Data Ownership and Persistence change with this mapping and no ERROR for this file; the Ongoing Risks
  bullet sits under Consequences, outside the ERROR and WARNING categories, so its replacement is not flagged.
  check_adr_structure.py, check_docs_quality.py, check_docs_content_policy.py, check_docs_japanese.py,
  check_workitem_structure.py (archived-status), and the fast gate set pass. Coverage gate: N/A —
  documentation-only cycle, no test step.
- Assumption falsified and resolved by owner decision on 2026-12-02: check_docs_structure.py failed because
  the target file was exactly at its recorded ceiling, 35654 bytes, and the required wording grew it to
  36193. Per the convention documented in tools/_docs_size_exceptions.py the ceiling was re-recorded at the
  accepted size with a dated comment naming this procedure; the gate passes. The wording was not shortened,
  because the paragraph must state the ownership point.
- Terminology note: the replacement bullet uses the issue's given wording, "token-to-principal mapping", while
  Decision Detail 9 uses "token→principal map". The bullet is kept as the issue's wording; the two forms name
  the same construct and the ADR body is not edited outside the two passages, so no editorial change was made.

### Method
- Two passage replacements in the hand-written ADR body; no Decision Detail, invariant, front matter, or generated guard block is changed (`REQ-004`).
- Term choices: `token-to-principal`, `runtime-only`, `process-local` used consistently (`REQ-003`).
- The change report carries the sentence-level mapping from each sentence of the rewritten paragraph to the Decision Detail it restates (9, 10, 15, 16, 17).

### Details
- Replacement wording for the risk bullet: `Consumer identity binding depends on the configured token-to-principal mapping and the explicit \`consumer_authorization\` mapping. The bearer token itself does not encode the consumer identity.`
- The rewritten persistence paragraph keeps these points, in order: no persistent authorization database; `config/eventbus.toml` is the baseline system of record; the EventBus authorization subsystem owns the effective `AuthzGeneration` in process memory; runtime overrides are not persisted and are discarded on expiry or restart; restart reconstruction uses only the baseline configuration; audit records are evidence, not a reconstruction source; the full lifecycle stays in `Restart semantics`; the audit record remains covered by INV-05's no-secret-logging requirement.

## Compatibility considerations
- No authentication or authorization behavior change; no code, test, or configuration change (`REQ-004`).
- The other ADRs and the ADR Index are not edited; this plan is scheduled after `adrdocs001` to `adrdocs004`, none of which touches this ADR.

## Security considerations
- N/A: wording change only; the no-secret-logging point for audit records is preserved (`REQ-001`).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Text search | `rg -F "Not applicable in the DB sense" docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`, `rg -F "encodes the consumer identity" docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | The first phrase is replaced by text that keeps the DB limitation and adds runtime ownership; the second has no match (`AC-001`, `AC-002`) |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Cross-section consistency check | Manual comparison of the new summary with `Authorization generation`, `Persistence semantics`, and `Restart semantics` | No contradiction; any mismatch is reported, not edited (`AC-001`) |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | ADR structure gate | `uv run python tools/check_adr_structure.py` | Pass (exit 0) (`AC-003`) |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Preservation gate | `uv run python tools/check_adr_preservation.py` | WARNING for the `Data Ownership and Persistence` change with the sentence-level mapping to Decision Details 9, 10, 15, 16, 17; no ERROR (`AC-003`, `AC-004`) |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Content policy gate | `uv run python tools/check_docs_content_policy.py` | Pass (exit 0) (`AC-003`) |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | Path-keyed gates for the changed docs file | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/run_validation_gates.py` | Pass for all matched rows (`AC-003`) |

## Completion criteria
- The ADR distinguishes the absence of a persistent authorization DB from ownership of runtime state, and the new section agrees with `Authorization generation`, `Persistence semantics`, and `Restart semantics` (`AC-001`).
- The ADR no longer says the token encodes the consumer identity, and the risk statement matches the token-to-principal and `consumer_authorization` model (`AC-002`).
- The Markdown stays valid and the ADR checks pass, with the sentence-level mapping for the persistence-section change reported (`AC-003`).
- No behavior change, no Decision Detail or invariant changed, and no wording implying JWT claims, embedded identity attributes, audit replay, or persisted runtime overrides (`AC-004`).

## Out of Scope
- Persisting runtime overrides or generation numbers; replaying audit logs to rebuild authorization state; the bearer-token format; JWT, OAuth, or mTLS; consumer authorization mappings; editing `Restart semantics` (report a mismatch instead of editing it).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `Data Ownership and Persistence` paragraph (`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`) | Completed | 20261202-092014 | 20261202-092014 | the paragraph is replaced with the one-point-per-sentence summary; the DB limitation and the audit-record evidence point are kept and the full lifecycle is left to Restart semantics |
| 2 | Replace the `Ongoing Risks` bullet (`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`) | Completed | 20261202-092014 | 20261202-092014 | the risk bullet is replaced with the issue's given wording; both text searches return no match |
| 3 | Terminology and editorial pass (`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`) | Completed | 20261202-092014 | 20261202-092014 | no editorial defect found in the two edited passages; configuration keys and code identifiers kept exactly; the token-to-principal versus token-principal map forms both name the Decision Detail 9 construct and the bullet keeps the issue wording |
| 4 | Verification and gate report (`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`) | Completed | 20261202-092014 | 20261202-092014 | cross-section consistency check found no contradiction so Restart semantics was not edited; check_adr_preservation.py reports the expected WARNING for Data Ownership and Persistence with the sentence-level mapping and no ERROR for this file; ADR structure, docs quality, content policy, japanese pass; docs structure first failed at the recorded size ceiling and passes after the ceiling was re-recorded at the accepted size by owner decision; coverage gate N/A |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded at procedure generation | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | Doc Change | Pending | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261201-174059_adrdocs005_adr-013-runtime-ownership.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-194841_adrdocs005_adr-013-runtime-ownership.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-212033
- **Related target files**: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
