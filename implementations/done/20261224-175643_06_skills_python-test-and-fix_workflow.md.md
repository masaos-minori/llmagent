## Goal

- Satisfy REQ-004: update the two quoted filter strings in
  `skills/python-test-and-fix/workflow.md` (the `--testmon-forceselect` command at `:316`
  and the Step 10 completion criterion at `:408`) so the skill's quoted copy of the
  documented filter matches the new rule text.

## Verification (adversarial, HEAD `a39a7fd9e`)

- Both sites and the surrounding context current: `:314` block start, `:315` short-form
  command (stays), `:316` target command; `:408` Step 10 bullet. Re-verified after HEAD's
  own `a39a7fd9e` commit touched `skills/`; positions unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions

- The rule-text row (seq 01) lands the same exclusion in the same commit; the skill quotes
  a documented command, so a divergence between quote and rule is exactly the stale-claim
  failure mode REQ-004 removes.
- The short-form command on the line above `:316` (`-m "not integration and not
  production_paths_allowed"`, the `--testmon-noselect` run) is unchanged — REQ-008/Out-of-Scope
  keeps short-form targeted commands as they are.

## Design decisions

- Append ` and not benchmark` inside the quoted `-m` string at both sites, keeping every
  other byte of the command lines (flags, `tests/` argument, trailing comments) intact.
- The `:408` criterion quotes the filter inside backticks within prose; only the string
  inside the quotes changes.

## Alternatives considered

N/A: two quoted strings, one mechanical edit each.

## Implementation
### Target file
`skills/python-test-and-fix/workflow.md`
### Procedure

1. Append `and not benchmark` to the quoted filter in the `--testmon-forceselect` command
   at `skills/python-test-and-fix/workflow.md:316`.
2. Append `and not benchmark` to the quoted filter in the Step 10 completion criterion at
   `skills/python-test-and-fix/workflow.md:408`.

### Method

- Text-level edits to two quoted strings; no command structure changes.

### Details

- Verified at HEAD `3ed3f89d0`: `:316` is the second command of the `bash` block starting
  at `:314` (the `--testmon-noselect` line at `:315` carries the short form and stays);
  `:408` is the Step 10 bullet of the completion-criteria list.

## Compatibility considerations

- None beyond the quote/rule alignment: the skill's delegated runs now deselect the
  benchmark group, matching `rules/toolchain.md` section 6.

## Security considerations

N/A: no trust-boundary change; documentation text.

## Rollback considerations

N/A: revert the commit — two quoted strings, no state.

## Validation plan

- `rg -c -F 'and not benchmark' skills/` → the two hits in this file join the others
  (AC-6, with seq 07-11).
- `rg -n -F 'and not production_paths_allowed and not repo_scan"' skills/ --glob '!**/workflow*'`
  → no stale full-form quote remains outside the updated files (AC-6 negative search).

## Completion criteria

- Both quoted strings end at `and not benchmark"`; the short-form command at `:315` and
  every other line of the file are byte-identical.

## Out of Scope

- The short-form commands in the four other `skills/` files (REQ-008); the other five
  quote sites (seq 07-11); `rules/toolchain.md` (seq 01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the two quoted filters per Implementation > Procedure/Method/Details | Completed | 20261225 | 20261225 | |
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
- **Related target files**: `skills/python-test-and-fix/workflow.md`