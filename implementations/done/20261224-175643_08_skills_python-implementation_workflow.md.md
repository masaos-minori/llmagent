## Goal

- Satisfy REQ-004: update the quoted filter string in
  `skills/python-implementation/workflow.md` (the wider-suite sentence at `:349`) so the
  skill's quoted copy of the documented filter matches the new rule text.

## Verification (adversarial, HEAD `a39a7fd9e`)

- Site and context current: `:349` the wider-suite sentence, `:350-353` the trailing run
  mechanics paragraph (no change). Re-verified after HEAD's own `a39a7fd9e` commit touched
  `skills/`; position unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The rule-text row (seq 01) lands the same exclusion in the same commit; the quote is a
  copy of the documented filter, so quote/rule divergence is the stale-claim failure mode.

## Design decisions

- Append ` and not benchmark` inside the quoted `-m` string at `:349`, keeping the command
  structure (`uv run pytest tests/ -n logical -m "..."`) and the `(`rules/toolchain.md`
  section 6)` citation intact.

## Alternatives considered

N/A: one quoted string, one mechanical edit.

## Implementation
### Target file
`skills/python-implementation/workflow.md`
### Procedure

1. Append `and not benchmark` to the quoted filter in the wider-suite sentence at
   `skills/python-implementation/workflow.md:349`.

### Method

- Text-level edit to one quoted string.

### Details

- Verified at HEAD `3ed3f89d0`: `:349` is the sentence "The wider suite is `uv run pytest
  tests/ -n logical -m "not integration and not production_paths_allowed and not
  repo_scan"` (`rules/toolchain.md` section 6)." — the quote sits inside the sentence, and
  the trailing paragraph (`:350-353`) describes the run mechanics and needs no change.

## Compatibility considerations

- None beyond the quote/rule alignment.

## Security considerations

N/A: no trust-boundary change; documentation text.

## Rollback considerations

N/A: revert the commit — one quoted string, no state.

## Validation plan

- `rg -c -F 'and not benchmark' skills/` → one hit in this file joins the others (AC-6).
- `rg -n -F 'and not production_paths_allowed and not repo_scan"' skills/` → no stale
  full-form quote remains (AC-6 negative search, with seq 06/07/09-11).

## Completion criteria

- The quoted string at `:349` ends at `and not benchmark"`; no other line changed.

## Out of Scope

- The other five quote sites (seq 06/07/09-11); `rules/toolchain.md` (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the quoted filter per Implementation > Procedure/Method/Details | Completed | 20261225 | 20261225 | |
| 2 | Run the validation sequence (`rules/toolchain.md` section 6/7 commands) | Completed | 20261225 | 20261225 | |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261224-111434_taudit003_benchmark-group-filter.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-143410_taudit003_benchmark-group-filter.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-175643
- **Related target files**: `skills/python-implementation/workflow.md`