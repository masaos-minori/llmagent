#!/usr/bin/env python3
"""manage_binaries.py — Build info, freshness, swap, and rollback for the binaries.

Production runs the agent, the MCP servers, ``llmctl``, and the Event Bus as the
module set installed by ``swap --modules`` (``tools/_module_set.py``), so a
change under ``scripts/`` reaches production only after the affected packages are
rebuilt and the set is swapped. This tool keeps that logic out of the shell
scripts so it is testable:

  write-info       write ``<binary>.build-info.json`` (checksum, source commit,
                   dirty flag, build time) next to a freshly built binary
  check            report each binary as ok, stale, unknown, mismatch, or invalid
  swap             replace binaries in the bin directory from a staging directory,
                   only after every staged binary passes, saving the previous set
  rollback         restore the previous set saved by ``swap``
  record-revision  write ``DEPLOYED_REV`` under the install root

A binary is stale when files under the source paths it embeds (``BINARY_SOURCES``)
changed between its recorded build commit and the revision being deployed, so a
documentation-only commit does not make every binary stale.

Usage:
    python3 tools/manage_binaries.py write-info --binary PATH --module NAME
    python3 tools/manage_binaries.py check --bin-dir DIR --rev auto [--strict]
    python3 tools/manage_binaries.py swap --stage-dir DIR --bin-dir DIR [--consume]
    python3 tools/manage_binaries.py rollback --bin-dir DIR
    python3 tools/manage_binaries.py record-revision --root DIR --rev auto

The module build is handled as one set (``tools/_module_set.py``):
    python3 tools/manage_binaries.py check --modules --root DIR --rev auto [--strict]
    python3 tools/manage_binaries.py check --modules --stage-dir DIR --rev auto [--strict]
    python3 tools/manage_binaries.py swap --modules --stage-dir DIR --root DIR
    python3 tools/manage_binaries.py rollback --modules --root DIR

With ``--modules``, ``check`` takes exactly one of ``--root`` (the installed
current set) or ``--stage-dir`` (a staged set; the pre-deploy check
``deploy/deploy.sh`` runs before it writes anything).

Exit codes:
    0  Success (stale or unknown binaries only warn unless --strict)
    1  Integrity failure, strict freshness failure, or a swap/rollback/write failure
    2  Usage error
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
from datetime import UTC, datetime
from fnmatch import fnmatch
from pathlib import Path, PurePosixPath

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._tool_common import run_git

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_USAGE = 2

INFO_SUFFIX = ".build-info.json"
REVISION_FILE = "DEPLOYED_REV"
_ELF_MAGIC = b"\x7fELF"

# Paths shared by every MCP server binary.
_MCP_COMMON: tuple[str, ...] = (
    "scripts/mcp_servers/*.py",
    "scripts/shared/",
    "pyproject.toml",
    "uv.lock",
)

# Repository paths each binary embeds. An entry ending in "/" matches by prefix; an
# entry with "*" matches only direct children of its directory; otherwise the path
# must be equal. This table is the single source of truth for staleness.
BINARY_SOURCES: dict[str, tuple[str, ...]] = {
    "agent": (
        "scripts/agent/",
        "scripts/db/",
        "scripts/shared/",
        "scripts/rag/",
        # agent imports only the top-level mcp_servers modules, never a server package.
        "scripts/mcp_servers/*.py",
        "pyproject.toml",
        "uv.lock",
    ),
    "mcp_shell": ("scripts/mcp_servers/shell/", *_MCP_COMMON),
    "mcp_git": ("scripts/mcp_servers/git/", *_MCP_COMMON),
    "mcp_web_search": ("scripts/mcp_servers/web_search/", *_MCP_COMMON),
    "mcp_file_delete": ("scripts/mcp_servers/file/", *_MCP_COMMON),
    "mcp_file_write": ("scripts/mcp_servers/file/", *_MCP_COMMON),
    "mcp_file_read": ("scripts/mcp_servers/file/", *_MCP_COMMON),
    "mcp_github": ("scripts/mcp_servers/github/", *_MCP_COMMON),
    "mcp_cicd": ("scripts/mcp_servers/cicd/", *_MCP_COMMON),
    "mcp_rag_pipeline": (
        "scripts/mcp_servers/rag_pipeline/",
        "scripts/db/",
        "scripts/rag/",
        *_MCP_COMMON,
    ),
    "mcp_mdq": ("scripts/mcp_servers/mdq/", "scripts/db/", *_MCP_COMMON),
    # llmctl and eventbus run through the module set like every other program.
    "llmctl": (
        "scripts/agent/",
        "scripts/audit_store/",
        "scripts/db/",
        "scripts/eventbus/",
        "scripts/rag/",
        "scripts/shared/",
        "scripts/mcp_servers/*.py",
        "pyproject.toml",
        "uv.lock",
    ),
    "eventbus": (
        "scripts/eventbus/",
        "scripts/shared/",
        "pyproject.toml",
        "uv.lock",
    ),
}

# The ten mcp_<server> names are built from a single multi-main artifact and form one
# rebuild unit: a change under any server's embedded paths marks all ten stale, and an
# agent-only change marks none of them stale. Derived from the table so adding or
# removing a server keeps the unit in sync.
_MCP_NAMES: tuple[str, ...] = tuple(n for n in BINARY_SOURCES if n.startswith("mcp_"))


def _unit_sources(name: str) -> tuple[str, ...]:
    """Embedded paths of the rebuild unit ``name`` belongs to: the union over every MCP
    name for the ten MCP names, else the binary's own entry."""
    if name not in _MCP_NAMES:
        return BINARY_SOURCES[name]
    return tuple(sorted({entry for mcp in _MCP_NAMES for entry in BINARY_SOURCES[mcp]}))


