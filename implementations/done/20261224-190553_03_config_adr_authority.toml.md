## Goal
Apply the ADR split (`REQ-004`) to `config/adr_authority.toml`.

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
`config/adr_authority.toml`
### Procedure
1. Replace (1 occurrence(s)):

~~~text
decision_target = "db.recovery-separation"
primary_adr = "ADR-008"
~~~

with:

~~~text
decision_target = "db.store-separation"
primary_adr = "ADR-008"
supplemental_adrs = []

[[authority]]
decision_target = "db.recovery"
primary_adr = "ADR-020"
~~~

2. Replace (1 occurrence(s)):

~~~text
limit = "separation, lifecycle, and recovery classification of audit.sqlite as one of the separated SQLite stores" },
~~~

with:

~~~text
limit = "separation and lifecycle of audit.sqlite as one of the separated SQLite stores" },
  { adr = "ADR-020", limit = "recovery classification of audit.sqlite" },
~~~

3. Replace (1 occurrence(s)):

~~~text
ADR-008 owns the separation, lifecycle, and recovery classification of audit.sqlite as one of the seven stores.
~~~

with:

~~~text
ADR-008 owns the separation and lifecycle of audit.sqlite as one of the seven stores.
~~~

4. Replace (1 occurrence(s)):

~~~text
[[adr_edge]]
from = "ADR-008"
to = "ADR-002"
~~~

with:

~~~text
[[adr_edge]]
from = "ADR-008"
to = "ADR-020"
edge_type = "Reference"
intentional = true
note = "ADR-008 names ADR-020 as the owner of recovery and schema-mismatch handling."

[[adr_edge]]
from = "ADR-020"
to = "ADR-008"
edge_type = "Reference"
intentional = true
note = "ADR-020 applies to the stores that ADR-008 separates."

[[adr_edge]]
from = "ADR-020"
to = "ADR-006"
edge_type = "Reference"

[[adr_edge]]
from = "ADR-020"
to = "ADR-018"
edge_type = "Reference"

[[adr_edge]]
from = "ADR-008"
to = "ADR-002"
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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261224-184931_adrsplit001_split-recovery-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-185705_adrsplit001_split-recovery-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-190553
- **Related target files**: `config/adr_authority.toml`
