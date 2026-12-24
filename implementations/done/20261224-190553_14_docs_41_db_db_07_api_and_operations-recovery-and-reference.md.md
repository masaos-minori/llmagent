## Goal
Apply the ADR split (`REQ-005`) to `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`.

## Scope
**Release unit**: adr-split

## Assumptions
- The owner approved the split on 2026-12-24.

## Design decisions
- Meaning is unchanged; only ownership, identifiers, and references move.

## Alternatives considered
N/A: the Plan fixes the split boundary and identifier map.

## Implementation
### Target file
`docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
### Procedure
1. Replace (1 occurrence(s)):

~~~text
(ADR-008's operator-intervention posture)
~~~

with:

~~~text
(ADR-020's operator-intervention posture)
~~~

2. Replace (1 occurrence(s)):

~~~text
the `audit.sqlite` column of ADR-008's Recovery Policy Matrix.
~~~

with:

~~~text
the `audit.sqlite` column of ADR-020's Recovery Policy Matrix.
~~~

3. Replace (1 occurrence(s)):

~~~text
[ADR-008](../10_adr/adr_02_05_008_db-sqlite-store-separation.md) Decision Details #20
~~~

with:

~~~text
[ADR-020](../10_adr/adr_02_05_020_db-sqlite-store-recovery.md) DD-07
~~~

4. Replace (1 occurrence(s)):

~~~text
See ADR-008's Recovery Policy Matrix for
~~~

with:

~~~text
See ADR-020's Recovery Policy Matrix for
~~~

5. Replace (1 occurrence(s)):

~~~text
is the point INV-14 covers for this store
~~~

with:

~~~text
is the point ADR-020 INV-02 covers for this store
~~~

6. Replace (2 occurrence(s)):

~~~text
`recover_corruption()` call (ADR-008)
~~~

with:

~~~text
`recover_corruption()` call (ADR-020)
~~~

7. Replace (2 occurrence(s)):

~~~text
(ADR-008 Decision Details #20)
~~~

with:

~~~text
(ADR-020 DD-07)
~~~

8. Replace (1 occurrence(s)):

~~~text
moved from ADR-008's Recovery Policy Matrix
~~~

with:

~~~text
moved from ADR-008's store matrix
~~~

9. Replace (1 occurrence(s)):

~~~text
see [ADR-008](../10_adr/adr_02_05_008_db-sqlite-store-separation.md).
~~~

with:

~~~text
see [ADR-020](../10_adr/adr_02_05_020_db-sqlite-store-recovery.md).
~~~

### Method
Exact text replacement; each old text must occur the stated number of times.
### Details
See the Plan's Design section for the identifier map.

## Compatibility considerations
N/A: no code behavior or interface changes.

## Security considerations
N/A: no security decision changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py && uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The replacements are applied and the validation command passes.

## Out of Scope
- Any change to a decision or to code behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in Implementation > Procedure | Completed | 20261224-192537 | 20261224-192537 | Applied and verified: ADR checkers and full pytest pass. |
| 2 | Run the validation command | Completed | 20261224-192537 | 20261224-192537 | Applied and verified: ADR checkers and full pytest pass. |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261224-184931_adrsplit001_split-recovery-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-185705_adrsplit001_split-recovery-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-190553
- **Related target files**: `docs/41_db/db_07_api_and_operations-recovery-and-reference.md`
