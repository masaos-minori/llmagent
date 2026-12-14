"""Literal prefilter for the compat-shim checker (private helper, plan 20261213-162301).

An anchor is a lowercase literal string that every match of a pattern must
contain. A file that does not contain one of a pattern's alternative anchor
groups cannot produce that pattern's finding, so skipping the pattern for that
file is provably safe. An anchor is accepted only from a maximal run of literal
characters that appears in every match: a literal that is not optional, not
quantified, not inside a group that can be skipped, and not inside a lookaround.
A top-level alternation is accepted only when every branch yields at least one
anchor, and then each branch becomes an alternative anchor group rather than a
required one.

A pattern whose shape the derivation cannot prove - a backreference, a conditional,
a quantified literal, a literal inside an optional group, a character class with
more than one alternative, or an alternation with an anchor-free branch - gets an
empty anchor tuple. "No usable literal" means "never skipped", which is the only
permitted failure mode of this module: it can make a run slower, never weaker.

Anchors are compared against lowercased content because the checker compiles
every compat pattern with re.IGNORECASE.
"""

from __future__ import annotations

# re's parser as it is named today. The sre_parse alias emits a
# DeprecationWarning on both 3.13 and 3.14, so the current name is used. The import
# form, not "from re import _parser", because typeshed has no stub for the private
# submodule and the attribute form reports attr-defined.
import re._parser as sre_parse
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

# One parser item is (op, argument). Ops are re._constants named ints and the
# argument shape depends on the op, so the walk is typed at the boundary:
# typeshed has no stub for re._parser, hence Any.
_Item = tuple[Any, Any]

# Ops that consume no characters, so a literal run continues across them. Names are
# compared rather than the module constants because some re._parser attributes are not
# op codes and their int values collide with op codes, for example AT_BEGINNING_STRING
# and ANY both compare equal to 2.
_ZERO_WIDTH: frozenset[str] = frozenset(
    {
        "AT",
        "AT_BEGINNING",
        "AT_BEGINNING_LINE",
        "AT_BEGINNING_STRING",
        "AT_BOUNDARY",
        "AT_END",
        "AT_END_LINE",
        "AT_END_STRING",
        "ASSERT",
        "ASSERT_NOT",
    }
)

# Names the AST rules in tools/_compat_leftover_phrases.py and
# tools/check_compat_shims.py can react to. Data rather than an import, because
# this module MUST NOT import anything from tools/; the parity test in
# tests/tools/test_check_compat_shims.py proves the set covers every guard name.
# The set is the union of the guard-table keys and the names the rule bodies match,
# so a rule cannot fire on content that holds none of these.
AST_RULE_ANCHORS: frozenset[str] = frozenset(
    {
        # tools/_compat_leftover_phrases.py guard tables.
        "workflowdef",
        "retrypolicy",
        "begin_stage_if_new",
        # check_mcp_health_reexport_import: the module it matches, plus its names.
        "mcp_config",
        "mcptooldiscoveryservice",
        "mcpserverhealthregistry",
        "mcpserverhealthstate",
        "mcphealthsnapshot",
        "serverhealthstate",
        "classify_server_failure",
    }
)


def _op_name(op: Any) -> str:
    """The op's name, the only stable way to identify it: its int value collides across groups."""
    return str(getattr(op, "name", ""))


def _class_is_single_literal(items: Sequence[_Item]) -> bool:
    """True when a character class can match exactly one literal character."""
    return len(items) == 1 and _op_name(items[0][0]) == "LITERAL"


def _literal_only(items: Sequence[_Item]) -> bool:
    """True when every item of this sub-parse is a literal character."""
    return all(_op_name(op) == "LITERAL" for op, _ in items)


def _break_run(runs: list[str], current: str) -> None:
    """Close the current run; literals after it are still required by every match."""
    if current:
        runs.append(current)


