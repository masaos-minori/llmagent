"""tools/_test_taxonomy_repo_scan.py
The `repo_scan` boundary rule (rules/toolchain.md section 6) extracted from
`tools/check_test_taxonomy.py` with `split_module_nodes.py extract` (Path C split).

Standard library only; imports nothing from `tools.`, so no import cycle with the checker
that imports it. The rule has two directions: a collected test def that reaches the live
repository tree without a `repo_scan` marker is a finding (`scan_repo_scan` reports it in
`RepoScanInfo.unmarked_live`), and a `repo_scan` decorator on a def or class pytest never
collects is a finding (`RepoScanInfo.orphans`). The two counts that accompany the rule as a
report-only line are the decorator count and the collected-test-def count.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass

REPO_SCAN_MARKER = "repo_scan"
LIVE_SCAN_METHODS: frozenset[str] = frozenset({"glob", "rglob", "iterdir"})
FIXTURE_ROOT_NAMES: frozenset[str] = frozenset(
    {"tmp_path", "tmp_path_factory", "monkeypatch", "tmpdir", "fixtures"}
)
_CHECKER_MODULE_RE = re.compile(r"^(?:check_|scan_)")
_ENTRY_NAME_RE = re.compile(
    r"^(?:main|run\w*|discover_\w+|collect_\w+|check_\w+|scan_\w+|\w+_scan)$"
)
_INPUT_READER_RE = re.compile(r"^(?:load_|read_|parse_)")


@dataclass(frozen=True)
class RepoScanInfo:
    """The `repo_scan` state of one module: counts and the two finding lists."""

    decorators: int = 0
    collected_tests: int = 0
    orphans: tuple[str, ...] = ()
    unmarked_live: tuple[str, ...] = ()


@dataclass(frozen=True)
class _DefScope:
    """Fixture-derived and live-derived locals of one def, computed by a forward pass."""

    not_live: frozenset[str]
    live: frozenset[str]
    relative_fixture: bool
    argv_override: bool
    entries: frozenset[str]
    aliases: frozenset[str]


def _is_repo_scan_decorator(decor: ast.expr) -> bool:
    """True when the decorator node names `pytest.mark.repo_scan`."""
    return any(
        isinstance(child, ast.Attribute) and child.attr == REPO_SCAN_MARKER
        for child in ast.walk(decor)
    )


def _module_repo_scan_marker(tree: ast.Module) -> bool:
    """True when a module-level `pytestmark` assignment carries `repo_scan`."""
    for statement in tree.body:
        if not isinstance(statement, ast.Assign) or not _is_pytestmark(statement):
            continue
        if any(
            isinstance(child, ast.Attribute) and child.attr == REPO_SCAN_MARKER
            for child in ast.walk(statement.value)
        ):
            return True
    return False


def _bare_relative_literal(value: object) -> bool:
    """True for a bare relative path string that `Path()` resolves against the live tree."""
    return (
        isinstance(value, str)
        and bool(value)
        and not value.startswith(("/", "~", "-", "\\"))
        and "{" not in value
    )


def _root_expression(expr: ast.expr) -> ast.expr:
    """Unwrap `/` joins, attribute accesses, and method calls down to the base expression."""
    while True:
        if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Div):
            expr = expr.left
        elif isinstance(expr, ast.Attribute):
            expr = expr.value
        elif isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute):
            expr = expr.func.value
        else:
            return expr


def _references_names(expr: ast.expr, names: frozenset[str]) -> bool:
    return any(
        isinstance(child, ast.Name) and child.id in names for child in ast.walk(expr)
    )


def _live_root(
    expr: ast.expr,
    not_live: frozenset[str],
    live: frozenset[str],
    relative_fixture: bool = False,
) -> bool:
    """True when the expression roots at the live repository tree (the section 6 boundary)."""
    base = _root_expression(expr)
    if _references_names(base, not_live):
        return False
    if any(
        isinstance(c, ast.Call)
        and isinstance(c.func, ast.Attribute)
        and c.func.attr in {"cwd", "getcwd"}
        for c in ast.walk(expr)
    ):
        return not relative_fixture
    if _references_names(base, frozenset({"__file__"})):
        return True
    if isinstance(base, ast.Name):
        return base.id in live
    if isinstance(base, ast.Call):
        func = base.func
        if (
            isinstance(func, ast.Name)
            and func.id == "Path"
            and base.args
            and _bare_relative_literal(
                base.args[0].value if isinstance(base.args[0], ast.Constant) else None
            )
        ):
            return not relative_fixture
    return _references_names(base, live)


def _live_constants(tree: ast.Module) -> frozenset[str]:
    """Module-level names assigned from a live-tree root expression."""
    names: set[str] = set()
    for statement in tree.body:
        if not isinstance(statement, ast.Assign):
            continue
        if _live_root(statement.value, frozenset(), frozenset(names)):
            for target in statement.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
    return frozenset(names)


def _def_params(node: ast.FunctionDef | ast.AsyncFunctionDef) -> frozenset[str]:
    args = node.args
    names = {a.arg for a in list(args.posonlyargs) + list(args.args)}
    names |= {a.arg for a in args.kwonlyargs}
    if args.vararg is not None:
        names.add(args.vararg.arg)
    if args.kwarg is not None:
        names.add(args.kwarg.arg)
    return frozenset(names)


def _walk_def_body(node: ast.AST, with_decorators: bool = False):
    """Descend a def body without entering nested definitions or the def's own decorators."""
    decorators = getattr(node, "decorator_list", None)
    stack: list[ast.AST] = [node]
    while stack:
        current = stack.pop()
        for child in ast.iter_child_nodes(current):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if decorators and any(child is decor for decor in decorators):
                if with_decorators:
                    yield child
                    stack.append(child)
                continue
            yield child
            stack.append(child)


