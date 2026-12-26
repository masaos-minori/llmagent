"""_module_set.py — The module build as one artifact set under the install root.

Layout, all under `<root>`:

  modules/<id>/       one set: `<pkg>.<abi>.so`, the launcher stub, their build info,
                      and the package data directories; never written into again
  modules/current     the set in use (the stub resolves it at start)
  modules/previous    the set `current` replaced
  modules/links       the one link a switch renames; `current` and `previous` go
                      through it, so both change together
  bin/<program>       hard link to the stub of the current set
  bin.onefile/        the files `bin` held before the first module swap

`<id>` is a hash of the set's content, so an identical build installs nothing new.
Used by `tools/manage_binaries.py --modules`. `check_staged` is the pre-deploy gate
`deploy/deploy.sh` runs on a staged set before it writes anything.
Standard library only.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shutil
import stat
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

# Program names come from the dispatcher table; reach it the way the build
# scripts reach the package sources (Phase 4 single source of truth, D4).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from entrypoints.programs import PROGRAMS  # noqa: E402

from tools.manage_binaries import (
    EXIT_FAIL,
    EXIT_OK,
    _changed_paths,
    _dir_problems,
    _info_path,
    _matches,
    _replace_files,
    _sha256,
    _verify_binaries,
    _write_json_atomic,
)

STUB = "llmagent-stub"
_ELF_MAGIC = b"\x7fELF"
_MANIFEST = "data-manifest.json"
_NOT_DATA = (".py", ".pyc", ".pyi", ".md")
_STUB_SOURCES = ("deploy/launcher_stub.c", "deploy/build_launcher_stub.sh")

# Every program name is a hard link to the stub. The `llmctl` dispatcher is not an
# entry of PROGRAMS but its bin name is still a program name.
PROGRAM_NAMES: tuple[str, ...] = ("llmctl",) + tuple(PROGRAMS)


def packages(repo: Path) -> list[str]:
    """First-party packages: every `scripts/<name>/` with an `__init__.py`."""
    found = sorted(p.parent.name for p in repo.glob("scripts/*/__init__.py"))
    if not found:
        raise RuntimeError(f"no package under {repo / 'scripts'}")
    return found


def _sources(name: str) -> tuple[str, ...]:
    if name == STUB:
        return _STUB_SOURCES
    return (f"scripts/{name}/", "pyproject.toml", "uv.lock")


def _artifact(directory: Path, name: str) -> tuple[Path | None, str]:
    """The file of one set member, or None and the reason."""
    if name == STUB:
        found = [directory / STUB] if (directory / STUB).is_file() else []
    else:
        found = sorted(directory.glob(f"{name}.*.so"))
    if len(found) != 1:
        return None, f"expected one file, found {len(found)}"
    return found[0], ""


def _file_problem(path: Path, name: str) -> tuple[str, str] | None:
    """(status, detail) when the file or its build info is not usable."""
    with path.open("rb") as handle:
        if handle.read(4) != _ELF_MAGIC:
            return "invalid", "not an ELF file"
    if name == STUB and not os.access(path, os.X_OK):
        return "invalid", "not executable"
    info_file = _info_path(path)
    if not info_file.is_file():
        return "unknown", "no build info"
    info = json.loads(info_file.read_text(encoding="utf-8"))
    if info.get("sha256") != _sha256(path):
        return "mismatch", "checksum differs from the recorded build info"
    return None


def _data_files(directory: Path, names: list[str]) -> list[Path]:
    return [
        p
        for name in names
        for p in sorted((directory / name).rglob("*"))
        if p.is_file()
    ]


def _missing_data(directory: Path, names: list[str], repo: Path) -> list[str]:
    """Data files of the packages that the staged set does not hold."""
    missing: list[str] = []
    for name in names:
        source = repo / "scripts" / name
        for path in sorted(source.rglob("*")):
            if (
                path.is_file()
                and path.suffix not in _NOT_DATA
                and "__pycache__" not in path.parts
                and not (directory / name / path.relative_to(source)).is_file()
            ):
                missing.append(f"{name}: data file {path.relative_to(source)} missing")
    return missing


def _data_problems(directory: Path, names: list[str]) -> list[str]:
    """Data files of an installed set that differ from its manifest."""
    manifest = directory / _MANIFEST
    if not manifest.is_file():
        return [f"{directory}: no data manifest"]
    recorded = json.loads(manifest.read_text(encoding="utf-8"))
    actual = {
        str(p.relative_to(directory)): _sha256(p) for p in _data_files(directory, names)
    }
    return [
        f"{directory / path}: data file differs from the manifest"
        for path in sorted(recorded.keys() | actual.keys())
        if recorded.get(path) != actual.get(path)
    ]


def _writable(path: Path) -> bool:
    return bool(path.lstat().st_mode & (stat.S_IWGRP | stat.S_IWOTH))


def _permission_problems(root: Path) -> list[str]:
    """Group or world writable entries of the trusted part of the root."""
    modules = root / "modules"
    candidates = [root, root / "bin", root / "bin.onefile", modules]
    for name in ("current", "previous"):
        target = _target(modules, name)
        if target is not None:
            candidates += [modules / target, *(modules / target).rglob("*")]
    return [
        f"{p} is group or world writable"
        for p in candidates
        if p.exists() and not p.is_symlink() and _writable(p)
    ]


def _set_problems(directory: Path, names: list[str]) -> list[str]:
    return verify(directory, names) + _data_problems(directory, names)


@contextmanager
def _locked(root: Path) -> Iterator[None]:
    """One swap or rollback at a time on this root."""
    with (root / ".modules.lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def verify(directory: Path, names: list[str]) -> list[str]:
    """Problems that keep `directory` from being installed as a complete set."""
    problems: list[str] = []
    for name in (*names, STUB):
        path, reason = _artifact(directory, name)
        if path is None:
            problems.append(f"{name}: {reason}")
            continue
        problem = _file_problem(path, name)
        if problem:
            problems.append(f"{name}: {problem[1]}")
    return problems


def _members(directory: Path, names: list[str]) -> list[Path]:
    """Every file of the set in `directory`: artifacts, build info, package data."""
    files: list[Path] = []
    for name in (*names, STUB):
        path, reason = _artifact(directory, name)
        if path is None:
            raise RuntimeError(f"{name}: {reason}")
        files += [path, _info_path(path)]
    return files + _data_files(directory, names)


def _set_id(directory: Path, names: list[str]) -> str:
    digest = hashlib.sha256()
    for path in _members(directory, names):
        # Build info holds the build time; the artifact it describes is hashed.
        if path.name.endswith(".build-info.json"):
            continue
        digest.update(f"{path.relative_to(directory)}\0{_sha256(path)}\0".encode())
    return digest.hexdigest()[:16]


def _install(stage: Path, modules: Path, names: list[str]) -> str:
    """Copy the staged set into `modules/<id>` and return the id."""
    set_id = _set_id(stage, names)
    target = modules / set_id
    if target.is_dir():
        if _set_id(target, names) != set_id:
            raise RuntimeError(f"installed set {target} differs from its id")
        # An identical rebuild: take its newer build info, which nothing maps.
        for source in _members(stage, names):
            if source.name.endswith(".build-info.json"):
                info = json.loads(source.read_text(encoding="utf-8"))
                _write_json_atomic(target / source.relative_to(stage), info)
        problems = _set_problems(target, names)
        if problems:
            raise RuntimeError(f"installed set is not usable: {'; '.join(problems)}")
        return set_id
    tmp = modules / f".new-{set_id}"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    for source in _members(stage, names):
        destination = tmp / source.relative_to(stage)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        os.chmod(destination, 0o755 if source.name == STUB else 0o644)  # nosec B103 — not group or world writable
    manifest = {str(p.relative_to(tmp)): _sha256(p) for p in _data_files(tmp, names)}
    _write_json_atomic(tmp / _MANIFEST, dict(manifest))
    for directory in (tmp, *(p for p in tmp.rglob("*") if p.is_dir())):
        os.chmod(directory, 0o755)  # nosec B103 — not group or world writable
    os.rename(tmp, target)
    return set_id


def _target(modules: Path, name: str) -> str | None:
    """Set id that `current` or `previous` names, or None."""
    link = modules / "links" / name
    return Path(os.readlink(link)).name if link.is_symlink() else None


def _symlink(link: Path, value: str) -> None:
    """Create or replace `link` by one rename."""
    tmp = link.with_name(link.name + ".new")
    tmp.unlink(missing_ok=True)
    os.symlink(value, tmp)
    os.replace(tmp, link)


def _point(modules: Path, current: str | None, previous: str | None) -> None:
    """Make `current` and `previous` name these sets, both by one rename."""
    if current is None:
        for name in ("current", "previous", "links"):
            (modules / name).unlink(missing_ok=True)
        return
    state = modules / f".links-{current}-{previous or 'none'}"
    if not state.is_dir():
        tmp = modules / ".links-new"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir()
        os.chmod(tmp, 0o755)  # nosec B103 — not group or world writable
        os.symlink(f"../{current}", tmp / "current")
        if previous is not None:
            os.symlink(f"../{previous}", tmp / "previous")
        os.rename(tmp, state)
    _symlink(modules / "links", state.name)
    for name in ("current", "previous"):
        if not (modules / name).is_symlink():
            _symlink(modules / name, f"links/{name}")


def _is_program(path: Path, stub: Path) -> bool:
    """True when `path` is a hard link (not a symlink) to `stub`."""
    return not path.is_symlink() and path.is_file() and os.path.samefile(path, stub)


def _link_names(bin_dir: Path, stub: Path) -> None:
    """Make every program name in `bin_dir` a hard link to `stub`."""
    for name in PROGRAM_NAMES:
        destination = bin_dir / name
        if not _is_program(destination, stub):
            tmp = bin_dir / (name + ".new")
            tmp.unlink(missing_ok=True)
            os.link(stub, tmp)
            os.replace(tmp, destination)
        _info_path(destination).unlink(missing_ok=True)


def _is_stub_link(path: Path, modules: Path) -> bool:
    return path.is_file() and any(
        os.path.samefile(path, stub) for stub in modules.glob(f"*/{STUB}")
    )


def _save_bin(root: Path) -> None:
    """Keep what `bin` holds before the first module swap, for rollback.

    A `bin` that already holds stub links is not saved over an earlier copy.
    """
    bin_dir, backup = root / "bin", root / "bin.onefile"
    existing = [n for n in PROGRAM_NAMES if (bin_dir / n).is_file()]
    if any(_is_stub_link(bin_dir / n, root / "modules") for n in existing):
        return
    tmp = root / "bin.onefile.new"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    os.chmod(tmp, 0o755)  # nosec B103 — not group or world writable
    _replace_files(bin_dir, tmp, existing)
    shutil.rmtree(backup, ignore_errors=True)
    os.rename(tmp, backup)


def _restore_bin(root: Path) -> None:
    """Put the saved files back into `bin` and remove the program names it lacked."""
    bin_dir, backup = root / "bin", root / "bin.onefile"
    saved = [n for n in PROGRAM_NAMES if (backup / n).is_file()]
    _replace_files(backup, bin_dir, saved)
    for name in PROGRAM_NAMES:
        if name not in saved:
            (bin_dir / name).unlink(missing_ok=True)


def _activate(root: Path, current: str | None, previous: str | None) -> None:
    """Point the links at a state and give the program names its stub.

    Going back to the saved files restores `bin` first, so an interrupted
    rollback still has a current set and can be run again.
    """
    modules = root / "modules"
    if current is None:
        _restore_bin(root)
        _point(modules, None, None)
    else:
        _point(modules, current, previous)
        _link_names(root / "bin", modules / current / STUB)


def _change(root: Path, new: tuple[str | None, str | None]) -> None:
    """Activate `new` (current, previous); on a failure activate the old state."""
    modules = root / "modules"
    old = (_target(modules, "current"), _target(modules, "previous"))
    try:
        _activate(root, *new)
    except OSError:
        _activate(root, *old)
        raise


def _prune(modules: Path) -> None:
    """Remove unused sets and link states; a failure only warns."""
    keep = {_target(modules, "current"), _target(modules, "previous")}
    if (modules / "links").is_symlink():
        keep.add(os.readlink(modules / "links"))
    for entry in modules.iterdir():
        if entry.is_dir() and not entry.is_symlink() and entry.name not in keep:
            try:
                shutil.rmtree(entry)
            except OSError as exc:
                print(f"warning: could not remove {entry}: {exc}", file=sys.stderr)


def _foreign_programs(root: Path) -> list[str]:
    """Program names whose file is neither a stub link nor the saved one.

    Something else placed them since the module swap; swapping would lose them.
    """
    modules, backup = root / "modules", root / "bin.onefile"
    if _target(modules, "current") is None:
        return []
    foreign: list[str] = []
    for name in PROGRAM_NAMES:
        path, saved = root / "bin" / name, backup / name
        if (
            path.is_file()
            and not path.is_symlink()
            and not _is_stub_link(path, modules)
            and not (saved.is_file() and _sha256(saved) == _sha256(path))
        ):
            foreign.append(f"bin/{name} is not a link to a module stub")
    return foreign


def _report(action: str, problems: list[str]) -> int:
    for problem in problems:
        print(f"{action} refused: {problem}", file=sys.stderr)
    return EXIT_FAIL


def swap(stage: Path, root: Path, repo: Path) -> int:
    """Install the staged set and switch to it; on a failure nothing changes."""
    names = packages(repo)
    modules, bin_dir = root / "modules", root / "bin"
    problems = verify(stage, names) + _missing_data(stage, names, repo)
    problems += _dir_problems(root) + _dir_problems(bin_dir) + _dir_problems(modules)
    if problems:
        return _report("swap", problems)
    for directory in (modules, bin_dir):
        directory.mkdir(parents=True, exist_ok=True)
        os.chmod(directory, 0o755)  # nosec B103 — not group or world writable
    with _locked(root):
        foreign = _foreign_programs(root)
        if foreign:
            return _report("swap", foreign)
        set_id = _install(stage, modules, names)
        current = _target(modules, "current")
        previous = _target(modules, "previous")
        if current is None:
            _save_bin(root)
        _change(root, (set_id, current if current not in (None, set_id) else previous))
        _prune(modules)
    print(f"module set {set_id} is current (previous: {current or 'none'})")
    return EXIT_OK


def rollback(root: Path, repo: Path) -> int:
    """Restore the previous set, or the files saved before the first module swap."""
    modules = root / "modules"
    if _target(modules, "current") is None:
        print(f"rollback failed: no module set under {modules}", file=sys.stderr)
        return EXIT_FAIL
    with _locked(root):
        current = _target(modules, "current")
        previous = _target(modules, "previous")
        problems = _permission_problems(root)
        if previous is not None:
            problems += _set_problems(modules / previous, packages(repo))
            if problems:
                return _report("rollback", problems)
            _change(root, (previous, current))
            print(f"restored module set {previous}")
            return EXIT_OK
        backup = root / "bin.onefile"
        saved = [n for n in PROGRAM_NAMES if (backup / n).is_file()]
        if not saved:
            print(
                "rollback failed: no previous set and no saved files", file=sys.stderr
            )
            return EXIT_FAIL
        problems += _verify_binaries(backup, saved)
        if problems:
            return _report("rollback", problems)
        _change(root, (None, None))
    print(f"restored the files of {backup}")
    return EXIT_OK


def _check_member(name: str, directory: Path, rev: str, repo: Path) -> tuple[str, str]:
    path, reason = _artifact(directory, name)
    if path is None:
        return "invalid", reason
    problem = _file_problem(path, name)
    if problem:
        return problem
    info = json.loads(_info_path(path).read_text(encoding="utf-8"))
    if info.get("source_dirty"):
        return "stale", "built from a dirty working tree"
    built = str(info.get("source_commit", ""))
    try:
        changed = _changed_paths(repo, built, rev) if built != rev else []
    except RuntimeError:
        return "stale", f"recorded commit {built[:12]} is not in the repository"
    hits = sorted(p for p in changed if any(_matches(p, e) for e in _sources(name)))
    if hits:
        return "stale", f"{len(hits)} source path(s) changed, e.g. {hits[0]}"
    return "ok", f"no source path changed since {built[:12]}"


def check(root: Path, rev: str, repo: Path) -> dict[str, tuple[str, str]]:
    """Status of every member of the current set and of the program names."""
    current = root / "modules" / "current"
    names = packages(repo)
    if not current.is_dir():
        return {"current": ("invalid", f"no module set at {current}")}
    results = {n: _check_member(n, current, rev, repo) for n in (*names, STUB)}
    stub = current / STUB
    for name in PROGRAM_NAMES:
        if not (stub.is_file() and _is_program(root / "bin" / name, stub)):
            results[name] = ("invalid", "not a hard link to the current stub")
    for problem in _data_problems(current, names) + _permission_problems(root):
        results[problem] = ("invalid", "installed files are not as recorded")
    return results


def check_staged(stage: Path, rev: str, repo: Path) -> dict[str, tuple[str, str]]:
    """Status of every member of a staged set against the revision to deploy.

    Completeness, file form, build info, checksums, source freshness, and the
    package data the stage must hold; program names and installed-set
    permissions apply only under an install root. `deploy/deploy.sh` runs this
    through `check --modules --stage-dir` before anything is written.
    """
    names = packages(repo)
    results = {n: _check_member(n, stage, rev, repo) for n in (*names, STUB)}
    for problem in _missing_data(stage, names, repo):
        results[problem] = ("invalid", "staged package data missing")
    return results


def revision_entry(root: Path) -> dict[str, object] | None:
    """The current set's id and source commits for `DEPLOYED_REV`, or None."""
    modules = root / "modules"
    set_id = _target(modules, "current")
    if set_id is None:
        return None
    commits: dict[str, str] = {}
    for info_file in sorted((modules / set_id).glob("*.build-info.json")):
        info = json.loads(info_file.read_text(encoding="utf-8"))
        commits[str(info.get("module", info_file.name))] = str(
            info.get("source_commit", "")
        )
    return {"id": set_id, "source_commits": commits}