# Statuses that mean the binary should be rebuilt.
_REBUILD_STATUSES = frozenset({"stale", "unknown", "mismatch", "invalid"})


def _utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _git(repo: Path, *args: str) -> str:
    """Run git in ``repo`` and return stdout; raise RuntimeError on failure."""
    try:
        proc = run_git("-C", str(repo), *args)
    except FileNotFoundError as exc:
        raise RuntimeError("git executable not found") from exc
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def _head(repo: Path) -> str:
    return _git(repo, "rev-parse", "HEAD").strip()


def _dirty(repo: Path) -> bool:
    """Return True when tracked files differ from HEAD (untracked files ignored)."""
    return bool(_git(repo, "status", "--porcelain", "--untracked-files=no").strip())


def _changed_paths(repo: Path, old: str, new: str) -> list[str]:
    out = _git(repo, "diff", "--name-only", old, new)
    return [line for line in out.splitlines() if line]


def _resolve_rev(rev: str, repo: Path) -> str:
    return _head(repo) if rev == "auto" else rev


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _info_path(binary: Path) -> Path:
    return binary.with_name(binary.name + INFO_SUFFIX)


def _write_json_atomic(path: Path, data: dict[str, object]) -> None:
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.chmod(tmp_name, 0o644)
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def _matches(path: str, entry: str) -> bool:
    if entry.endswith("/"):
        return path.startswith(entry)
    if "*" in entry:
        p, e = PurePosixPath(path), PurePosixPath(entry)
        return p.parent == e.parent and fnmatch(p.name, e.name)
    return path == entry


def _structural_problems(path: Path) -> list[str]:
    """Return problems with a binary file: missing, empty, not executable, not ELF."""
    if not path.is_file():
        return ["missing or not a regular file"]
    problems: list[str] = []
    if path.stat().st_size == 0:
        problems.append("empty file")
    if not path.stat().st_mode & stat.S_IXUSR:
        problems.append("not executable by its owner")
    with path.open("rb") as handle:
        if handle.read(4) != _ELF_MAGIC:
            problems.append("not an ELF file")
    return problems


def _dir_problems(directory: Path) -> list[str]:
    """Reject a bin directory that is group or world writable."""
    if directory.is_dir() and directory.stat().st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        return [f"{directory} is group or world writable"]
    return []


def write_info(binary: Path, module: str, repo: Path) -> Path:
    """Write the build-info file next to ``binary`` and return its path."""
    if not binary.is_file():
        raise RuntimeError(f"binary not found: {binary}")
    info = _info_path(binary)
    _write_json_atomic(
        info,
        {
            "name": binary.name,
            "module": module,
            "sha256": _sha256(binary),
            "source_commit": _head(repo),
            "source_dirty": _dirty(repo),
            "built_at": _utc_now(),
        },
    )
    return info