def _entry_names_from_import(
    child: ast.Import | ast.ImportFrom,
) -> tuple[set[str], set[str]]:
    """(`tools/` checker entry names, `import ... as` module aliases) this import brings in."""
    names: set[str] = set()
    aliases: set[str] = set()
    if isinstance(child, ast.ImportFrom):
        module = child.module or ""
        leaf = module.rpartition(".")[2]
        module_is_checker = bool(_CHECKER_MODULE_RE.match(leaf))
        for alias in child.names:
            name = alias.asname or alias.name
            if module_is_checker and not _INPUT_READER_RE.match(name):
                names.add(name)
    else:
        for alias in child.names:
            if _CHECKER_MODULE_RE.match(alias.name.rpartition(".")[2]):
                aliases.add(alias.asname or alias.name.rpartition(".")[2])
    return names, aliases


def _module_checker_names(tree: ast.Module) -> tuple[frozenset[str], frozenset[str]]:
    """`tools/` checker entries importable at module level."""
    names: set[str] = set()
    aliases: set[str] = set()
    for statement in tree.body:
        if isinstance(statement, (ast.Import, ast.ImportFrom)):
            found_names, found_aliases = _entry_names_from_import(statement)
            names |= found_names
            aliases |= found_aliases
    return frozenset(names), frozenset(aliases)


def _redirects_state(child: ast.Call) -> bool:
    """True for `monkeypatch.setattr(module, "NAME", ...)` or `setattr(sys, "argv", ...)`."""
    func = child.func
    if not isinstance(func, ast.Attribute) or func.attr != "setattr":
        return False
    return len(child.args) >= 3 and isinstance(child.args[1], ast.Constant)


