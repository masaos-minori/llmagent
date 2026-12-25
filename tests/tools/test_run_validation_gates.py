"""Unit tests for tools/run_validation_gates.py.

Covers the four surfaces the plan's validation table exercises: path-to-gate selection
(REQ-002), result classification into the canonical vocabulary (REQ-005), fast-vs-full
mode gate sets (REQ-003), and the drift invariant against the real rules/tool-gates.md (REQ-006).

``run_gate`` results come from an injected runner callable rather than ``unittest.mock``,
so the mock-patch-targets checker never sees a module-level patch target to complain about.
"""

from __future__ import annotations

import shlex
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import yaml

from tools.run_validation_gates import (
    CHANGED_FILES_SENTINEL,
    COMMIT_ONLY_HOOKS,
    MODE_FAST,
    MODE_FULL,
    ROUTING_GATES,
    SOURCE_ROUTING,
    SOURCE_TOOLCHAIN,
    TOOLCHAIN_GATES,
    Gate,
    Runner,
    _checker_id_from_cell,
    _checker_id_from_command,
    _expand_changed_files,
    _parse_routing_run_cells,
    _resolve_argv,
    _split_md_row,
    adapt_ci_parity,
    adapt_full_commands,
    build_parser,
    classify,
    drift_report,
    parse_args,
    parse_precommit_hooks,
    run_gate,
    run_gates,
    select_gates,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ROUTING_MD = REPO_ROOT / "rules/tool-gates.md"
PRECOMMIT_CONFIG = REPO_ROOT / ".pre-commit-config.yaml"


def _runner_for(*returncodes: int) -> Runner:
    """Return a fake ``Runner`` yielding ``returncodes`` in order (last repeats)."""
    sequence = list(returncodes)
    index = 0

    def _run(
        argv: list[str], env: dict[str, str] | None
    ) -> subprocess.CompletedProcess:
        nonlocal index
        if sequence:
            code = sequence[index] if index < len(sequence) else sequence[-1]
        else:
            code = 0
        index += 1
        return subprocess.CompletedProcess(args=argv, returncode=code)

    return _run


# --- id derivation (guards the relative-path regex fix) --------------------------


def test_checker_id_from_relative_tool_path():
    """A repo-relative ``tools/<name>.py`` token yields the basename, not the first argv."""
    got = _checker_id_from_command(
        ("uv", "run", "python", "tools/manage_workitem_stage.py", "detect-stale")
    )
    assert got == "manage_workitem_stage:detect-stale"


def test_checker_id_matches_across_sources():
    """Every mapping id equals the id derived from the equivalent rules/tool-gates.md Run cell."""
    for gate in ROUTING_GATES:
        command_line = " ".join((gate.full_command or gate.command)[0])
        from_cell = _checker_id_from_cell(f"`{command_line}`")
        assert gate.checker_id == from_cell


# --- markdown table row splitting (guards the escaped-pipe fix) ------------------


def test_split_md_row_keeps_escaped_pipe_inside_code_span():
    """Pipes inside a code span (or escaped as ``\\|``) do not split the row into cells."""
    row = r"| Trigger `a`\|`b` | `run --format json\|csv` | notes |"
    cells = _split_md_row(row.strip("|"))
    assert len(cells) == 3
    assert cells[1].strip() == "`run --format json|csv`"


# --- selection (REQ-002) --------------------------------------------------------


def test_selection_docs_only_fast_mode():
    """A docs-only diff selects docs-pattern routing gates and nothing else in fast mode."""
    selected = select_gates(["docs/pages/guide.md"], MODE_FAST)
    names = {gate.name for gate in selected}
    assert names >= {"check_docs_japanese", "manage_frontmatter"}
    # Fast mode never runs the toolchain sequence.
    assert not any(gate.source == SOURCE_TOOLCHAIN for gate in selected)
    # Patternless (manual/content-based) checkers are never auto-selected.
    assert "check_compat_shims" not in names
    assert "generate_reference_table_mcp" not in names


def test_adr_edit_does_not_auto_select_preservation_check():
    """check_adr_preservation is content-based (rules/tool-gates.md: only for an ADR shortened or
    reworded without changing its decisions), so an ADR edit never selects it, while the
    gate keeps its routing mapping entry for the drift check."""
    adr_path = "docs/10_adr/adr_01_index.md"
    for mode in (MODE_FAST, MODE_FULL):
        names = {gate.name for gate in select_gates([adr_path], mode)}
        assert "check_docs_structure" in names
        assert "check_adr_preservation" not in names
    gate = next(g for g in ROUTING_GATES if g.name == "check_adr_preservation")
    assert gate.patterns == ()


def test_docs_content_policy_gate_runs_strict_like_ci() -> None:
    """CI runs this checker with --strict; a lenient local gate lets a warning reach master."""
    gate = next(g for g in ROUTING_GATES if g.name == "check_docs_content_policy")
    assert gate.command == (
        ("uv", "run", "python", "tools/check_docs_content_policy.py", "--strict"),
    )
    rules = (REPO_ROOT / "rules" / "tool-gates.md").read_text(encoding="utf-8")
    assert f"`{gate.display_command}`" in rules


def test_manage_frontmatter_gate_command_is_valid_subcommand():
    """The manage_frontmatter gate must invoke a valid report-only CLI subcommand.

    Regression guard for the ``add-missing|dedupe-lists`` argv token that made the
    gate a permanent argparse usage-error Fail (exit 2).
    """
    gate = next(g for g in ROUTING_GATES if g.name == "manage_frontmatter")
    valid_subcommands = {
        "add-missing",
        "dedupe-lists",
        "merge-related",
        "rename-category-to-area",
        "classify",
    }
    for argv in gate.command:
        subcommand = argv[argv.index("tools/manage_frontmatter.py") + 1]
        assert subcommand in valid_subcommands
        assert "|" not in subcommand
        assert "--fix" not in argv


def test_selection_scripts_full_includes_toolchain():
    """A scripts/** diff selects scripts routing gates plus the full toolchain sequence."""
    selected = select_gates(["scripts/thing.py"], MODE_FULL)
    names = {gate.name for gate in selected}
    assert "check_docstrings" in names
    assert "check_mock_patch_targets" in names
    assert "mypy" in names
    assert "bandit" in names


def test_selection_scripts_fast_adds_only_bandit_from_toolchain():
    """Fast mode selects the same routing gates and, of the toolchain, only bandit."""
    selected = select_gates(["scripts/thing.py"], MODE_FAST)
    assert {g.name for g in selected if g.source == SOURCE_TOOLCHAIN} == {"bandit"}
    names = {gate.name for gate in selected}
    assert "check_docstrings" in names
    assert "check_mock_patch_targets" in names


@pytest.mark.parametrize(
    ("path", "selected"),
    [
        ("scripts/thing.py", True),
        ("scripts/pkg/thing.py", True),
        ("docs/thing.md", False),
        ("tools/thing.py", False),
        ("scripts/pkg/thing.sh", False),
    ],
)
def test_fast_mode_selects_bandit_for_scripts_python(path: str, selected: bool) -> None:
    names = {gate.name for gate in select_gates([path], MODE_FAST)}
    assert ("bandit" in names) is selected


def test_selection_no_match_fast_mode_empty():
    """A diff touching no mapped path selects no gates in fast mode."""
    assert select_gates(["assets/logo.png"], MODE_FAST) == []


# --- new gate triggers (REQ-002) ------------------------------------------------

_ADR_GATES = {
    "check_adr_invariant_matrix",
    "check_adr_reference",
    "check_adr_structure",
}
_PARITY_GATES = _ADR_GATES | {
    "check_known_deviation_sync",
    "check_plan_target_overlaps",
    "check_conftest_integrity",
    "check_workitem_traceability",
    "check_workitem_structure",
}


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("docs/10_adr/adr_01_index.md", {"check_known_deviation_sync"}),
        ("scripts/x.py", _ADR_GATES),
        ("routing.md", _ADR_GATES),
        ("tools/check_adr_structure.py", _ADR_GATES),
        ("docs/a.md", {"check_known_deviation_sync"}),
        ("docs/sub/a.md", {"check_known_deviation_sync"}),
        (
            "plans/p.md",
            {
                "check_plan_target_overlaps",
                "check_workitem_traceability",
                "check_workitem_structure",
            },
        ),
        ("tests/conftest.py", {"check_conftest_integrity"}),
        ("tests/agent/conftest.py", {"check_conftest_integrity"}),
        ("issues/i.md", {"check_workitem_traceability", "check_workitem_structure"}),
        ("issues/done/i.md", {"check_workitem_traceability"}),
        ("plans/done/p.md", {"check_workitem_traceability"}),
        (
            "implementations/i.md",
            {"check_workitem_traceability", "check_workitem_structure"},
        ),
        ("implementations/done/i.md", {"check_workitem_traceability"}),
        ("assets/logo.png", set()),
    ],
)
def test_parity_gate_triggers_mirror_hook_filters(
    path: str, expected: set[str]
) -> None:
    """Each parity gate selects on its hook's filter (full mode sees every gate)."""
    names = {g.name for g in select_gates([path], MODE_FULL)} & _PARITY_GATES
    # Any .py or .md path also matches the ADR hooks' `types_or: [python, markdown]`.
    if path.endswith((".py", ".md")):
        expected = expected | _ADR_GATES
    assert names == expected