def _check_binary(name: str, bin_dir: Path, rev: str, repo: Path) -> tuple[str, str]:
    path = bin_dir / name
    problems = _structural_problems(path)
    if problems:
        return "invalid", "; ".join(problems)
    info_file = _info_path(path)
    if not info_file.is_file():
        return "unknown", "no build info (rebuild to record the source commit)"
    info = json.loads(info_file.read_text(encoding="utf-8"))
    if info.get("sha256") != _sha256(path):
        return "mismatch", "checksum differs from the recorded build info"
    if info.get("source_dirty"):
        return "stale", "built from a dirty working tree"
    built = str(info.get("source_commit", ""))
    if built == rev:
        return "ok", f"built from {built[:12]}"
    try:
        changed = _changed_paths(repo, built, rev)
    except RuntimeError:
        return "stale", f"recorded commit {built[:12]} is not in the repository"
    hits = sorted(
        p for p in changed if any(_matches(p, e) for e in _unit_sources(name))
    )
    if hits:
        return "stale", f"{len(hits)} embedded path(s) changed, e.g. {hits[0]}"
    return "ok", f"no embedded path changed since {built[:12]}"


def check(
    bin_dir: Path,
    rev: str,
    repo: Path,
    names: list[str],
    strict: bool,
) -> tuple[dict[str, tuple[str, str]], int]:
    """Check each named binary; return the per-binary results and an exit code."""
    resolved = _resolve_rev(rev, repo)
    results = {n: _check_binary(n, bin_dir, resolved, repo) for n in names}
    code = EXIT_OK
    if _dir_problems(bin_dir):
        code = EXIT_FAIL
    for status, _ in results.values():
        if status in ("mismatch", "invalid"):
            code = EXIT_FAIL
        elif strict and status in ("stale", "unknown"):
            code = EXIT_FAIL
    return results, code


def _place_binary(
    src: Path, dst: Path, tmp: Path, placed: dict[tuple[int, int], Path]
) -> None:
    """Put ``src`` at ``dst`` through ``tmp``: hard-link when an earlier name that
    shares ``src``'s inode was already placed on this filesystem, otherwise copy.

    The ten ``mcp_<server>`` names are one artifact, so linking keeps one on-disk copy
    instead of ten. A link that cannot be made (another filesystem, a filesystem
    without hard links) falls back to a copy.
    """
    info = src.stat()
    key = (info.st_dev, info.st_ino)
    first = placed.get(key)
    if first is not None:
        try:
            os.link(first, tmp)
            return
        except OSError:
            tmp.unlink(missing_ok=True)
    shutil.copy2(src, tmp)
    os.chmod(tmp, 0o755)  # nosec B103 — binaries must be executable; not group or world writable
    placed.setdefault(key, dst)


def _replace_files(src_dir: Path, dst_dir: Path, names: list[str]) -> list[str]:
    """Copy each binary (and its info) into ``dst_dir`` via a temporary name.

    Binaries that are hard links of one another in ``src_dir`` stay hard links of one
    another in ``dst_dir`` (see ``_place_binary``); info files are always copied.
    """
    done: list[str] = []
    placed: dict[tuple[int, int], Path] = {}
    for name in names:
        for suffix in ("", INFO_SUFFIX):
            src = src_dir / (name + suffix)
            if not src.is_file():
                continue
            dst = dst_dir / (name + suffix)
            tmp = dst_dir / (name + suffix + ".new")
            # A leftover may be a hard link to another file: never write into it.
            tmp.unlink(missing_ok=True)
            try:
                if suffix == "":
                    _place_binary(src, dst, tmp, placed)
                else:
                    shutil.copy2(src, tmp)
                os.replace(tmp, dst)
            except BaseException:
                tmp.unlink(missing_ok=True)
                raise
        done.append(name)
    return done


def _default_prev(bin_dir: Path) -> Path:
    return bin_dir.with_name(bin_dir.name + ".prev")


def _verify_binaries(directory: Path, names: list[str]) -> list[str]:
    problems: list[str] = []
    for name in names:
        path = directory / name
        issues = _structural_problems(path)
        info_file = _info_path(path)
        if not issues and info_file.is_file():
            recorded = json.loads(info_file.read_text(encoding="utf-8"))
            if recorded.get("sha256") != _sha256(path):
                issues.append("checksum differs from the recorded build info")
        problems.extend(f"{name}: {issue}" for issue in issues)
    return problems


