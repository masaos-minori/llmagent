# Python Test and Fix — Edge Cases

Sections of `workflow.md` that apply only to a minority of cycles, moved here verbatim. Load
this file only when the trigger written in the matching place of `workflow.md` holds, and
follow the section it names. The main workflow keeps every heading, so a citation by section
name still resolves there.

### Cycle scope

The testmon notes moved out of Step 10. The tool that decides the cycle scope is
`tools/select_cycle_tests.py`; the escalation table, the freshness rule, and the fallback behavior
are in the `Cycle scope` section of `skills/code-implementation/workflow-edge.md`, which is the
single copy of that table for both skills, so this section does not restate it.

Plain `--testmon` is deactivated whenever `-m` is given (testmon prints "selection
automatically deactivated because -m was used") and then runs every test, so always pair `-m`
with `--testmon-forceselect`, which is what the tool's selection run uses. `--testmon-noselect` is
the testmon option that deselects nothing; `--testmon-forceselect` narrows the selection, so a
selection run is not a full run.

Every run the tool delegates applies the documented filter of `rules/toolchain.md` section 6,
`-m "not integration and not production_paths_allowed and not repo_scan and not benchmark"`, because selection
counts depend on the filter the trace database was built with.
