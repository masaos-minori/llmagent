#!/usr/bin/env python3
"""check_adr_preservation.py — Compare ADR files against a Git base to prove a size reduction kept their content.

A lightweight-ADR change (removing duplicated wording) must not alter an ADR's
decisions, invariants, exceptions, references, or approval evidence. This check
compares each changed `docs/10_adr/*.md` file with its version at a Git ref
(default `HEAD`) and reports:

ERROR (exit 1):
  - front matter differs
  - the H2 heading sequence differs
  - an `INV-NN` invariant is missing, added, or reworded
  - a Related ADR item, Implementation Reference item, or backtick-quoted
    `path.py::test` citation was removed or added
  - the `## Known Deviations` or `## Approval` section text differs
  - an `ADR-NNN` attribution on a decision-item citation was changed or removed

WARNING (exit 0, requires a sentence-level mapping in the change report):
  - the `## Decision`, `## Failure Policy`, `## Data Ownership and Persistence`,
    or `## Invariants` section text differs
  - the count of an uppercase normative keyword (MUST NOT, MUST, SHOULD, MAY)
    decreased
  - a decision-item citation gained an attribution it did not have

EXPECTED (exit 0, printed with its reason):
  - a Related ADR item or Implementation Reference item change named by
    `--expect-change <prefix>`, each paired by order with a mandatory `--reason`.
    These two item-finding classes are the only eligible ones; every other finding
    keeps its severity. An expectation that matches nothing is an ERROR, and a
    count mismatch or a blank value is a usage error (exit 2).

History cleanup is opt-in. When the NEW ADR text carries the marker line
`<!-- adr-history-cleanup: Alternatives Considered -->` (placed under the `## Status`
value), the named section is removed from both versions before they are compared, so
dropping or shortening `## Alternatives Considered` is not reported. Only the sections of
`_CLEANUP_PERMITTED` may be named; a marker that names any other section is an ERROR and
exempts nothing, so `## Approval`, Known Deviations, the Decision, and the invariants stay
protected in every case.

Decision-item citations are compared in canonical form, so `Decision Detail #5`,
`Decision Details #05`, `Decision 5`, `to #5`, and `DD-05` are the same citation;
only the attribution and the number are compared, not the written form. An item's
own identifier is not a citation, in either written form (`17. DD-17:` and
`17. Decision Detail #17:`); `check_decision_identifiers` requires the `DD-NN` form
on every item line, so the positional form cannot appear on an item line in an ADR.

Non-ADR documents (for example `docs/24_eventbus/*.md`) are compared with a
generic rule set instead:

ERROR: front matter differs, an `AUTO-GENERATED` block was edited or removed, or a
fenced code block is unbalanced.
WARNING: the H2 heading sequence differs; an HTTP `METHOD /path` pair, an HTTP
status code, or a backtick-quoted path/symbol that appeared before no longer
appears anywhere in the compared set of files (so content moved between the
compared files is not reported); a normative keyword count decreased.

It always prints the before/after byte and character counts. Token counts are not
computed (no tokenizer is bundled); report them as unmeasured.

Usage:
    python tools/check_adr_preservation.py                 # changed ADRs vs HEAD
    python tools/check_adr_preservation.py --base <ref>    # compare against another ref
    python tools/check_adr_preservation.py docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md
    python tools/check_adr_preservation.py --dir docs/24_eventbus
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._docs_consistency_lib import Issue, report_and_exit
from tools._tool_common import REPO_ROOT, run_git

ADR_DIR = REPO_ROOT / "docs" / "10_adr"

_H2_RE = re.compile(r"^## (.+?)\s*$", re.MULTILINE)
_INV_RE = re.compile(r"^- (INV-\d+): (.+)$", re.MULTILINE)
_TEST_REF_RE = re.compile(r"`([^`\s]+\.py::[^`\s]+)`")
_CITE_RE = re.compile(r"(?:(?:Decision Details?|Decision)[ ]#?(\d+)|DD-(\d{2})|#(\d+))")
_CANON_CITE_RE = re.compile(r"(?:\bADR-\d{3}\s*)?" + _CITE_RE.pattern)
_ATTR_PREFIX_RE = re.compile(r"\bADR-\d{3}[ ]*$")
_ITEM_ID_RE = re.compile(
    r"^(\d+)\.\s+(?:Decision Details?\s*#?|DD-)(\d+)"
)  # an item's own identifier
_BACKTICK_RE = re.compile(r"`([^`]+)`")
_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
_NORMATIVE_RES = {
    "MUST NOT": re.compile(r"\bMUST NOT\b"),
    "MUST": re.compile(r"\bMUST\b(?! NOT)"),
    "SHOULD": re.compile(r"\bSHOULD\b"),
    "MAY": re.compile(r"\bMAY\b"),
}
_CLEANUP_PERMITTED = ("Alternatives Considered",)
_CLEANUP_MARKER_RE = re.compile(
    r"^<!-- adr-history-cleanup: (.+?) -->[ \t]*$", re.MULTILINE
)
_ERROR_SECTIONS = ("Known Deviations", "Approval")
_WARNING_SECTIONS = (
    "Decision",
    "Failure Policy",
    "Data Ownership and Persistence",
    "Invariants",
)


@dataclass(frozen=True)
class Sizes:
    """Byte and character counts of one file version."""

    bytes_: int
    chars: int


EXPECTED = "EXPECTED"


@dataclass(frozen=True)
class Expectation:
    """One justified item change: the matched item prefix and its reason."""

    item_prefix: str
    reason: str


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_expectations(
    prefixes: Sequence[str],
    reasons: Sequence[str],
    parser: argparse.ArgumentParser,
) -> tuple[Expectation, ...]:
    """Pair each `--expect-change` prefix with its `--reason` by order (REQ-002)."""
    if len(prefixes) != len(reasons):
        parser.error("--reason must be given once per --expect-change")
    for prefix in prefixes:
        if not _norm(prefix):
            parser.error("--expect-change must not be blank")
    for reason in reasons:
        if not _norm(reason):
            parser.error("--reason must not be blank")
    return tuple(Expectation(p, r) for p, r in zip(prefixes, reasons, strict=True))


def _matching_expectation(
    item: str,
    expectations: Sequence[Expectation],
    consumed: set[Expectation],
) -> Expectation | None:
    """The expectation whose normalized prefix matches one normalized item text.

    An expectation that is not used yet is preferred over one already consumed, so one
    expectation covers one item change instead of every similar item in the run.
    """
    fallback: Expectation | None = None
    for exp in expectations:
        if not item.startswith(_norm(exp.item_prefix)):
            continue
        if exp not in consumed:
            return exp
        if fallback is None:
            fallback = exp
    return fallback


def unused_expectation_issues(
    expectations: Sequence[Expectation],
    consumed: set[Expectation],
) -> list[Issue]:
    """One ERROR naming each expectation that matched no item (REQ-003)."""
    return [
        Issue(
            file="(expectations)",
            line_no=0,
            severity="ERROR",
            message=f"unused expectation: {exp.item_prefix}",
        )
        for exp in expectations
        if exp not in consumed
    ]


def canonical_number(match: re.Match[str]) -> str:
    """Canonical form of one decision-item citation number."""
    return f"DD-{int(match.group(1) or match.group(2) or match.group(3))}"


def canonicalize_citations(text: str) -> str:
    """Map every decision-item citation to `DD-N` and drop its attribution."""
    return _CANON_CITE_RE.sub(lambda m: canonical_number(m), text)


def citation_markers(text: str) -> dict[str, list[str]]:
    """Canonical number -> sorted attributions, `""` for an unattributed citation.

    An item's own identifier is not a citation, in either written form.
    """
    lines = text.split("\n")
    markers: defaultdict[str, list[str]] = defaultdict(list)
    for match in _CITE_RE.finditer(text):
        prefix = text[: match.start()]
        line_no = prefix.count("\n")
        item = _ITEM_ID_RE.match(lines[line_no])
        if item and int(item.group(2)) == int(
            match.group(1) or match.group(2) or match.group(3)
        ):
            continue  # the item's own identifier, in either written form
        attr = _ATTR_PREFIX_RE.search(prefix)
        markers[canonical_number(match)].append(attr.group(0).strip() if attr else "")
    return {num: sorted(vals) for num, vals in markers.items()}


def citation_attribution_issues(name: str, old: str, new: str) -> list[Issue]:
    """Findings for the attribution of each decision-item citation.

    Each citation number is judged as a set of attributions: an attribution the base
    had must still be present, while a number that was unattributed in the base may
    gain one, which is the WARNING half of the rule.
    """
    old_markers, new_markers = citation_markers(old), citation_markers(new)
    issues: list[Issue] = []
    for num in sorted(set(old_markers) | set(new_markers)):
        before = Counter(old_markers.get(num, []))
        after = Counter(new_markers.get(num, []))
        for value, count in sorted(before.items()):
            if not value:
                continue
            if after[value] >= count:
                after[value] -= count
                continue
            issues.append(
                Issue(
                    file=name,
                    line_no=0,
                    severity="ERROR",
                    message=f"attribution for citation {num} changed or removed",
                )
            )
        gained = sum(count for value, count in after.items() if value)
        if before and gained:
            issues.append(
                Issue(
                    file=name,
                    line_no=0,
                    severity="WARNING",
                    message=(
                        f"citation {num} gained an attribution it did not have; "
                        "provide a sentence-level mapping"
                    ),
                )
            )
    return issues


def split_front_matter(text: str) -> tuple[str, str]:
    """Return (front matter block, body) for a document starting with `---`."""
    if not text.startswith("---"):
        return "", text
    end = text.find("\n---", 3)
    if end == -1:
        return "", text
    return text[: end + 4], text[end + 4 :]


def sections(body: str) -> dict[str, str]:
    """Map each H2 heading to its normalized body text (up to the next H2)."""
    matches = list(_H2_RE.finditer(body))
    result: dict[str, str] = {}
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        result[m.group(1)] = _norm(body[m.end() : end])
    return result


def h2_sequence(body: str) -> list[str]:
    return [m.group(1) for m in _H2_RE.finditer(body)]


def invariants(body: str) -> dict[str, str]:
    return {m.group(1): _norm(m.group(2)) for m in _INV_RE.finditer(body)}


def _list_items(section_text: str) -> set[str]:
    return {_norm(i) for i in re.split(r"\s-\s", " " + section_text) if i.strip()}


def _drop_section(body: str, title: str) -> str:
    """The body without the H2 section `title` (up to the next H2 or the end)."""
    matches = list(_H2_RE.finditer(body))
    for i, match in enumerate(matches):
        if match.group(1) == title:
            end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
            return body[: match.start()] + body[end:]
    return body


def strip_cleanup_sections(
    name: str, old: str, new: str
) -> tuple[str, str, list[Issue]]:
    """Remove the sections the NEW text's cleanup marker names from both versions.

    A marker that names a section outside `_CLEANUP_PERMITTED` is an ERROR and exempts
    nothing; the permitted names on the same marker are still removed.
    """
    old_fm, old_body = split_front_matter(old)
    new_fm, new_body = split_front_matter(new)
    issues: list[Issue] = []
    for marker in _CLEANUP_MARKER_RE.findall(new_body):
        for title in (part.strip() for part in marker.split(",")):
            if title not in _CLEANUP_PERMITTED:
                issues.append(
                    Issue(
                        file=name,
                        line_no=0,
                        severity="ERROR",
                        message=(
                            "history-cleanup marker names a section that cleanup "
                            f"may not touch: {title}"
                        ),
                    )
                )
                continue
            old_body = _drop_section(old_body, title)
            new_body = _drop_section(new_body, title)
    return old_fm + old_body, new_fm + new_body, issues


def _item_findings(
    name: str,
    title: str,
    before: set[str],
    after: set[str],
    expectations: Sequence[Expectation],
    consumed: set[Expectation],
) -> list[Issue]:
    """Findings for one item section, the only class an expectation may downgrade."""
    issues: list[Issue] = []
    for label, items in (
        ("removed or changed", sorted(before - after)),
        ("added or changed", sorted(after - before)),
    ):
        for item in items:
            exp = _matching_expectation(item, expectations, consumed)
            if exp is None:
                severity, message = "ERROR", f"{title}: {label} item: {item}"
            else:
                consumed.add(exp)
                severity = EXPECTED
                message = f"{title}: expected change: {item} ({exp.reason})"
            issues.append(
                Issue(file=name, line_no=0, severity=severity, message=message)
            )
    return issues


def compare(
    name: str,
    old: str,
    new: str,
    *,
    expectations: Sequence[Expectation] = (),
    consumed: set[Expectation] | None = None,
) -> list[Issue]:
    """Return the preservation issues between two versions of one ADR."""
    old, new, marker_issues = strip_cleanup_sections(name, old, new)
    return marker_issues + _compare_text(
        name,
        old,
        new,
        expectations,
        consumed if consumed is not None else set(),
    )


def _compare_text(
    name: str,
    old: str,
    new: str,
    expectations: Sequence[Expectation],
    consumed: set[Expectation],
) -> list[Issue]:
    """Compare two versions of one ADR whose cleanup sections were already removed."""
    issues: list[Issue] = []

    def add(sev: str, msg: str) -> None:
        issues.append(Issue(file=name, line_no=0, severity=sev, message=msg))

    old_fm, old_body = split_front_matter(old)
    new_fm, new_body = split_front_matter(new)
    if old_fm != new_fm:
        add("ERROR", "front matter changed")
    if h2_sequence(old_body) != h2_sequence(new_body):
        add("ERROR", "H2 heading sequence changed")

    # Decision-item citations are compared in canonical form, so a change of the written
    # form is not a content change; the attribution is compared by its own pass at the end.
    old_canon, new_canon = (
        canonicalize_citations(old_body),
        canonicalize_citations(new_body),
    )

    old_inv, new_inv = invariants(old_canon), invariants(new_canon)
    for inv_id in sorted(old_inv.keys() - new_inv.keys()):
        add("ERROR", f"{inv_id} removed")
    for inv_id in sorted(new_inv.keys() - old_inv.keys()):
        add("ERROR", f"{inv_id} added")
    for inv_id in sorted(old_inv.keys() & new_inv.keys()):
        if old_inv[inv_id] != new_inv[inv_id]:
            add("ERROR", f"{inv_id} text changed")

    old_sec, new_sec = sections(old_canon), sections(new_canon)
    for title in ("Related ADRs", "Implementation References"):
        issues.extend(
            _item_findings(
                name,
                title,
                _list_items(old_sec.get(title, "")),
                _list_items(new_sec.get(title, "")),
                expectations,
                consumed,
            )
        )

    old_tests = set(_TEST_REF_RE.findall(old_body))
    new_tests = set(_TEST_REF_RE.findall(new_body))
    for ref in sorted(old_tests - new_tests):
        add("ERROR", f"test citation removed: {ref}")
    for ref in sorted(new_tests - old_tests):
        add("ERROR", f"test citation added: {ref}")

    for title in _ERROR_SECTIONS:
        if old_sec.get(title) != new_sec.get(title):
            add("ERROR", f"section '{title}' text changed")
    for title in _WARNING_SECTIONS:
        if old_sec.get(title) != new_sec.get(title):
            add(
                "WARNING",
                f"section '{title}' text changed; provide a sentence-level mapping",
            )

    for keyword, pattern in _NORMATIVE_RES.items():
        before_n, after_n = (
            len(pattern.findall(old_body)),
            len(pattern.findall(new_body)),
        )
        if after_n < before_n:
            add("WARNING", f"{keyword} count decreased: {before_n} -> {after_n}")

    old_ticks = set(_BACKTICK_RE.findall(old_body))
    new_ticks = set(_BACKTICK_RE.findall(new_body))
    lost = sorted(t for t in old_ticks - new_ticks if "/" in t or "::" in t)
    for token in lost:
        add("WARNING", f"backtick-quoted path/symbol no longer present: {token}")
    issues.extend(citation_attribution_issues(name, old_body, new_body))
    return issues


_ENDPOINT_RE = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE)\s+(/[\w/{}.:-]*)")
_STATUS_RE = re.compile(
    r"\b(200|201|202|204|400|401|403|404|409|412|422|429|500|503)\b"
)
_AUTOGEN_RE = re.compile(
    r"(<!--\s*AUTO-GENERATED[^>]*-->)(.*?)(<!--\s*END[^>]*-->)", re.DOTALL
)


def _is_code_token(token: str) -> bool:
    return "/" in token or "::" in token or "(" in token or "_" in token


def tokens(text: str) -> set[str]:
    """Collect endpoint pairs, status codes, and backtick-quoted path/symbol tokens."""
    found = {f"{m} {p}" for m, p in _ENDPOINT_RE.findall(text)}
    found |= {f"status {c}" for c in _STATUS_RE.findall(text)}
    prose = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    found |= {t for t in _INLINE_CODE_RE.findall(prose) if _is_code_token(t)}
    return found


def compare_generic(name: str, old: str, new: str) -> list[Issue]:
    """Return the per-file preservation issues for a non-ADR document."""
    issues: list[Issue] = []

    def add(sev: str, msg: str) -> None:
        issues.append(Issue(file=name, line_no=0, severity=sev, message=msg))

    old_fm, old_body = split_front_matter(old)
    new_fm, new_body = split_front_matter(new)
    if old_fm != new_fm:
        add("ERROR", "front matter changed")
    if new_body.count("```") % 2:
        add("ERROR", "unbalanced fenced code block")
    if h2_sequence(old_body) != h2_sequence(new_body):
        add("WARNING", "H2 heading sequence changed")
    if _AUTOGEN_RE.findall(old) != _AUTOGEN_RE.findall(new) or old.count(
        "AUTO-GENERATED"
    ) != new.count("AUTO-GENERATED"):
        add("ERROR", "AUTO-GENERATED block changed")
    for keyword, pattern in _NORMATIVE_RES.items():
        before_n, after_n = (
            len(pattern.findall(old_body)),
            len(pattern.findall(new_body)),
        )
        if after_n < before_n:
            add("WARNING", f"{keyword} count decreased: {before_n} -> {after_n}")
    return issues


def _git(*args: str) -> str:
    result = run_git(*args, cwd=REPO_ROOT)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def changed_docs(base: str, directory: str = "docs/10_adr") -> list[Path]:
    """Return Markdown files under `directory` whose content differs from `base`."""
    out = _git("diff", "--name-only", base, "--", directory)
    return [REPO_ROOT / line for line in out.splitlines() if line.endswith(".md")]


def sizes(text: str) -> Sizes:
    return Sizes(len(text.encode("utf-8")), len(text))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--base", default="HEAD", help="Git ref to compare against")
    parser.add_argument(
        "--dir",
        default="docs/10_adr",
        help="Directory of changed files to compare (default: docs/10_adr)",
    )
    parser.add_argument(
        "--expect-change",
        action="append",
        default=[],
        help="Item prefix whose change is justified (repeatable)",
    )
    parser.add_argument(
        "--reason",
        action="append",
        default=[],
        help="Justification for one --expect-change, paired by order (repeatable)",
    )
    args = parser.parse_args(argv)
    expectations = parse_expectations(args.expect_change, args.reason, parser)

    paths = [p.resolve() for p in args.files] or changed_docs(args.base, args.dir)
    if not paths:
        print("No changed ADR files.")
        return 0

    all_issues: list[Issue] = []
    consumed: set[Expectation] = set()
    total_before = total_after = 0
    old_tokens: set[str] = set()
    new_tokens: set[str] = set()
    print(f"{'File':<58} {'Before':>8} {'After':>8} {'Reduction':>10}")
    for path in sorted(paths):
        rel = path.relative_to(REPO_ROOT).as_posix()
        old = _git("show", f"{args.base}:{rel}")
        new = path.read_text(encoding="utf-8")
        before, after = sizes(old), sizes(new)
        total_before += before.bytes_
        total_after += after.bytes_
        pct = (before.bytes_ - after.bytes_) * 100 / before.bytes_
        print(f"{path.name[:58]:<58} {before.bytes_:>8} {after.bytes_:>8} {pct:>9.1f}%")
        if path.parent == ADR_DIR:
            all_issues.extend(
                compare(
                    path.name,
                    old,
                    new,
                    expectations=expectations,
                    consumed=consumed,
                )
            )
        else:
            all_issues.extend(compare_generic(path.name, old, new))
            old_tokens |= tokens(old)
            new_tokens |= tokens(new)
    all_issues.extend(unused_expectation_issues(expectations, consumed))
    expected = [i for i in all_issues if i.severity == EXPECTED]
    if expected:
        for issue in sorted(expected, key=lambda i: (i.file, i.line_no)):
            print(f"[EXPECTED] {issue.file}:{issue.line_no}: {issue.message}")
        print(f"\n{len(expected)} expected change(s).")
    for token in sorted(old_tokens - new_tokens):
        all_issues.append(
            Issue(
                file="(compared set)",
                line_no=0,
                severity="WARNING",
                message=f"no longer appears in any compared file: {token}",
            )
        )
    if total_before:
        pct = (total_before - total_after) * 100 / total_before
        print(f"{'TOTAL':<58} {total_before:>8} {total_after:>8} {pct:>9.1f}%")
    print("Tokens: unmeasured (no tokenizer bundled)\n")
    return report_and_exit([i for i in all_issues if i.severity != EXPECTED])


if __name__ == "__main__":
    sys.exit(main())
