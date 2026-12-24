## Goal
State that Related ADRs links need not be reciprocal (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- The bullet list of the `## ADR Authority Model` section.

## Assumptions
- The list has four bullets; the second begins `Dependency edges are typed`.

- The index section Intentional Circular References lists the intentional bidirectional pairs.

## Design decisions
- Add one bullet after the `Dependency edges are typed` bullet.

## Alternatives considered
- Adding 27 back-links: rejected in the Plan Design.

## Implementation
### Target file
`docs/10_adr/adr_00_document-guide.md`

### Procedure
- After the bullet beginning `Dependency edges are typed:` add `- A `Related ADRs` entry names a record that the ADR depends on or amends; the link need not be reciprocal. Intentional bidirectional pairs are listed in the index section Intentional Circular References, and normative precedence is owned by the authority graph, not by these lists.`

### Method
- Use Edit anchored on the end of the `Dependency edges are typed` bullet (read it first; it is one long line).

### Details
- Do not change the generated guard sections.

## Compatibility considerations
- Documentation only; the guide is not an Approval Record and the index is untouched.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/check_adr_authority.py`

## Completion criteria
- The guide contains the bullet and the checkers pass.

## Out of Scope
- Other guide sections.

- Back-links, front matter `related` lists, `config/adr_authority.toml`, and the index.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied; ADR checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Applied; ADR checkers and gates pass |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-122338_adrimp006_adr-related-links-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-122902_adrimp006_adr-related-links-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-125601
- **Related target files**: `docs/10_adr/adr_00_document-guide.md`