def _def_scope(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    module_entries: frozenset[str],
    module_aliases: frozenset[str],
    constants: frozenset[str],
) -> _DefScope:
    """Seed from the def's parameters, then classify local assignments and redirections."""
    not_live: set[str] = set(_def_params(node))
    live: set[str] = set()
    relative_fixture = False
    argv_override = False
    entries: set[str] = set(module_entries)
    aliases: set[str] = set(module_aliases)
    for _round in range(2):
        for child in _walk_def_body(node):
            if isinstance(child, (ast.Import, ast.ImportFrom)):
                found_names, found_aliases = _entry_names_from_import(child)
                entries |= found_names
                aliases |= found_aliases
                continue
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute):
                if child.func.attr == "setattr" and _redirects_state(child):
                    argv_override = True
                    continue
                if (
                    child.func.attr in {"chdir", "chroot"}
                    and child.args
                    and _references_names(child.args[0], frozenset(not_live))
                ):
                    relative_fixture = True
            if isinstance(child, ast.Assign) and any(
                isinstance(target, ast.Attribute)
                and target.attr == "argv"
                and isinstance(target.value, ast.Name)
                and target.value.id == "sys"
                for target in child.targets
            ):
                argv_override = True
                continue
            if not isinstance(child, ast.Assign):
                continue
            value = child.value
            target_names = [
                target.id for target in child.targets if isinstance(target, ast.Name)
            ]
            if not target_names:
                continue
            if _references_names(value, frozenset(not_live)):
                not_live.update(target_names)
            elif _live_root(value, frozenset(not_live), frozenset(live) | constants):
                live.update(target_names)
    return _DefScope(
        not_live=frozenset(not_live),
        live=frozenset(live),
        relative_fixture=relative_fixture,
        argv_override=argv_override,
        entries=frozenset(entries),
        aliases=frozenset(aliases),
    )


def _scope_live_root(
    expr: ast.expr, scope: _DefScope, constants: frozenset[str]
) -> bool:
    """`_live_root` seen from one def's scope."""
    return _live_root(
        expr, scope.not_live, scope.live | constants, scope.relative_fixture
    )


def _checker_entry_call(call: ast.Call, scope: _DefScope) -> str | None:
    """The entry name when the call targets a `tools/` checker entry (not an input reader)."""
    func = call.func
    name: str | None = None
    if isinstance(func, ast.Name) and func.id in scope.entries:
        name = func.id
    elif (
        isinstance(func, ast.Attribute)
        and func.attr in scope.entries
        and isinstance(func.value, ast.Name)
        and func.value.id in scope.aliases
    ):
        name = func.attr
    elif isinstance(func, ast.Attribute) and func.attr in scope.entries:
        name = func.attr
    if name is None or not _ENTRY_NAME_RE.match(name) or _INPUT_READER_RE.match(name):
        return None
    return name


def _reads_live_tree(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    scope: _DefScope,
    constants: frozenset[str],
    module_funcs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef],
    class_funcs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef],
    clause_b: bool,
    depth: int,
) -> bool:
    """True when this def reaches the live tree via the boundary's two clauses.

    Clause 1 (enumeration): a `glob`/`rglob`/`iterdir` call on a live root, in this def or in a
    same-module helper it calls directly (one hop). Clause 2 (no-root checker entry): a zero-argument
    call to a `tools/` checker entry point, enabled only when `clause_b` says the def supplies no
    fixture root, no `monkeypatch` redirection, and no `sys.argv` override. The helper hop carries the
    same clause-2 eligibility.
    """
    for child in _walk_def_body(node, with_decorators=depth == 0):
        if not isinstance(child, ast.Call):
            continue
        func = child.func
        if (
            isinstance(func, ast.Attribute)
            and func.attr in LIVE_SCAN_METHODS
            and _scope_live_root(func.value, scope, constants)
        ):
            return True
        if clause_b and not child.args and not child.keywords:
            entry = _checker_entry_call(child, scope)
            if (
                entry is not None
                and not scope.relative_fixture
                and not scope.argv_override
            ):
                return True
        if depth >= 1:
            continue
        callee: ast.FunctionDef | ast.AsyncFunctionDef | None = None
        if isinstance(func, ast.Name) and func.id in module_funcs:
            callee = module_funcs[func.id]
        elif (
            isinstance(func, ast.Attribute)
            and func.attr in class_funcs
            and isinstance(func.value, ast.Name)
            and func.value.id == "self"
        ):
            callee = class_funcs[func.attr]
        if callee is not None and callee is not node:
            if _reads_live_tree(
                callee,
                _def_scope(callee, scope.entries, scope.aliases, constants),
                constants,
                module_funcs,
                {},
                clause_b,
                depth + 1,
            ):
                return True
    return False