def swap(
    stage_dir: Path,
    bin_dir: Path,
    prev_dir: Path,
    names: list[str],
    consume: bool,
) -> int:
    """Replace ``names`` in ``bin_dir`` from ``stage_dir``, one file at a time.

    Each file is replaced atomically. A failed swap restores the previous set; if
    that restore also fails the set may be mixed, which is reported with the
    previous set kept in ``prev_dir``. The set as a whole is not swapped atomically.
    """
    problems = _verify_binaries(stage_dir, names) + _dir_problems(bin_dir)
    if (bin_dir.parent / "modules" / "links").is_symlink():
        problems.append(f"a module set is current under {bin_dir.parent}")
    if problems:
        for problem in problems:
            print(f"swap refused: {problem}", file=sys.stderr)
        return EXIT_FAIL
    bin_dir.mkdir(parents=True, exist_ok=True)
    prev_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(prev_dir, 0o755)  # nosec B103 — readable directory; not group or world writable
    existing = [n for n in names if (bin_dir / n).is_file()]
    _replace_files(bin_dir, prev_dir, existing)
    try:
        _replace_files(stage_dir, bin_dir, names)
    except OSError as exc:
        print(f"swap failed ({exc}); restoring the previous set", file=sys.stderr)
        try:
            _replace_files(prev_dir, bin_dir, existing)
            for name in names:
                if name not in existing:
                    (bin_dir / name).unlink(missing_ok=True)
                    _info_path(bin_dir / name).unlink(missing_ok=True)
        except OSError as restore_exc:
            print(
                f"swap failed and the restore also failed ({restore_exc}); {bin_dir} "
                f"may hold a mixed set of new and old binaries. The previous set is "
                f"kept in {prev_dir}; restore it with: "
                f"python3 tools/manage_binaries.py rollback --bin-dir {bin_dir}",
                file=sys.stderr,
            )
        return EXIT_FAIL
    if consume and stage_dir.resolve() != bin_dir.resolve():
        for name in names:
            (stage_dir / name).unlink(missing_ok=True)
            _info_path(stage_dir / name).unlink(missing_ok=True)
    print(f"swapped {len(names)} binary(ies); previous set kept in {prev_dir}")
    return EXIT_OK


def rollback(bin_dir: Path, prev_dir: Path, names: list[str]) -> int:
    """Restore ``names`` from the previous set saved by ``swap``."""
    if not prev_dir.is_dir():
        print(f"rollback failed: no previous set at {prev_dir}", file=sys.stderr)
        return EXIT_FAIL
    selected = names or sorted(n for n in BINARY_SOURCES if (prev_dir / n).is_file())
    if not selected:
        print(f"rollback failed: {prev_dir} holds no binaries", file=sys.stderr)
        return EXIT_FAIL
    problems = _verify_binaries(prev_dir, selected)
    if problems:
        for problem in problems:
            print(f"rollback refused: {problem}", file=sys.stderr)
        return EXIT_FAIL
    try:
        _replace_files(prev_dir, bin_dir, selected)
    except OSError as exc:
        print(
            f"rollback failed ({exc}); {bin_dir} may hold a mixed set of new and old "
            f"binaries. The previous set is unchanged in {prev_dir}; run the rollback "
            f"again: python3 tools/manage_binaries.py rollback --bin-dir {bin_dir}",
            file=sys.stderr,
        )
        return EXIT_FAIL
    print(f"restored {len(selected)} binary(ies) from {prev_dir}")
    return EXIT_OK


def record_revision(root: Path, rev: str, repo: Path) -> Path:
    """Write ``DEPLOYED_REV`` under ``root`` and return its path."""
    binaries: dict[str, dict[str, str]] = {}
    for name in BINARY_SOURCES:
        path = root / "bin" / name
        if not path.is_file():
            continue
        info_file = _info_path(path)
        built = ""
        if info_file.is_file():
            built = str(
                json.loads(info_file.read_text(encoding="utf-8")).get(
                    "source_commit", ""
                )
            )
        binaries[name] = {"sha256": _sha256(path), "source_commit": built}
    data: dict[str, object] = {
        "commit": _resolve_rev(rev, repo),
        "dirty": _dirty(repo),
        "deployed_at": _utc_now(),
        "binaries": binaries,
    }
    from tools._module_set import revision_entry

    module_set = revision_entry(root)
    if module_set is not None:
        # The program names are links to the module stub, not onefile binaries.
        data["binaries"] = {}
        data["module_set"] = module_set
    target = root / REVISION_FILE
    _write_json_atomic(target, data)
    return target


def _split_names(raw: str) -> list[str]:
    return [n for n in raw.replace(",", " ").split() if n]


def _validate_names(names: list[str]) -> None:
    unknown = [n for n in names if n not in BINARY_SOURCES]
    if unknown:
        raise ValueError(f"unknown binary name(s): {', '.join(unknown)}")


def _add_module_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--modules", action="store_true", help="the module set form")
    parser.add_argument("--root", type=Path, help="install root (with --modules)")