def test_removed_adr_cited_test_selects_adr_gate_and_fails_on_checker_failure() -> None:
    """AC-3: an ADR change selects the invariant gate in fast mode; its failure is ``Fail``."""
    changed = ["docs/10_adr/adr_01_index.md"]
    gate = next(
        g
        for g in select_gates(changed, MODE_FAST)
        if g.name == "check_adr_invariant_matrix"
    )
    assert run_gate(gate, runner=_runner_for(1)).status == "Fail"
    assert run_gate(gate, runner=_runner_for(0)).status == "Pass"


def test_workitem_traceability_gate_id_matches_hook_id() -> None:
    """The gate carries --active-only, so its id equals the id derived from the hook."""
    gate = next(g for g in ROUTING_GATES if g.name == "check_workitem_traceability")
    hooks, _ = parse_precommit_hooks(PRECOMMIT_CONFIG.read_text(encoding="utf-8"))
    assert gate.checker_id == "check_workitem_traceability:--active-only"
    assert hooks["workitem-traceability"] == gate.checker_id


def _workitem_structure_gate() -> Gate:
    return next(g for g in ROUTING_GATES if g.name == "check_workitem_structure")


def test_workitem_structure_gate_selects_top_level_paths_only() -> None:
    """Single-segment glob patterns: top-level documents select it, done/ ones do not."""
    for path in ("issues/i.md", "plans/p.md", "implementations/i.md"):
        assert "check_workitem_structure" in {
            g.name for g in select_gates([path], MODE_FAST)
        }
    for path in ("issues/done/i.md", "plans/done/p.md", "implementations/done/i.md"):
        assert "check_workitem_structure" not in {
            g.name for g in select_gates([path], MODE_FULL)
        }


def test_workitem_structure_gate_expands_sentinel_to_matched_paths() -> None:
    """The gate command carries the sentinel; expansion replaces it with the matched paths."""
    gate = _workitem_structure_gate()
    assert CHANGED_FILES_SENTINEL in gate.command[0]
    assert gate.requires_context is False  # the sentinel is not a runtime placeholder
    expanded = _expand_changed_files(gate.command[0], ["issues/i.md", "plans/p.md"])
    assert expanded == (
        "uv",
        "run",
        "python",
        "tools/check_workitem_structure.py",
        "--file",
        "issues/i.md",
        "plans/p.md",
    )


def test_workitem_structure_gate_fail_and_pass_via_runner(
    _tmp_repo_cwd,
) -> None:
    """AC-5: the expanded command runs, and a non-zero checker exit is a ``Fail``."""
    gate = _workitem_structure_gate()
    assert run_gate(gate, runner=_runner_for(0)).status == "Pass"
    _tmp_repo_cwd("issues/i.md")
    fail_result = run_gate(gate, runner=_runner_for(1), changed_files=["issues/i.md"])
    assert fail_result.status == "Fail"
    assert "exit code 1" in fail_result.detail


def test_sentinel_gate_with_no_existing_matched_path_is_not_available() -> None:
    """A gate selected by an archived or deleted path runs nothing: ``Not available``, never a usage error."""
    gate = _workitem_structure_gate()
    calls: list[list[str]] = []

    def _record(
        argv: list[str], env: dict[str, str] | None
    ) -> subprocess.CompletedProcess:
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0)

    result = run_gate(gate, runner=_record, changed_files=["implementations/p.md"])
    assert result.status == "Not available"
    assert result.reason == "no-matched-files"
    assert calls == []  # the checker is never invoked with an empty file list


def test_workitem_structure_id_is_shared_by_gate_routing_cell_and_hook() -> None:
    """Gate, routing Run cell, and hook all reduce to the same checker id (Decision 6)."""
    gate = _workitem_structure_gate()
    assert gate.checker_id == "check_workitem_structure:--file"
    routing_cell_ids = {
        _checker_id_from_cell(cell)
        for cell in _parse_routing_run_cells(ROUTING_MD.read_text(encoding="utf-8"))
    }
    assert gate.checker_id in routing_cell_ids
    hooks, _ = parse_precommit_hooks(PRECOMMIT_CONFIG.read_text(encoding="utf-8"))
    assert hooks["workitem-structure"] == gate.checker_id


def test_full_mode_only_gate_is_absent_from_fast_selection() -> None:
    """A slow routing gate (mode=full) is skipped in fast mode and kept in full mode."""
    path = "issues/i.md"
    fast = {g.name for g in select_gates([path], MODE_FAST)}
    full = {g.name for g in select_gates([path], MODE_FULL)}
    assert "check_workitem_traceability" not in fast
    assert "check_workitem_traceability" in full
    gate = next(g for g in ROUTING_GATES if g.name == "check_workitem_traceability")
    assert gate.mode == MODE_FULL


# --- classification (REQ-005) ---------------------------------------------------

_CLASSIFY_CASES: list[tuple[int | None, bool, str]] = [
    (0, False, "Pass"),
    (1, False, "Fail"),
    (None, False, "Not available"),
    (0, True, "Not available"),
    (2, True, "Not available"),
]


@pytest.mark.parametrize(("returncode", "unavailable", "expected"), _CLASSIFY_CASES)
def test_classify_buckets(
    returncode: int | None, unavailable: bool, expected: str
) -> None:
    assert classify(returncode, unavailable=unavailable) == expected


def test_classify_unavailable_never_pass() -> None:
    """An unavailable gate is reported as ``Not available`` for every return code (REQ-005)."""
    for returncode in (0, 1, None):
        status = classify(returncode, unavailable=True)
        assert status == "Not available"
        assert status != "Pass"


# --- modes (REQ-003) ------------------------------------------------------------


def test_modes_full_adds_toolchain_sequence() -> None:
    """Full mode adds every toolchain gate on top of the fast-mode selection."""
    fast = select_gates(["scripts/thing.py"], MODE_FAST)
    full = select_gates(["scripts/thing.py"], MODE_FULL)
    fast_names = {gate.name for gate in fast}
    full_names = {gate.name for gate in full}
    assert {g.name for g in fast if g.source == SOURCE_TOOLCHAIN} == {"bandit"}
    assert {gate.name for gate in TOOLCHAIN_GATES} <= full_names
    # Fast-mode selection is a subset of full-mode selection.
    assert fast_names <= full_names


# --- drift (REQ-006) ------------------------------------------------------------


def test_drift_all_routing_checkers_mapped() -> None:
    """Every checker named in the real rules/tool-gates.md has a mapping entry."""
    text = ROUTING_MD.read_text(encoding="utf-8")
    count, errors = drift_report(text)
    assert count == 0, errors


def test_drift_reports_unmapped_checker() -> None:
    """A synthetic rules/tool-gates.md with an unmapped Run cell produces a drift error."""
    synthetic = (
        "### When to run which tool\n\n"
        "| Situation | Run | Notes |\n"
        "|---|---|---|\n"
        "| A trigger | `uv run python tools/nonexistent_checker_xyz.py` | notes |\n"
    )
    count, errors = drift_report(synthetic)
    assert count >= 1
    assert any("nonexistent_checker_xyz" in message for message in errors)


def test_drift_ignores_the_orchestrators_own_row() -> None:
    """The row naming run_validation_gates itself is not a checker, so it needs no mapping."""
    synthetic = (
        "### When to run which tool\n\n"
        "| Situation | Run | Notes |\n"
        "|---|---|---|\n"
        "| Run the gates | `uv run python tools/run_validation_gates.py` | notes |\n"
    )
    _, errors = drift_report(synthetic)
    assert not any("run_validation_gates" in message for message in errors)


# --- hook parity (REQ-001) ------------------------------------------------------

_EMPTY_ROUTING = (
    "### When to run which tool\n\n| Situation | Run | Notes |\n|---|---|---|\n"
)


