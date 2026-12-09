"""tests/audit_store/test_removed_audit_names.py

Guard test for Plan auditsql006 (REQ-006, AC-6): the legacy audit-file names retired by
the Plan (`audit_log_file`, `audit_log_path` and its upper-case form, `_build_audit_logger`,
`_audit_log_safe`, `audit_logger`, `audit_log_writable`, `audit.log`, `_audit.log`) must not
reappear anywhere under `scripts/`, `config/`, `deploy/`, or `registry/`. The only tolerated
hits are the three `reject_removed_keys(...)` lines that reject the removed config keys by
name. The scan uses `pathlib` and `re` only, so it runs in any environment; scanning
`tests/`, `docs/`, or `skills/` is out of scope (the Plan's Issue asks for a maintained test,
not a new `tools/` checker).
"""

from __future__ import annotations

import re
from pathlib import Path

REMOVED_NAMES = (
    "audit_log_file",
    "audit_log_path",
    "AUDIT_LOG_PATH",
    "_build_audit_logger",
    "_audit_log_safe",
    "audit_logger",
    "audit_log_writable",
    "audit.log",
    "_audit.log",
)

NAMES_RE = re.compile(
    "|".join(re.escape(name) for name in REMOVED_NAMES), re.IGNORECASE
)

REPO_ROOT = Path(__file__).resolve().parents[2]
ROOTS = ("scripts", "config", "deploy", "registry")

# The three config parsers that carry the removal as a rejection rule; only their
# `reject_removed_keys(` lines may name a removed key. Repository-relative POSIX paths
# so the test is independent of the working directory.
ALLOWED_SITES = (
    "scripts/mcp_servers/shell/shell_models.py",
    "scripts/mcp_servers/git/git_models.py",
    "scripts/mcp_servers/github/github_models_config.py",
)

SCANNED_SUFFIXES = {
    ".py",
    ".toml",
    ".yaml",
    ".yml",
    ".sh",
    ".json",
    ".txt",
    ".cfg",
    ".ini",
}


def find_removed_names(
    roots: tuple[str, ...],
    names_regex: re.Pattern[str],
    allowed_sites: tuple[str, ...],
    root: Path = REPO_ROOT,
) -> list[tuple[str, int, str]]:
    """Return `(relative path, line number, matched name)` for every disallowed hit.

    Hidden directories, `__pycache__`, `*.egg-info`, and files with a suffix outside
    `SCANNED_SUFFIXES` are skipped, so a local gitignored cache never enters the scan.
    Within an allow-listed file only a line carrying `reject_removed_keys(` is tolerated;
    any other legacy name in the same file is still reported.
    """
    hits: list[tuple[str, int, str]] = []
    for rel_root in roots:
        base = root / rel_root
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file() or path.suffix not in SCANNED_SUFFIXES:
                continue
            rel = path.relative_to(root).as_posix()
            parts = rel.split("/")
            if any(
                part.startswith(".")
                or part == "__pycache__"
                or part.endswith(".egg-info")
                for part in parts
            ):
                continue
            allowed = rel in allowed_sites
            for lineno, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), start=1
            ):
                match = names_regex.search(line)
                if match is None:
                    continue
                if allowed and "reject_removed_keys(" in line:
                    continue
                hits.append((rel, lineno, match.group(0)))
    return hits


class TestRealTree:
    """The shipped tree carries none of the removed names (AC-6)."""

    def test_no_hit_in_scripts_config_deploy_registry(self) -> None:
        assert find_removed_names(ROOTS, NAMES_RE, ALLOWED_SITES) == []


class TestScanRule:
    """The scan reports a reintroduced name and tolerates only the three rejection lines."""

    def test_a_reintroduced_name_in_another_case_is_reported(
        self, tmp_path: Path
    ) -> None:
        target = tmp_path / "scripts" / "legacy.py"
        target.parent.mkdir(parents=True)
        target.write_text('LOG = "AUDIT.LOG"\n', encoding="utf-8")
        hits = find_removed_names(ROOTS, NAMES_RE, ALLOWED_SITES, root=tmp_path)
        assert hits == [("scripts/legacy.py", 1, "AUDIT.LOG")]

    def test_a_reject_line_in_an_allowlisted_file_is_not_reported(
        self, tmp_path: Path
    ) -> None:
        target = tmp_path / "scripts/mcp_servers/shell/shell_models.py"
        target.parent.mkdir(parents=True)
        target.write_text(
            'reject_removed_keys(d, ("audit_log_path",), section="shell_mcp_server.toml")\n',
            encoding="utf-8",
        )
        assert find_removed_names(ROOTS, NAMES_RE, ALLOWED_SITES, root=tmp_path) == []

    def test_a_reject_line_in_another_file_is_still_reported(
        self, tmp_path: Path
    ) -> None:
        target = tmp_path / "scripts/mcp_servers/other/models.py"
        target.parent.mkdir(parents=True)
        target.write_text(
            'reject_removed_keys(d, ("audit_log_path",), section="other.toml")\n',
            encoding="utf-8",
        )
        hits = find_removed_names(ROOTS, NAMES_RE, ALLOWED_SITES, root=tmp_path)
        assert hits == [("scripts/mcp_servers/other/models.py", 1, "audit_log_path")]