def _required_runs(items: Sequence[_Item]) -> tuple[str, ...]:
    """Return the literal strings that every match of these items must contain.

    A run is a contiguous literal sequence, so an item that consumes a character the
    pattern does not fix - a class with alternatives, ANY, a quantifier over non-literals,
    an alternation - breaks the run. A required quantified or grouped item whose content
    is literal-only is an anchor on its own, and literals after it are still required.
    """
    runs: list[str] = []
    current = ""
    for op, arg in items:
        name = _op_name(op)
        if name == "LITERAL":
            current += chr(arg).lower()
            continue
        if name in _ZERO_WIDTH:
            continue
        if name == "IN" and _class_is_single_literal(arg):
            current += chr(arg[0][1]).lower()
            continue
        _break_run(runs, current)
        current = ""
        required = False
        sub: Sequence[_Item] = ()
        if name in ("MAX_REPEAT", "MIN_REPEAT"):
            required, sub = arg[0] >= 1, arg[2]
        elif name == "SUBPATTERN":
            # A plain group is required by every match; its items are the last element.
            required, sub = True, arg[-1]
        if required and _literal_only(sub):
            runs.append("".join(chr(char).lower() for _, char in sub))
    _break_run(runs, current)
    return tuple(runs)


def derive_anchors(
    patterns: Mapping[str, str],
) -> dict[str, tuple[tuple[str, ...], ...]]:
    """Map each pattern name to its alternative anchor groups, empty when unprovable."""
    anchors: dict[str, tuple[tuple[str, ...], ...]] = {}
    for name, pattern in patterns.items():
        parsed = sre_parse.parse(pattern)
        top_branches = [arg for op, arg in parsed if _op_name(op) == "BRANCH"]
        if not top_branches:
            runs = _required_runs(parsed)
            anchors[name] = (runs,) if runs else ()
            continue
        # Items before a top-level alternation sit outside the first | , so every match
        # contains them; each anchor group is that required prefix plus one branch.
        prefix = _required_runs(
            [item for item in parsed if _op_name(item[0]) != "BRANCH"]
        )
        # Every branch must yield an anchor: a match can come from a branch with no fixed
        # literal, and a group satisfied only by the other branches would skip that match.
        groups: list[tuple[str, ...]] = []
        for branch in top_branches[0][1]:
            runs = prefix + _required_runs(branch)
            if not runs:
                groups = []
                break
            groups.append(runs)
        anchors[name] = tuple(groups)
    return anchors


def live_patterns(
    compiled: Sequence[tuple[str, Any]],
    anchors: Mapping[str, tuple[tuple[str, ...], ...]],
    content_lower: str,
) -> list[tuple[str, Any]]:
    """Keep the patterns that can fire on this lowercased content, in input order.

    A pattern with no anchor group is always kept. A pattern with anchor groups is
    kept when at least one whole group, a conjunction of required literals, is present.
    """
    live: list[tuple[str, Any]] = []
    for name, regex in compiled:
        groups = anchors.get(name, ())
        if not groups:
            live.append((name, regex))
            continue
        if any(all(literal in content_lower for literal in group) for group in groups):
            live.append((name, regex))
    return live


def needs_ast_parse(content: str) -> bool:
    """True when a file contains at least one name an AST rule can react to."""
    content_lower = content.lower()
    return any(anchor in content_lower for anchor in AST_RULE_ANCHORS)


def run_files(
    files: Sequence[Path],
    worker: Callable[[Path], Sequence[str]],
    *,
    jobs: int,
    initializer: Callable[..., None] | None = None,
    initargs: tuple[Any, ...] = (),
    chunksize: int = 16,
) -> list[list[str]]:
    """Map one file to its findings in input order, in-process below two jobs.

    The worker reads the file itself, so no file content is pickled. Configuration
    reaches the pool only through the caller's initializer, never through module-level
    state, because forkserver and spawn do not inherit globals set in the caller's main.
    A worker exception is propagated to the caller.
    """
    if jobs < 2:
        return [list(worker(path)) for path in files]
    with ProcessPoolExecutor(
        max_workers=jobs, initializer=initializer, initargs=initargs
    ) as executor:
        return [
            list(findings)
            for findings in executor.map(worker, files, chunksize=chunksize)
        ]