def _hook_config(entry: str | None, hook_id: str = "demo-hook") -> str:
    """Build a one-hook pre-commit config; ``entry=None`` omits the ``entry`` key."""
    entry_line = f"        entry: {entry}\n" if entry is not None else ""
    return (
        "repos:\n  - repo: local\n    hooks:\n"
        f"      - id: {hook_id}\n        name: demo\n{entry_line}"
        "        language: system\n"
    )


def _hook_messages(config: str) -> list[str]:
    """Hook-parity messages only (drops routing and stale-allowlist noise)."""
    _, errors = drift_report(_EMPTY_ROUTING, config)
    return [m for m in errors if "pre-commit" in m or "unparseable" in m]


def test_drift_reports_unmapped_hook() -> None:
    """A tool-backed hook with no gate mapping and no allowlist entry is a drift error."""
    config = _hook_config("python -m tools.nonexistent_checker_xyz")
    count, errors = drift_report(_EMPTY_ROUTING, config)
    assert count >= 1
    assert any("demo-hook" in m and "nonexistent_checker_xyz" in m for m in errors)


def test_drift_allows_allowlisted_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    """The same hook is not reported once its id is in ``COMMIT_ONLY_HOOKS`` with a reason."""
    import tools._validation_gate_drift as module

    config = _hook_config("python -m tools.nonexistent_checker_xyz")
    monkeypatch.setattr(
        module, "COMMIT_ONLY_HOOKS", (("demo-hook", "commit-only for the test"),)
    )
    count, errors = drift_report(_EMPTY_ROUTING, config)
    assert not any("demo-hook" in m for m in errors), errors
    assert count == len(errors)


def test_drift_rejects_blank_allowlist_reason(monkeypatch: pytest.MonkeyPatch) -> None:
    """An allowlist entry without a reason is an error, not a silent default."""
    import tools._validation_gate_drift as module

    config = _hook_config("python -m tools.nonexistent_checker_xyz")
    monkeypatch.setattr(module, "COMMIT_ONLY_HOOKS", (("demo-hook", "  "),))
    _, errors = drift_report(_EMPTY_ROUTING, config)
    assert any("has no reason" in m and "demo-hook" in m for m in errors)