def _run_modules(args: argparse.Namespace) -> int:
    from tools import _module_set

    if args.command == "check":
        if (args.stage_dir is None) == (args.root is None):
            raise ValueError(
                "check --modules needs exactly one of --root and --stage-dir"
            )
        rev = _resolve_rev(args.rev, args.repo)
        if args.stage_dir is not None:
            results = _module_set.check_staged(args.stage_dir, rev, args.repo)
        else:
            results = _module_set.check(args.root, rev, args.repo)
    else:
        if args.root is None:
            raise ValueError("--modules needs --root")
        if args.command == "swap":
            return _module_set.swap(args.stage_dir, args.root, args.repo)
        return _module_set.rollback(args.root, args.repo)
    if args.list_stale:
        print(" ".join(n for n, (s, _) in results.items() if s in _REBUILD_STATUSES))
        return EXIT_OK
    failing = {"mismatch", "invalid"} | ({"stale", "unknown"} if args.strict else set())
    for name, (status, detail) in results.items():
        print(f"{name}: {status} - {detail}")
    return EXIT_FAIL if any(s in failing for s, _ in results.values()) else EXIT_OK


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage Nuitka binaries.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("write-info", help="write build info next to a binary")
    p.add_argument("--binary", required=True, type=Path)
    p.add_argument("--module", required=True)
    p.add_argument("--repo", type=Path, default=Path("."))

    p = sub.add_parser("check", help="check freshness and integrity")
    p.add_argument("--bin-dir", type=Path)
    p.add_argument("--rev", default="auto")
    p.add_argument("--repo", type=Path, default=Path("."))
    p.add_argument("--names", default="")
    p.add_argument("--strict", action="store_true")
    p.add_argument("--list-stale", action="store_true")
    p.add_argument(
        "--stage-dir", type=Path, help="staged set directory (with --modules)"
    )
    _add_module_options(p)

    p = sub.add_parser("swap", help="swap a staged set into the bin directory")
    p.add_argument("--stage-dir", required=True, type=Path)
    p.add_argument("--bin-dir", type=Path)
    p.add_argument("--prev-dir", type=Path)
    p.add_argument("--names", default="")
    p.add_argument("--consume", action="store_true")
    p.add_argument("--repo", type=Path, default=Path("."))
    _add_module_options(p)

    p = sub.add_parser("rollback", help="restore the previous set")
    p.add_argument("--bin-dir", type=Path)
    p.add_argument("--prev-dir", type=Path)
    p.add_argument("--names", default="")
    p.add_argument("--repo", type=Path, default=Path("."))
    _add_module_options(p)

    p = sub.add_parser("record-revision", help="write DEPLOYED_REV")
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--rev", default="auto")
    p.add_argument("--repo", type=Path, default=Path("."))
    return parser


def _run(args: argparse.Namespace) -> int:
    if getattr(args, "modules", False):
        return _run_modules(args)
    if args.command in ("check", "swap", "rollback") and args.bin_dir is None:
        raise ValueError("--bin-dir is required without --modules")
    names = _split_names(getattr(args, "names", ""))
    _validate_names(names)
    if args.command == "write-info":
        print(write_info(args.binary, args.module, args.repo))
        return EXIT_OK
    if args.command == "check":
        results, code = check(
            args.bin_dir,
            args.rev,
            args.repo,
            names or list(BINARY_SOURCES),
            args.strict,
        )
        if args.list_stale:
            print(
                " ".join(n for n, (s, _) in results.items() if s in _REBUILD_STATUSES)
            )
            return EXIT_OK
        for name, (status, detail) in results.items():
            print(f"{name}: {status} - {detail}")
        for problem in _dir_problems(args.bin_dir):
            print(f"bin directory: {problem}", file=sys.stderr)
        return code
    if args.command == "swap":
        prev = args.prev_dir or _default_prev(args.bin_dir)
        selected = names or sorted(
            n for n in BINARY_SOURCES if (args.stage_dir / n).is_file()
        )
        if not selected:
            print("swap refused: no staged binaries found", file=sys.stderr)
            return EXIT_FAIL
        return swap(args.stage_dir, args.bin_dir, prev, selected, args.consume)
    if args.command == "rollback":
        prev = args.prev_dir or _default_prev(args.bin_dir)
        return rollback(args.bin_dir, prev, names)
    print(record_revision(args.root, args.rev, args.repo))
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and run the selected subcommand."""
    args = _build_parser().parse_args(argv)
    try:
        return _run(args)
    except ValueError as exc:
        print(f"usage error: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())
