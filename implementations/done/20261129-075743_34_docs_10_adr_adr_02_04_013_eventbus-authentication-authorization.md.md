## Goal

Add the new ADMIN decommission route to the role-route enumeration of ADR-013 Decision Detail 2
(REQ-001; AC-1, AC-8).

## Scope
**Release unit**: N/A: evidence row for the retention-core unit

- Updates `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` (Plan row 34).

## Assumptions

- Document 27 lands the route before this row runs (Plan step 7 wording: "after the route lands").
- The ADR already states the Admin role set as a route enumeration, so only the enumeration line
  changes; the role model, token model, and invariants are unchanged.

## Design decisions

- Edit only the Admin bullet of Decision Detail 2 (`:75`), which currently lists
  `POST /admin/topics/authorization`, and append the new route with its method and path template.
- Do not restate the ADR's role semantics here: the enumeration is the contract this Plan changes,
  and INV-07 (non-additive roles) already covers the new route without amendment.

## Alternatives considered

- Recording the route only in the manifest and leaving the ADR enumeration as a subset — rejected:
  Decision Detail 2 is the normative route-to-role mapping, and a manifest that names an Admin route
  the ADR does not list is a documented contract divergence.

## Implementation
### Target file
`docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`

### Procedure

- Decision Detail 2, Admin bullet (`:75`): add `POST /admin/consumers/{consumer_id}/decommission`
  beside the existing Admin route.
- Keep the following sentence (`:77`) about Admin not being a superset of Consumer unchanged; it now
  applies to the new route as well.
- Add no new invariant and no new Known Deviation entry: the route is a decision addition, not a
  deviation.

### Method

- One line added inside the existing enumeration list; keep the bullet's existing formatting.

### Details

- The Decision Detail 16 statement (`:115`) that runtime authorization overrides are never written to
  `eventbus.sqlite` stays true and unaffected: the decommission route writes participant state, not
  authorization state. If a reader could confuse the two, the enumeration line itself is the only
  place to name the route.

## Compatibility considerations

- This file sits exactly at its recorded size ceiling (35602 B), so document 25 must re-accept the
  `adr_02_04_013_eventbus-authentication-authorization.md` ceiling in the same commit group; the size
  gate fails otherwise.
- `tools/check_adr_preservation.py` compares against `HEAD` and reports a WARNING when Decision text
  changes; an addition to the enumeration is intended here, so record it rather than suppress it.

## Security considerations

- N/A: documentation of an authorization contract. The row exists so the ADMIN-only boundary of a
  destructive-capable route is recorded in the ADR that owns it.

## Rollback considerations

- N/A: revert the commit together with document 27.

## Validation plan

- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/check_adr_preservation.py`
- `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`

## Completion criteria

- AC-1 and AC-8: ADR-013 Decision Detail 2 lists the new route as an Admin route, the ADR checkers
  report no structural or reference finding, and the file passes the size gate at its re-accepted
  ceiling.

## Out of Scope

- The route implementation (document 27), the manifest entries (documents 29-30), and the EventBus
  operations documentation.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the new route to the Decision Detail 2 Admin enumeration | Completed | 20261129-112710 | 20261129-112710 | Implemented and validated 2026-11-29: Admin route enumeration extended; adr-structure/adr-reference/docs-structure pass; preservation WARNING for the added Decision sentence, mapping recorded for the commit message. |
| 2 | Run the ADR and documentation checkers in Validation plan (`rules/tool-gates.md`) | Completed | 20261129-112710 | 20261129-112710 | Implemented and validated 2026-11-29: Admin route enumeration extended; adr-structure/adr-reference/docs-structure pass; preservation WARNING for the added Decision sentence, mapping recorded for the commit message. |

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
- **Requirement ID**: `REQ-001` (approved registry and its ADMIN decommission route)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`