def test_drift_rejects_allowlist_entry_without_hook(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An allowlist entry naming no tool-backed hook in the config is stale."""
    import tools._validation_gate_drift as module

    monkeypatch.setattr(module, "COMMIT_ONLY_HOOKS", (("ghost-hook", "reason"),))
    _, errors = drift_report(_EMPTY_ROUTING, _hook_config("bash -c true"))
    assert any("ghost-hook" in m for m in errors)


@pytest.mark.parametrize(
    "config",
    ["repos: [", "just a string", "other: 1\n"],
    ids=["malformed-yaml", "non-mapping", "no-repos"],
)
def test_drift_reports_malformed_config(config: str) -> None:
    """A malformed or repo-less config yields an error instead of passing silently."""
    count, errors = drift_report(_EMPTY_ROUTING, config)
    assert count >= 1
    assert any("pre-commit-config.yaml" in m for m in errors)


@pytest.mark.parametrize(
    "entry",
    [
        "bash -c 'true'",
        "uv run mypy --no-incremental",
        None,
    ],
    ids=["bash", "uv-run-mypy", "no-entry"],
)
def test_drift_ignores_non_tool_hooks(entry: str | None) -> None:
    """Non-tool hooks and hooks without an ``entry`` are not parity candidates."""
    hooks, errors = parse_precommit_hooks(_hook_config(entry))
    assert hooks == {}
    assert errors == []


def test_drift_skips_the_orchestrators_own_hook() -> None:
    """The drift hook runs this tool, so it must not be compared with the mapping."""
    config = _hook_config("python -m tools.run_validation_gates drift")
    hooks, errors = parse_precommit_hooks(config)
    assert hooks == {}
    assert errors == []


def test_drift_reports_unparseable_tool_entry() -> None:
    """A tool-looking token that matches neither the module nor the path form is an error."""
    assert any(
        "unparseable" in m for m in _hook_messages(_hook_config("python tools/x"))
    )


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        ("python -m tools.check_docs_quality", "check_docs_quality"),
        ("uv run python -m tools.check_docs_quality", "check_docs_quality"),
        (
            "python -m tools.check_workitem_traceability --active-only",
            "check_workitem_traceability:--active-only",
        ),
        ("python tools/check_docs_quality.py", "check_docs_quality"),
    ],
)
def test_hook_entry_forms_derive_gate_ids(entry: str, expected: str) -> None:
    """Each entry form present in the live config reduces to the gate id form."""
    hooks, errors = parse_precommit_hooks(_hook_config(entry))
    assert errors == []
    assert hooks == {"demo-hook": expected}


def test_live_precommit_config_has_no_drift() -> None:
    """The real hook config and rules/tool-gates.md produce zero drift errors (AC-1)."""
    routing = ROUTING_MD.read_text(encoding="utf-8")
    config = PRECOMMIT_CONFIG.read_text(encoding="utf-8")
    count, errors = drift_report(routing, config)
    assert count == 0, errors


def test_commit_only_hooks_all_carry_a_reason() -> None:
    """Every reviewed allowlist entry records a non-blank reason."""
    assert all(
        hook_id.strip() and reason.strip() for hook_id, reason in COMMIT_ONLY_HOOKS
    )


# --- run_gate runner injection --------------------------------------------------


def test_run_gate_pass_and_fail_via_injected_runner() -> None:
    """A zero exit is ``Pass``; a non-zero exit is ``Fail`` with the exit code in the detail."""
    ok = Gate(name="ok", command=(("echo",),), source=SOURCE_ROUTING, mode=MODE_FAST)
    bad = Gate(name="bad", command=(("false",),), source=SOURCE_ROUTING, mode=MODE_FAST)
    assert run_gate(ok, runner=_runner_for(0)).status == "Pass"
    fail_result = run_gate(bad, runner=_runner_for(1))
    assert fail_result.status == "Fail"
    assert "exit code 1" in fail_result.detail


def test_run_gate_requires_context_is_not_available() -> None:
    """A gate whose command carries a runtime placeholder short-circuits to ``Not available``."""
    gate = Gate(
        name="needs-arg",
        command=(("uv", "run", "python", "tools/x.py", "--file", "<path>"),),
        source=SOURCE_ROUTING,
        mode=MODE_FAST,
    )
    assert gate.requires_context is True
    # The injected runner would report Pass; the placeholder short-circuit wins instead.
    assert run_gate(gate, runner=_runner_for(0)).status == "Not available"


def test_requires_context_ignores_plain_dots_but_flags_ellipsis() -> None:
    """A ``.py`` path or ``--flag=1.5`` is concrete; only ``<``, ``[``, ``]`` and ``...`` mark a placeholder."""
    concrete = Gate(
        name="concrete",
        command=(("uv", "run", "python", "tools/check_skills_references.py"),),
        source=SOURCE_ROUTING,
        mode=MODE_FAST,
    )
    ellipsis = Gate(
        name="ellipsis",
        command=(("uv", "run", "python", "tools/x.py", "[glob ...]"),),
        source=SOURCE_ROUTING,
        mode=MODE_FAST,
    )
    assert concrete.requires_context is False
    assert ellipsis.requires_context is True


def test_tools_size_gate_is_mapped_with_its_own_checker_id() -> None:
    gate = next(g for g in ROUTING_GATES if g.name == "check_module_size_tools")

    assert gate.checker_id == "check_module_size:tools"
    assert "tools/*.py" in gate.patterns
    assert gate.source == SOURCE_ROUTING
    assert gate.mode == MODE_FAST


def test_tools_size_gate_is_selected_by_a_tool_change() -> None:
    selected = {g.name for g in select_gates(["tools/classify_changes.py"], MODE_FAST)}

    assert "check_module_size_tools" in selected
    assert "check_module_size" not in selected


def test_reexported_gate_definitions_are_the_same_objects() -> None:
    import tools._validation_gate_defs as defs
    import tools._validation_gate_toolchain as toolchain
    import tools.run_validation_gates as entry

    assert entry.Gate is defs.Gate
    assert entry.ROUTING_GATES is defs.ROUTING_GATES
    assert entry.TOOLCHAIN_GATES is toolchain.TOOLCHAIN_GATES
    assert entry._checker_id_from_command is defs._checker_id_from_command


def test_gate_modules_have_no_import_cycle() -> None:
    """A fresh interpreter importing both gate modules must not deadlock or fail."""
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "import tools._validation_gate_defs, tools._validation_gate_toolchain",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr


MANUAL_PLAN_TOOLS = ("audit_plan_target_paths", "sync_plan_workitem_status")


def test_manual_plan_tool_gates_have_manual_shape() -> None:
    """Both mappings are patternless manual gates: routing rows carry the triggers."""
    by_name = {gate.name: gate for gate in ROUTING_GATES}
    for name in MANUAL_PLAN_TOOLS:
        gate = by_name[name]
        assert gate.patterns == ()
        assert gate.requires_context
        assert gate.source == SOURCE_ROUTING
        assert gate.mode == MODE_FAST


def test_manual_plan_tool_gate_ids_match_routing_rows() -> None:
    """The rules/tool-gates.md Run cells derive the same checker ids as the gate mappings."""
    cells = _parse_routing_run_cells(ROUTING_MD.read_text(encoding="utf-8"))
    cell_ids = {_checker_id_from_cell(cell) for cell in cells}
    by_id = {gate.checker_id: gate for gate in ROUTING_GATES}
    for name in MANUAL_PLAN_TOOLS:
        gate = next(gate for gate in ROUTING_GATES if gate.name == name)
        assert gate.checker_id in cell_ids
        assert by_id[gate.checker_id] is gate


def test_manual_plan_tool_gates_are_never_auto_selected() -> None:
    """Even a change that touches the tools and plans must not select either gate."""
    changed = ["tools/audit_plan_target_paths.py", "plans/x.md", "routing.md"]
    for mode in (MODE_FAST, MODE_FULL):
        names = {gate.name for gate in select_gates(changed, mode)}
        assert names.isdisjoint(MANUAL_PLAN_TOOLS)


# --- concurrent execution --------------------------------------------------------


def _named_gate(name: str, *, exclusive: bool = False) -> Gate:
    return Gate(
        name=name,
        command=((name,),),
        source=SOURCE_ROUTING,
        mode=MODE_FAST,
        exclusive=exclusive,
    )


def test_run_gates_runs_independent_gates_at_the_same_time() -> None:
    """Both runners wait for each other; a serial run would time the barrier out."""
    barrier = threading.Barrier(2)

    def _run(
        argv: list[str], env: dict[str, str] | None
    ) -> subprocess.CompletedProcess:
        barrier.wait(timeout=10)
        return subprocess.CompletedProcess(args=argv, returncode=0)

    results = run_gates([_named_gate("a"), _named_gate("b")], jobs=2, runner=_run)

    assert [r.name for r in results] == ["a", "b"]
    assert [r.status for r in results] == ["Pass", "Pass"]


def test_run_gates_keeps_input_order_when_a_later_gate_finishes_first() -> None:
    def _run(
        argv: list[str], env: dict[str, str] | None
    ) -> subprocess.CompletedProcess:
        if argv[0] == "slow":
            time.sleep(0.2)
        return subprocess.CompletedProcess(
            args=argv, returncode=1 if argv[0] == "fast" else 0
        )

    results = run_gates([_named_gate("slow"), _named_gate("fast")], runner=_run)

    assert [(r.name, r.status) for r in results] == [("slow", "Pass"), ("fast", "Fail")]


def test_run_gates_runs_an_exclusive_gate_alone_between_the_batches() -> None:
    lock = threading.Lock()
    events: list[tuple[str, str]] = []

    def _run(
        argv: list[str], env: dict[str, str] | None
    ) -> subprocess.CompletedProcess:
        with lock:
            events.append(("start", argv[0]))
        time.sleep(0.05)
        with lock:
            events.append(("end", argv[0]))
        return subprocess.CompletedProcess(args=argv, returncode=0)

    gates = [
        _named_gate("a"),
        _named_gate("b"),
        _named_gate("w", exclusive=True),
        _named_gate("c"),
        _named_gate("d"),
    ]
    results = run_gates(gates, jobs=4, runner=_run)

    assert [r.name for r in results] == ["a", "b", "w", "c", "d"]
    at = {event: index for index, event in enumerate(events)}
    assert max(at[("end", name)] for name in "ab") < at[("start", "w")]
    assert at[("end", "w")] < min(at[("start", name)] for name in "cd")


def test_run_gates_with_one_job_never_overlaps() -> None:
    lock = threading.Lock()
    running = 0
    peak = 0

    def _run(
        argv: list[str], env: dict[str, str] | None
    ) -> subprocess.CompletedProcess:
        nonlocal running, peak
        with lock:
            running += 1
            peak = max(peak, running)
        time.sleep(0.02)
        with lock:
            running -= 1
        return subprocess.CompletedProcess(args=argv, returncode=0)

    run_gates([_named_gate(n) for n in "abcd"], jobs=1, runner=_run)

    assert peak == 1


def test_run_gates_of_nothing_is_empty() -> None:
    assert run_gates([], runner=_runner_for(0)) == []


@pytest.mark.parametrize("value", ["0", "-2"])
def test_jobs_option_rejects_less_than_one(value: str) -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["--jobs", value])


def test_jobs_option_defaults_to_cpu_count() -> None:
    assert build_parser().parse_args([]).jobs is None
    assert build_parser().parse_args(["--jobs", "3"]).jobs == 3


# --- interpreter resolution ------------------------------------------------------


def test_resolve_argv_uses_the_running_interpreter_inside_the_project_venv(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "prefix", str(REPO_ROOT / ".venv"))

    argv = _resolve_argv(("uv", "run", "python", "tools/x.py", "--flag"))

    assert argv == [sys.executable, "tools/x.py", "--flag"]


def test_resolve_argv_keeps_uv_run_outside_the_project_venv(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "prefix", "/somewhere/else")
    command = ("uv", "run", "python", "tools/x.py")

    assert _resolve_argv(command) == list(command)


def test_resolve_argv_leaves_other_commands_alone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "prefix", str(REPO_ROOT / ".venv"))

    assert _resolve_argv(("uv", "run", "ruff", "check")) == [
        "uv",
        "run",
        "ruff",
        "check",
    ]
    assert _resolve_argv(("git", "diff")) == ["git", "diff"]


def test_run_gate_executes_the_resolved_argv_but_displays_the_documented_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(sys, "prefix", str(REPO_ROOT / ".venv"))
    seen: list[list[str]] = []

    def _run(
        argv: list[str], env: dict[str, str] | None
    ) -> subprocess.CompletedProcess:
        seen.append(argv)
        return subprocess.CompletedProcess(args=argv, returncode=0)

    gate = Gate(
        name="tool",
        command=(("uv", "run", "python", "tools/x.py"),),
        source=SOURCE_ROUTING,
        mode=MODE_FAST,
    )
    result = run_gate(gate, runner=_run)

    assert seen == [[sys.executable, "tools/x.py"]]
    assert result.command == "uv run python tools/x.py"


# --- gate definitions ------------------------------------------------------------


def test_exclusive_gates_are_the_writers_and_the_cpu_heavy_gates() -> None:
    exclusive = {g.name for g in (*ROUTING_GATES, *TOOLCHAIN_GATES) if g.exclusive}

    assert exclusive == {
        "ruff-format-lint",
        "pytest",
        "diff-cover",
        "pre-commit",
        "generate_adr_authority",
        "generate_reference_table_mcp",
        "generate_reference_table_rag",
        "generate_reference_table_deployment",
    }


def test_full_mode_runs_the_test_suite_once_and_diff_cover_reuses_its_coverage() -> (
    None
):
    by_name = {g.name: g for g in TOOLCHAIN_GATES}
    suite = by_name["pytest"].command[0]
    coverage_commands = by_name["diff-cover"].command

    assert {"-n", "logical", "--cov=scripts"} <= set(suite)
    assert all("pytest" not in command for command in coverage_commands)
    assert [command[2] for command in coverage_commands] == ["coverage", "diff-cover"]


def _ruff_gate():
    return next(g for g in ROUTING_GATES if g.name == "ruff_format_check_changed")


def test_ruff_gate_passes_on_clean_changed_file(_tmp_repo_cwd) -> None:
    """A clean changed scripts/ file yields Pass (AC-002)."""
    gate = _ruff_gate()
    assert gate.mode == MODE_FAST
    _tmp_repo_cwd("scripts/clean.py")
    result = run_gate(gate, runner=_runner_for(0), changed_files=["scripts/clean.py"])
    assert result.status == "Pass"


def test_ruff_gate_fails_on_i001_changed_file(_tmp_repo_cwd) -> None:
    """A non-zero ruff exit on a changed scripts/ file yields Fail naming the file (AC-001)."""
    gate = _ruff_gate()
    _tmp_repo_cwd("scripts/bad.py")
    result = run_gate(gate, runner=_runner_for(1), changed_files=["scripts/bad.py"])
    assert result.status == "Fail"
    assert "bad.py" in result.detail or "exit code 1" in result.detail


def test_ruff_gate_scopes_argv_to_changed_paths(_tmp_repo_cwd) -> None:
    """The ruff argv carries the changed scripts/ paths, not a bare scripts/ directory."""
    gate = _ruff_gate()
    _tmp_repo_cwd("scripts/a.py", "scripts/sub/b.py")
    captured: dict[str, list[str]] = {}

    def _capture(argv: list[str], env: dict[str, str] | None):
        captured["argv"] = argv
        return subprocess.CompletedProcess(args=argv, returncode=0)

    result = run_gate(
        gate,
        runner=_capture,
        changed_files=["scripts/a.py", "scripts/sub/b.py"],
    )
    assert result.status == "Pass"
    argv = captured["argv"]
    assert "scripts/a.py" in argv
    assert "scripts/sub/b.py" in argv
    # Not a bare directory argument.
    assert "scripts/" not in argv
    # Runs via the pinned uv ruff, format then check.
    assert argv[0:3] == ["uv", "run", "ruff"]


def test_drift_still_passes_after_ruff_gate_added() -> None:
    """After the rules/tool-gates.md row is added, every checker is still mapped (AC-005)."""
    text = ROUTING_MD.read_text(encoding="utf-8")
    count, errors = drift_report(text)
    assert count == 0, errors
    assert any(g.checker_id == "uv" for g in ROUTING_GATES)


# An 89-character top-level statement, the shape ``ruff format`` rewrites at
# line-length 88 (a string-literal-only line is not rewritable, T-003 probe).
_T003_STATEMENT = (
    'd = {"a": 1, "bb": 1, "cc": 1, "d": 1, "ee": 1, "f": 1, "gg": 1, "h": 1, '
    '"ii": 1, "j": 1}'
)


@pytest.fixture
def _fixture_repo_file(tmp_path: Path) -> str:
    """Return a fixture-repo-relative path holding one 89-character statement.

    ``tmp_path`` stands for the repository root, so the returned path string matches
    the gate's ``tests/`` glob without writing into the repository (Decision: no
    fixture file inside ``tests/``; pytest would collect it).
    """
    rel = "tests/tools/test_ruff_gate_fixture_repo_file.py"
    path = tmp_path / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_T003_STATEMENT + "\n", encoding="utf-8")
    return rel


def test_ruff_gate_selects_changed_tests_and_tools_python_files(
    _fixture_repo_file: str,
) -> None:
    """A changed tests/ or tools/ Python file selects the ruff gate in fast mode (AC-001)."""
    names = {g.name for g in select_gates([_fixture_repo_file], MODE_FAST)}
    assert "ruff_format_check_changed" in names
    assert "ruff_format_check_changed" in {
        g.name for g in select_gates(["tools/classify_changes.py"], MODE_FAST)
    }


def test_ruff_gate_fails_on_reformatted_changed_tests_file(
    _fixture_repo_file: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The fixture path yields Fail and the argv carries only that path (AC-004, AC-002)."""
    gate = _ruff_gate()
    # The expansion keeps only paths that exist, so the fixture-repo cwd makes it exist.
    monkeypatch.chdir(tmp_path)
    captured: dict[str, list[str]] = {}

    def _capture(argv: list[str], env: dict[str, str] | None):
        captured["argv"] = argv
        return subprocess.CompletedProcess(args=argv, returncode=1)

    result = run_gate(gate, runner=_capture, changed_files=[_fixture_repo_file])
    assert result.status == "Fail"
    argv = captured["argv"]
    assert _fixture_repo_file in argv
    # Not a bare directory argument.
    assert "tests/" not in argv


