## Goal

- Satisfy REQ-004: update the quoted filter string in
  `skills/code-implementation/workflow-edge.md` (the delegated-run filter sentence at
  `:127`) so the edge skill's quoted copy of the documented filter matches the new rule text.

## Verification (adversarial, HEAD `a39a7fd9e`)

- Site and context current: `:125` paragraph start, `:127` the backticked filter line,
  `:128-130` continuation. Re-verified after HEAD's own `a39a7fd9e` commit touched
  `skills/`; positions unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The rule-text row (seq 01) lands the same exclusion in the same commit; the quote is a
  copy of the documented filter, so quote/rule divergence is the stale-claim failure mode.

## Design decisions

- Append ` and not benchmark` inside the backticked `-m` string at `:127`, keeping the
  sentence's structure and the following clause ("because selection counts depend on the
  filter the trace database was built with") intact.

## Alternatives considered

N/A: one quoted string, one mechanical edit.

## Implementation
### Target file
`skills/code-implementation/workflow-edge.md`
### Procedure

1. Append `and not benchmark` to the backticked filter string at
   `skills/code-implementation/workflow-edge.md:127`.

### Method

- Text-level edit to one quoted string.

### Details

- Verified at HEAD `3ed3f89d0`: `:127` is the line carrying
  `` `-m "not integration and not production_paths_allowed and not repo_scan"` `` inside
  the paragraph that starts at `:125`; the paragraph continues at `:128-130` about
  `-n logical` and the serial selection run, and needs no change.

## Compatibility considerations

- None beyond the quote/rule alignment.

## Security considerations

N/A: no trust-boundary change; documentation text.

## Rollback considerations

N/A: revert the commit — one quoted string, no state.

## Validation plan

- `rg -c -F 'and not benchmark' skills/` → one hit in this file joins the others (AC-6).
- `rg -n -F 'and not production_paths_allowed and not repo_scan"' skills/` → no stale
  full-form quote remains (AC-6 negative search, with seq 06-10).

## Completion criteria

- The quoted string at `:127` ends at `and not benchmark"`; no other line changed.

## Out of Scope

- The other five quote sites (seq 06-10); `rules/toolchain.md` (seq 01).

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
- **Related target files**: `skills/code-implementation/workflow-edge.md`