def _clause_b_eligible(
    def_node: ast.FunctionDef | ast.AsyncFunctionDef, scope: _DefScope
) -> bool:
    """Clause 2 runs only for defs whose inputs no fixture builds or redirects."""
    if _def_params(def_node) & FIXTURE_ROOT_NAMES:
        return False
    if scope.relative_fixture or scope.argv_override:
        return False
    return not any(
        isinstance(child, ast.Name) and child.id == "monkeypatch"
        for child in _walk_def_body(def_node)
    )


def scan_repo_scan(tree: ast.Module) -> RepoScanInfo:
    """Apply the `repo_scan` rule (directions 1 and 2) and count the marker's state."""
    module_marked = _module_repo_scan_marker(tree)
    constants = _live_constants(tree)
    module_entries, module_aliases = _module_checker_names(tree)
    module_funcs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            module_funcs[statement.name] = statement

    decorators = 0
    orphans: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for decor in node.decorator_list:
            if not _is_repo_scan_decorator(decor):
                continue
            decorators += 1
            if isinstance(node, ast.ClassDef):
                if not node.name.startswith("Test"):
                    orphans.append(
                        f"{node.name} line {node.lineno} gates a class pytest never collects"
                    )
            elif not node.name.startswith("test"):
                orphans.append(
                    f"{node.name} line {node.lineno} gates a def pytest never collects"
                )

    collected_tests = 0
    unmarked_live: list[str] = []

    def analyze(
        def_node: ast.FunctionDef | ast.AsyncFunctionDef,
        class_marked: bool,
        class_funcs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef],
    ) -> None:
        nonlocal collected_tests
        marked = (
            module_marked
            or class_marked
            or any(_is_repo_scan_decorator(d) for d in def_node.decorator_list)
        )
        if marked:
            collected_tests += 1
            return
        scope = _def_scope(def_node, module_entries, module_aliases, constants)
        if _reads_live_tree(
            def_node,
            scope,
            constants,
            module_funcs,
            class_funcs,
            _clause_b_eligible(def_node, scope),
            0,
        ):
            unmarked_live.append(
                f"{def_node.name} line {def_node.lineno} reads the live repository tree "
                "without a repo_scan marker"
            )

    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if statement.name.startswith("test"):
                analyze(statement, False, {})
        elif isinstance(statement, ast.ClassDef):
            class_marked = any(
                _is_repo_scan_decorator(d) for d in statement.decorator_list
            )
            class_funcs: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {
                child.name: child
                for child in statement.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            }
            if statement.name.startswith("Test"):
                for child in statement.body:
                    if isinstance(
                        child, (ast.FunctionDef, ast.AsyncFunctionDef)
                    ) and child.name.startswith("test"):
                        analyze(child, class_marked, class_funcs)

    return RepoScanInfo(
        decorators=decorators,
        collected_tests=collected_tests,
        orphans=tuple(orphans),
        unmarked_live=tuple(unmarked_live),
    )


def _is_pytestmark(statement: ast.stmt) -> bool:
    """True when a module-level statement assigns `pytestmark`."""
    targets: list[ast.expr]
    if isinstance(statement, ast.Assign):
        targets = list(statement.targets)
    elif isinstance(statement, (ast.AnnAssign, ast.AugAssign)):
        targets = [statement.target]
    else:
        return False
    return any(
        isinstance(target, ast.Name) and target.id == "pytestmark" for target in targets
    )