def test_ruff_gate_does_not_select_a_changed_markdown_file() -> None:
    """A changed tests/ Markdown file selects nothing for the ruff gate (T-002)."""
    assert "ruff_format_check_changed" not in {
        g.name for g in select_gates(["tests/README.md"], MODE_FAST)
    }


# --- CI parity -----------------------------------------------------------------------

CI_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "ci.yml"

# CI `lint` commands with no gate of their own, each with the reason it needs none.
CI_LINT_EXCEPTIONS: dict[str, str] = {
    "uv sync --dev": "environment setup, not a check",
    "git diff --exit-code registry/manifests/": (
        "the drift check of the manifests CI regenerates; the `reference-drift` gate"
        " compares them with their sources without writing"
    ),
}


def _command_key(argv: list[str]) -> str:
    """Reduce a command to the tool or script it runs, ignoring flags and env prefixes."""
    tokens = [
        tok for tok in argv if "=" not in tok.split("/")[0] or tok.startswith("-")
    ]
    if tokens[:2] == ["uv", "run"]:
        tokens = tokens[2:]
    if tokens[:1] == ["python"] and len(tokens) > 1:
        return f"python {tokens[1]}"
    if tokens[:1] == ["ruff"] and len(tokens) > 1:
        return f"ruff {tokens[1]}"
    if tokens[:1] == ["git"]:
        return " ".join(argv)
    return tokens[0] if tokens else ""


def _ci_lint_commands() -> list[str]:
    workflow = yaml.safe_load(CI_WORKFLOW.read_text(encoding="utf-8"))
    commands: list[str] = []
    for step in workflow["jobs"]["lint"]["steps"]:
        for line in str(step.get("run", "")).splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                commands.append(line)
    return commands


def test_every_ci_lint_command_has_a_gate_or_a_reviewed_exception() -> None:
    """A check that only CI runs is found after the push; each needs a local gate.

    The `lint` job of CI is the final gate for a push to master. A command that has no
    counterpart among the gates can fail there with nothing to catch it earlier, as the
    cited-ADR tests and the manifest drift check did.
    """
    gate_keys = {
        _command_key(list(cmd))
        for gate in (*ROUTING_GATES, *TOOLCHAIN_GATES)
        for cmd in gate.command
    }
    uncovered = [
        command
        for command in _ci_lint_commands()
        if command not in CI_LINT_EXCEPTIONS
        and _command_key(shlex.split(command)) not in gate_keys
    ]
    assert uncovered == [], (
        "CI lint commands without a gate (add one to tools/_validation_gate_toolchain.py"
        f" and rules/toolchain.md, or a reviewed exception here): {uncovered}"
    )


def test_ci_lint_exceptions_are_still_ci_commands() -> None:
    assert set(CI_LINT_EXCEPTIONS) <= set(_ci_lint_commands())


def test_ci_parity_gates_run_in_full_mode_only() -> None:
    names = {"reference-drift", "cited-adr-tests"}
    fast = {g.name for g in select_gates(["scripts/thing.py"], MODE_FAST)}
    full = {g.name for g in select_gates(["scripts/thing.py"], MODE_FULL)}
    assert not names & fast
    assert names <= full
    assert not any(g.exclusive for g in TOOLCHAIN_GATES if g.name in names)


# --- CI-parity option (ciparity001 REQ-001 to REQ-003) ---------------------------


def test_ci_parity_option_parses_with_full_mode() -> None:
    """The option parses, and the default run leaves it off (REQ-001)."""
    assert build_parser().parse_args(["--full", "--ci-parity"]).ci_parity is True
    assert build_parser().parse_args(["--full"]).ci_parity is False
    assert build_parser().parse_args([]).ci_parity is False


@pytest.mark.parametrize(
    "argv",
    [
        ["--ci-parity"],
        ["--ci-parity", "--coverage", "always"],
        ["--ci-parity", "--jobs", "2"],
    ],
)
def test_ci_parity_option_without_full_mode_exits_two(argv: list[str]) -> None:
    """A usage mistake is a parser rejection with exit 2, not a gate failure (REQ-001)."""
    with pytest.raises(SystemExit) as excinfo:
        parse_args(argv)
    assert excinfo.value.code == 2


def test_ci_parity_usage_error_names_full_mode(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The rejection states the full-mode-only contract the help line carries."""
    with pytest.raises(SystemExit):
        parse_args(["--ci-parity"])
    assert "--full" in capsys.readouterr().err


def test_ci_parity_adaptation_returns_the_gates_when_the_flag_is_off() -> None:
    """The default full-mode selection is the table itself, byte for byte (REQ-005)."""
    gates = list(TOOLCHAIN_GATES)
    assert adapt_ci_parity(gates, False) == gates


def test_ci_parity_adaptation_does_not_change_the_gate_table() -> None:
    """The adaptation rebuilds the gate instead of writing to the table it is checked against."""
    before = next(g for g in TOOLCHAIN_GATES if g.name == "pytest").command
    adapt_ci_parity(list(TOOLCHAIN_GATES), True)
    assert next(g for g in TOOLCHAIN_GATES if g.name == "pytest").command == before


def test_ci_parity_adaptation_keeps_the_table_tokens_except_the_marker_pair() -> None:
    """Token-level assertions, so the node does not re-state the table it checks (REQ-002)."""
    table = list(TOOLCHAIN_GATES)
    tokens = list(next(g for g in table if g.name == "pytest").command[0])
    marker = tokens[tokens.index("-m") + 1]
    adapted = adapt_ci_parity(table, True)
    pytest_gate = next(g for g in adapted if g.name == "pytest")
    kept = list(pytest_gate.command[0])
    assert "-m" not in kept and marker not in kept
    assert kept == [token for token in tokens if token not in ("-m", marker)]
    order = [
        token
        for token in kept
        if token in ("tests/", "-n", "logical", "--cov=scripts", "--cov-report=")
    ]
    assert order == ["tests/", "-n", "logical", "--cov=scripts", "--cov-report="]


def test_ci_parity_adaptation_drops_the_second_command_and_keeps_the_other_gates() -> (
    None
):
    """The boundary file's own command is redundant once the marker pair is gone (REQ-002)."""
    table = list(TOOLCHAIN_GATES)
    adapted = adapt_ci_parity(table, True)
    pytest_gate = next(g for g in adapted if g.name == "pytest")
    assert len(pytest_gate.command) == 1
    assert [g for g in adapted if g.name != "pytest"] == [
        g for g in table if g.name != "pytest"
    ]


def test_ci_parity_summary_names_the_selection(
    _tmp_repo_cwd, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The header names the selection; the default header keeps its pinned bytes (REQ-003)."""
    import tools.run_validation_gates as rvg

    _tmp_repo_cwd(
        "scripts/a.py"
    )  # existing changed path: no deleted count in the header

    def fake_run_gates(gates: list[Gate], **_: object) -> list[rvg.GateResult]:
        return []

    monkeypatch.setattr(rvg, "_changed_files", lambda base: ["scripts/a.py"])
    monkeypatch.setattr(rvg, "run_gates", fake_run_gates)

    assert rvg.main(["--full", "--ci-parity"]) == 0
    assert capsys.readouterr().out.splitlines()[0] == (
        "Validation gates — mode: full (ci-parity), base: master, changed files: 1"
    )
    assert rvg.main(["--full"]) == 0
    assert capsys.readouterr().out.splitlines()[0] == (
        "Validation gates — mode: full, base: master, changed files: 1"
    )
    assert rvg.main([]) == 0
    assert capsys.readouterr().out.splitlines()[0] == (
        "Validation gates — mode: fast, base: master, changed files: 1"
    )


# --- Not available reason classification (wftool006 REQ-001, AC-1) ---------------


def _placeholder_gate() -> Gate:
    return Gate(
        name="needs-arg",
        command=(("uv", "run", "python", "tools/x.py", "--file", "<path>"),),
        source=SOURCE_ROUTING,
        mode=MODE_FAST,
    )


def _raiser(exc: Exception):
    def _run(
        argv: list[str], env: dict[str, str] | None
    ) -> subprocess.CompletedProcess:
        raise exc

    return _run


def test_run_gate_reason_runtime_argument() -> None:
    """A placeholder gate is ``Not available`` with reason ``runtime-argument`` (AC-1)."""
    result = run_gate(_placeholder_gate(), runner=_runner_for(0))
    assert result.status == "Not available"
    assert result.reason == "runtime-argument"


def test_run_gate_reason_missing_tool() -> None:
    """A not-found command is ``Not available`` with reason ``missing-tool`` (AC-1)."""
    exc = FileNotFoundError(2, "No such file or directory")
    exc.filename = "ast-grep"
    result = run_gate(_named_gate("missing"), runner=_raiser(exc))
    assert result.status == "Not available"
    assert result.reason == "missing-tool"


def test_run_gate_reason_os_error() -> None:
    """Another OSError is ``Not available`` with reason ``os-error`` (AC-1)."""
    result = run_gate(_named_gate("oserr"), runner=_raiser(OSError("exec failed")))
    assert result.status == "Not available"
    assert result.reason == "os-error"


def test_run_gate_reason_empty_for_pass_and_fail() -> None:
    """``Pass`` and ``Fail`` results carry the empty default reason (AC-1)."""
    assert run_gate(_named_gate("ok"), runner=_runner_for(0)).reason == ""
    assert run_gate(_named_gate("bad"), runner=_runner_for(1)).reason == ""


def test_gate_result_constructor_without_reason_still_works() -> None:
    """Existing positional constructions of ``GateResult`` keep working (AC-1)."""
    from tools.run_validation_gates import GateResult

    assert GateResult("n", "Pass", "cmd").reason == ""


# --- summary renderer (wftool006 REQ-002 to REQ-004, AC-2 to AC-4) ---------------


def _mixed_results():
    from tools.run_validation_gates import GateResult

    return [
        GateResult(
            "visible-fail", "Fail", "uv run python tools/fail.py", "exit code 1"
        ),
        GateResult(
            "visible-missing",
            "Not available",
            "ast-grep scan",
            "command not found: ast-grep",
            "missing-tool",
        ),
        GateResult(
            "hidden-arg",
            "Not available",
            "uv run python tools/x.py --file <path>",
            "needs a runtime argument (placeholder in command)",
            "runtime-argument",
        ),
    ]


def test_default_summary_hides_runtime_argument_rows(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Hidden row absent, visible rows present, exactly one count line naming --verbose (AC-2)."""
    import tools._validation_gate_report as report

    report.render_summary(_mixed_results(), ["scripts/a.py"], "fast", "master")
    out = capsys.readouterr().out
    assert "hidden-arg" not in out
    assert "visible-missing" in out
    assert "visible-fail" in out
    count_lines = [line for line in out.splitlines() if "--verbose" in line]
    assert len(count_lines) == 1
    assert "1" in count_lines[0]


def test_default_summary_has_no_count_line_when_nothing_hidden(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """No hidden row means no count line (AC-2)."""
    import tools._validation_gate_report as report

    visible = [r for r in _mixed_results() if r.reason != "runtime-argument"]
    report.render_summary(visible, ["scripts/a.py"], "fast", "master")
    out = capsys.readouterr().out
    assert "--verbose" not in out
    assert "visible-fail" in out and "visible-missing" in out


def test_verbose_summary_prints_every_row(capsys: pytest.CaptureFixture[str]) -> None:
    """verbose=True prints the runtime-argument row too and adds no count line (AC-2, AC-3)."""
    import tools._validation_gate_report as report

    report.render_summary(_mixed_results(), ["scripts/a.py"], "fast", "master", True)
    out = capsys.readouterr().out
    assert "hidden-arg" in out and "visible-missing" in out and "visible-fail" in out
    assert "--verbose" not in out


def test_summary_header_names_the_run_base(capsys: pytest.CaptureFixture[str]) -> None:
    """The header prints the base ref passed to the renderer, not a fixed master (AC-4)."""
    import tools._validation_gate_report as report

    report.render_summary([], [], "fast", "HEAD~1")
    out = capsys.readouterr().out
    assert "base: HEAD~1" in out


def test_verbose_flag_changes_display_not_selection_or_exit(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """main() with and without --verbose selects the same gates and exits the same (AC-3)."""
    import tools.run_validation_gates as rvg

    seen: list[list[Gate]] = []
    real_run_gates = rvg.run_gates

    def _spy(gates, *, jobs=None, runner=None, changed_files=None):
        seen.append(list(gates))
        return real_run_gates(
            gates, jobs=1, runner=_runner_for(0), changed_files=changed_files
        )

    monkeypatch.setattr(rvg, "_changed_files", lambda base: ["plans/p.md"])
    monkeypatch.setattr(rvg, "run_gates", _spy)

    code_default = rvg.main(["--base", "master"])
    out_default = capsys.readouterr().out
    code_verbose = rvg.main(["--base", "master", "--verbose"])
    out_verbose = capsys.readouterr().out

    assert seen[0] and seen[0] == seen[1]
    hidden = [g.name for g in seen[0] if g.requires_context]
    assert hidden, (
        "the selection must include a placeholder gate for this test to mean anything"
    )
    assert all(name not in out_default for name in hidden)
    assert all(name in out_verbose for name in hidden)
    assert code_default == code_verbose == 0


def test_run_summary_header_prints_the_cli_base(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """main() hands its --base value to the summary header (AC-4)."""
    import tools.run_validation_gates as rvg

    monkeypatch.setattr(rvg, "_changed_files", lambda base: [])
    rvg.main(["--base", "HEAD"])
    out = capsys.readouterr().out
    assert "base: HEAD" in out


def test_verbose_option_parses() -> None:
    assert build_parser().parse_args([]).verbose is False
    assert build_parser().parse_args(["--verbose"]).verbose is True


def _status_results():
    from tools.run_validation_gates import GateResult

    return [
        GateResult("p-pass", "Pass", "uv run python tools/ok.py", ""),
        GateResult("p-fail", "Fail", "uv run python tools/fail.py", "exit code 1"),
        GateResult("p-partial", "Partial", "uv run python tools/part.py", "some"),
        GateResult("p-blocked", "Blocked", "uv run python tools/blk.py", "needs input"),
        GateResult(
            "p-missing",
            "Not available",
            "ast-grep scan",
            "command not found: ast-grep",
            "missing-tool",
        ),
        GateResult(
            "p-hidden",
            "Not available",
            "uv run python tools/x.py --file <path>",
            "needs a runtime argument (placeholder in command)",
            "runtime-argument",
        ),
    ]


def test_failures_only_prints_non_pass_rows_count_and_result(
    capsys: pytest.CaptureFixture[str],
) -> None:
    import tools._validation_gate_report as report

    report.render_summary(
        _status_results(), ["a.py", "b.py"], "fast", "master", False, True
    )
    out = capsys.readouterr().out
    assert "changed files: 2" in out
    assert "a.py, b.py" not in out
    assert "p-pass" not in out and "p-hidden" not in out
    for name in ("p-fail", "p-partial", "p-blocked", "p-missing"):
        assert name in out
    hidden_lines = [line for line in out.splitlines() if "--verbose" in line]
    assert len(hidden_lines) == 1 and "1 gate(s) hidden" in hidden_lines[0]
    assert out.rstrip().endswith("Result: Fail (1 failing gate(s))")


def test_failures_only_with_verbose_prints_the_runtime_argument_row(
    capsys: pytest.CaptureFixture[str],
) -> None:
    import tools._validation_gate_report as report

    report.render_summary(_status_results(), ["a.py"], "fast", "master", True, True)
    out = capsys.readouterr().out
    assert "p-hidden" in out and "--verbose" not in out
    assert "p-pass" not in out


def test_failures_only_all_pass_and_empty(capsys: pytest.CaptureFixture[str]) -> None:
    import tools._validation_gate_report as report
    from tools.run_validation_gates import GateResult

    passing = [GateResult("only", "Pass", "uv run python tools/ok.py", "")]
    report.render_summary(passing, ["a.py"], "fast", "master", False, True)
    out = capsys.readouterr().out
    assert "only" not in out and out.rstrip().endswith("Result: Pass")
    report.render_summary([], [], "fast", "master", False, True)
    out = capsys.readouterr().out
    assert "No gates selected" in out and out.rstrip().endswith("Result: Pass")


def test_default_summary_text_is_pinned(capsys: pytest.CaptureFixture[str]) -> None:
    """The default output equals the text printed before the failures-only option."""
    import tools._validation_gate_report as report

    report.render_summary(_mixed_results(), ["scripts/a.py"], "fast", "master")
    expected = (
        "Validation gates — mode: fast, base: master, changed files: 1\n"
        "scripts/a.py\n\n"
        "  visible-fail     Fail           uv run python tools/fail.py\n"
        "          (exit code 1)\n"
        "  visible-missing  Not available  ast-grep scan\n"
        "          (command not found: ast-grep)\n"
        "  (1 gate(s) hidden: their commands need a runtime argument; "
        "pass --verbose to show them)\n"
    )
    assert capsys.readouterr().out == expected
    report.render_summary(
        _mixed_results(), ["scripts/a.py"], "fast", "master", False, False
    )
    assert capsys.readouterr().out == expected


_SEVEN_PATHS = [f"scripts/p{i}.py" for i in range(1, 8)]


def _header_lines(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return capsys.readouterr().out.splitlines()


def test_default_header_lists_exactly_five_paths_in_full(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Five paths print as the previous single line (REQ-001)."""
    import tools._validation_gate_report as report

    report.render_summary([], _SEVEN_PATHS[:5], "fast", "master")
    assert _header_lines(capsys)[1] == ", ".join(_SEVEN_PATHS[:5])


def test_default_header_compacts_a_long_path_list(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Seven paths print the first five and a count of the rest (REQ-001)."""
    import tools._validation_gate_report as report

    report.render_summary([], _SEVEN_PATHS, "fast", "master")
    lines = _header_lines(capsys)
    assert "changed files: 7" in lines[0]
    assert lines[1] == (
        ", ".join(_SEVEN_PATHS[:5])
        + " ... and 2 more (pass --verbose for the full list)"
    )
    assert _SEVEN_PATHS[5] not in lines[1] and _SEVEN_PATHS[6] not in lines[1]


def test_verbose_header_lists_every_path(capsys: pytest.CaptureFixture[str]) -> None:
    """--verbose prints the previous full list (REQ-002)."""
    import tools._validation_gate_report as report

    report.render_summary([], _SEVEN_PATHS, "fast", "master", True)
    lines = _header_lines(capsys)
    assert lines[1] == ", ".join(_SEVEN_PATHS)
    assert "... and" not in lines[1]


def test_failures_only_header_still_prints_no_path_list(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """--failures-only keeps the count header with no list (REQ-002)."""
    import tools._validation_gate_report as report

    report.render_summary([], _SEVEN_PATHS, "fast", "master", False, True)
    out = capsys.readouterr().out
    assert "changed files: 7" in out
    assert "scripts/p1.py" not in out


@pytest.mark.parametrize(
    ("statuses", "expected_code"),
    [
        (["Pass", "Pass"], 0),
        (["Pass", "Fail"], 1),
        (["Blocked", "Not available", "Partial"], 0),
    ],
)
def test_failures_only_exit_code_equals_the_full_output(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    statuses: list[str],
    expected_code: int,
) -> None:
    import tools.run_validation_gates as rvg
    from tools.run_validation_gates import GateResult

    results = [
        GateResult(f"g{i}", status, f"uv run python tools/g{i}.py", "")
        for i, status in enumerate(statuses)
    ]
    monkeypatch.setattr(rvg, "_changed_files", lambda base: ["plans/p.md"])
    monkeypatch.setattr(rvg, "run_gates", lambda gates, **kwargs: results)
    full = rvg.main(["--base", "master"])
    capsys.readouterr()
    filtered = rvg.main(["--base", "master", "--failures-only"])
    out = capsys.readouterr().out
    assert full == filtered == expected_code
    assert "Result:" in out


def test_failures_only_option_parses() -> None:
    assert build_parser().parse_args([]).failures_only is False
    assert build_parser().parse_args(["--failures-only"]).failures_only is True


def test_run_validation_gates_stays_under_the_tools_size_gate() -> None:
    root = Path(__file__).resolve().parent.parent.parent
    assert (root / "tools" / "run_validation_gates.py").stat().st_size <= 24576


# --- per-file checkers: detect_stale_references and check_evidence_freshness --------------


def _gate_named(name: str) -> Gate:
    return next(g for g in ROUTING_GATES if g.name == name)


def _recording_runner(*returncodes: int) -> tuple[list[list[str]], Runner]:
    """A fake runner that records each argv and yields ``returncodes`` in order."""
    seen: list[list[str]] = []
    inner = _runner_for(*returncodes)

    def _run(
        argv: list[str], env: dict[str, str] | None
    ) -> subprocess.CompletedProcess:
        seen.append(argv)
        return inner(argv, env)

    return seen, _run


def test_expand_each_file_makes_one_command_per_matched_file() -> None:
    from tools.run_validation_gates import EACH_CHANGED_FILE_SENTINEL, expand_each_file

    command = ("uv", "run", "python", "tools/x.py", EACH_CHANGED_FILE_SENTINEL)
    assert expand_each_file(command, ["a.md", "b.md"]) == [
        ("uv", "run", "python", "tools/x.py", "a.md"),
        ("uv", "run", "python", "tools/x.py", "b.md"),
    ]
    assert expand_each_file(command, []) == []
    plain = ("uv", "run", "python", "tools/x.py")
    assert expand_each_file(plain, ["a.md"]) == [plain]


def test_stale_gate_selects_open_procedures_only() -> None:
    gate = _gate_named("detect_stale_references")
    assert (
        gate.requires_context is False
    )  # the each-file token is not a runtime placeholder
    assert gate.checker_id == "detect_stale_references"
    assert "detect_stale_references" in {
        g.name for g in select_gates(["implementations/p.md"], MODE_FAST)
    }
    for path in ("implementations/done/p.md", "plans/p.md", "issues/i.md"):
        assert "detect_stale_references" not in {
            g.name for g in select_gates([path], MODE_FULL)
        }


def test_stale_gate_runs_once_per_changed_procedure(_tmp_repo_cwd) -> None:
    gate = _gate_named("detect_stale_references")
    _tmp_repo_cwd("implementations/a.md", "implementations/b.md")
    seen, runner = _recording_runner(0)
    changed = ["implementations/a.md", "implementations/b.md", "plans/p.md"]
    assert run_gate(gate, changed_files=changed, runner=runner).status == "Pass"
    assert [argv[-1] for argv in seen] == [
        "implementations/a.md",
        "implementations/b.md",
    ]


def test_stale_gate_failure_names_the_stale_file_and_stops(_tmp_repo_cwd) -> None:
    gate = _gate_named("detect_stale_references")
    _tmp_repo_cwd(
        "implementations/a.md", "implementations/b.md", "implementations/c.md"
    )
    seen, runner = _recording_runner(0, 1, 0)
    changed = ["implementations/a.md", "implementations/b.md", "implementations/c.md"]
    result = run_gate(gate, changed_files=changed, runner=runner)
    assert result.status == "Fail"
    assert result.detail == "exit code 1: implementations/b.md"
    assert len(seen) == 2  # the third file is not run after the first failure


def test_evidence_freshness_gate_is_manual_and_never_selected() -> None:
    gate = _gate_named("check_evidence_freshness")
    assert gate.patterns == ()
    assert gate.requires_context is True  # `<plan>` is a runtime placeholder
    assert gate.checker_id == "check_evidence_freshness:check"
    for changed in (["plans/p.md"], ["implementations/p.md"], ["tools/x.py"]):
        for mode in (MODE_FAST, MODE_FULL):
            assert "check_evidence_freshness" not in {
                g.name for g in select_gates(changed, mode)
            }
    assert run_gate(gate, runner=_runner_for(0)).status == "Not available"


def test_new_gates_are_documented_in_the_routing_table() -> None:
    cells = _parse_routing_run_cells(ROUTING_MD.read_text(encoding="utf-8"))
    ids = {_checker_id_from_cell(cell) for cell in cells}
    assert {"detect_stale_references", "check_evidence_freshness:check"} <= ids


# --- --only: run named gates of full mode (test run and coverage check) ----------


def test_only_option_parses_a_comma_separated_list() -> None:
    assert build_parser().parse_args(
        ["--full", "--only", "pytest,diff-cover"]
    ).only == (
        "pytest",
        "diff-cover",
    )
    assert build_parser().parse_args([]).only == ()


@pytest.mark.parametrize(
    "argv", [["--only", "pytest"], ["--full", "--only", "no-such-gate"]]
)
def test_only_option_rejects_missing_full_or_unknown_gate(argv: list[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        parse_args(argv)
    assert exc.value.code == 2


def test_only_option_runs_just_the_named_gates(
    _tmp_repo_cwd, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import tools.run_validation_gates as rvg

    _tmp_repo_cwd(
        "scripts/a.py"
    )  # existing changed path: no deleted count in the header

    seen: list[str] = []

    def fake_run_gates(gates: list[Gate], **_: object) -> list[rvg.GateResult]:
        seen.extend(gate.name for gate in gates)
        return []

    monkeypatch.setattr(rvg, "_changed_files", lambda base: ["scripts/a.py"])
    monkeypatch.setattr(rvg, "run_gates", fake_run_gates)

    assert rvg.main(["--full", "--only", "pytest,diff-cover"]) == 0
    assert seen == ["pytest", "diff-cover"]
    assert capsys.readouterr().out.splitlines()[0] == (
        "Validation gates — mode: full (only: pytest,diff-cover), base: master, "
        "changed files: 1"
    )


# --- deletion-aware changed-file handling (gatesdel001 REQ-001..REQ-004, AC-005) --


@pytest.fixture
def _tmp_repo_cwd(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Materialize the given relative paths under tmp_path and make it the cwd.

    Sentinel and per-file expansion keep only paths that exist in the working
    directory, so a test inspecting expanded argv needs its changed paths to
    exist somewhere deterministic (a fixture repo, never the repository tree).
    """

    def _make(*rels: str) -> Path:
        for rel in rels:
            path = tmp_path / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x\n", encoding="utf-8")
        monkeypatch.chdir(tmp_path)
        return tmp_path

    return _make


def test_changed_files_includes_a_deleted_path_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A staged deletion joins the changed list exactly once (REQ-001)."""
    import tools.run_validation_gates as rvg

    def fake_git(extra_args: list[str]) -> list[str]:
        return ["tools/gone.py"] if "--staged" in extra_args else []

    monkeypatch.setattr(rvg, "_git_diff_name_only", fake_git)
    assert rvg._changed_files("master") == ["tools/gone.py"]


def test_changed_files_keeps_one_entry_for_a_shared_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Both queries naming the same path (a rename's single R entry) yield one entry (REQ-001)."""
    import tools.run_validation_gates as rvg

    def fake_git(extra_args: list[str]) -> list[str]:
        return ["tools/renamed.py"]

    monkeypatch.setattr(rvg, "_git_diff_name_only", fake_git)
    assert rvg._changed_files("master") == ["tools/renamed.py"]


def test_deleted_paths_still_select_their_gates() -> None:
    """Selection matches patterns, not existence: deleted tools/ and skills/ select (REQ-001)."""
    assert "check_tool_descriptions_sync" in {
        g.name for g in select_gates(["tools/x.py"], MODE_FAST)
    }
    assert "check_skills_references" in {
        g.name for g in select_gates(["skills/x.md"], MODE_FAST)
    }


def test_ruff_gate_expansion_omits_a_deleted_path(_tmp_repo_cwd) -> None:
    """The sentinel expansion carries only the existing changed path (REQ-003)."""
    gate = _ruff_gate()
    _tmp_repo_cwd("scripts/live.py")
    captured: list[list[str]] = []

    def _capture(argv: list[str], env: dict[str, str] | None):
        captured.append(argv)
        return subprocess.CompletedProcess(args=argv, returncode=0)

    result = run_gate(
        gate,
        runner=_capture,
        changed_files=["scripts/gone.py", "scripts/live.py"],
    )
    assert result.status == "Pass"
    assert captured  # the gate's commands still ran
    for argv in captured:
        assert "scripts/gone.py" not in argv
        assert "scripts/live.py" in argv


def test_summary_header_prints_the_deleted_count(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """render_summary joins ``deleted files: M`` after the changed count, and main threads a
    nonzero count through; a zero count stays absent (REQ-004, AC-005)."""
    import tools._validation_gate_report as report
    import tools.run_validation_gates as rvg

    report.render_summary([], ["tools/live.py"], "fast", "master", deleted_count=1)
    assert capsys.readouterr().out.splitlines()[0] == (
        "Validation gates — mode: fast, base: master, changed files: 1, deleted files: 1"
    )

    def fake_run_gates(gates: list[Gate], **_: object) -> list[rvg.GateResult]:
        return []

    monkeypatch.setattr(rvg, "_changed_files", lambda base: ["scripts/gone.py"])
    monkeypatch.setattr(rvg, "run_gates", fake_run_gates)
    assert rvg.main([]) == 0
    assert capsys.readouterr().out.splitlines()[0] == (
        "Validation gates — mode: fast, base: master, changed files: 1, deleted files: 1"
    )


@pytest.mark.parametrize(
    ("name", "scoped_flag"),
    [("check_test_taxonomy", "--changed"), ("check_archived_status", "--file")],
)
def test_scoped_gates_keep_the_full_scan_in_full_mode(
    name: str, scoped_flag: str
) -> None:
    gate = next(g for g in ROUTING_GATES if g.name == name)

    (fast,) = adapt_full_commands([gate], MODE_FAST)
    (full,) = adapt_full_commands([gate], MODE_FULL)

    assert CHANGED_FILES_SENTINEL in fast.command[0]
    assert scoped_flag in fast.command[0]
    assert scoped_flag not in full.command[0]
    assert CHANGED_FILES_SENTINEL not in full.command[0]
