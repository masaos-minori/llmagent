#!/usr/bin/env python3
"""scripts/shared/runtime_paths.py

Standard-library-only resolvers for the shared package that locate (a) the agent
config directory, (b) the Sudachi dictionary path, (c) the registry directory, and
(d) the repository root so all four resolve correctly inside a Nuitka ``--onefile``
binary while also supporting ``uv run`` development mode.

Implements (config-dir resolver), (Sudachi-dict resolver), (registry-dir resolver),
and (repository-root resolver).
Callers import the symbols they need::

    from shared.runtime_paths import (
        resolve_config_dir,
        resolve_registry_dir,
        resolve_repo_root,
    )
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# A Nuitka ``--onefile`` binary lives at ``/opt/llm/bin/<binary>`` (two levels
# below the install root), so the adjacent ``config/`` root is ``sys.argv[0]``'s
# parent.parent. Computed at import; only *used* behind the ``__compiled__``
# guard below, so it is harmless during a ``uv run`` development run.
_COMPILED_CONFIG_ROOT = Path(sys.argv[0]).resolve().parent.parent / "config"
# Installed Sudachi dictionary used by a compiled binary.
_COMPILED_SUDACHI_DICT = "/opt/llm/dict/system.dic"
# Repository-root development mode: ``config/`` beside the source tree (``uv run``).
_REPO_ROOT_CONFIG = Path(__file__).resolve().parent.parent.parent / "config"
# Registry directory deployed beside the install root (a compiled binary's
# ``__file__`` lives under a randomized /tmp onefile payload, so it cannot
# locate the repository-relative ``registry/`` on its own).
_COMPILED_REGISTRY_ROOT = Path(sys.argv[0]).resolve().parent.parent / "registry"
# Repository-root development mode: ``registry/`` beside the source tree (``uv run``).
_REPO_ROOT_REGISTRY = Path(__file__).resolve().parent.parent.parent / "registry"
# Repository root the Repository Context loader confines configured source paths to
# (same reason as the registry root: a compiled binary cannot locate it from
# ``__file__``).
_COMPILED_REPO_ROOT = Path(sys.argv[0]).resolve().parent.parent
# Repository-root development mode: repository root for path confinement (``uv run``).
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _assert_env_path(env_value: str, *, must_be_dir: bool) -> Path:
    """Return ``env_value`` as a ``Path``, failing fast if it does not exist.

    Raises:
        FileNotFoundError: If the path is missing, or is a file where a
            directory is required (or vice versa). The message names the
            offending path so callers get an actionable error instead of a
            silent fallback.
    """
    path = Path(env_value)
    if must_be_dir:
        if not path.is_dir():
            raise FileNotFoundError(f"Directory not found: {path}")
    elif not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    return path


def resolve_config_dir(config_dir: str | Path | None = None) -> Path:
    """Resolve the agent config directory.

    Precedence: explicit ``config_dir`` argument > ``LLMAGENT_CONFIG_DIR`` (must
    exist) > compiled-adjacent ``config/`` (only when ``__compiled__`` is
    present) > repository-root development mode ``config/``.

    Raises:
        FileNotFoundError: If ``LLMAGENT_CONFIG_DIR`` is set to a missing path.
    """
    if config_dir is not None:
        return Path(config_dir)
    if env := os.environ.get("LLMAGENT_CONFIG_DIR"):
        return _assert_env_path(env, must_be_dir=True)
    if "__compiled__" in globals():
        return Path(_COMPILED_CONFIG_ROOT)
    return Path(_REPO_ROOT_CONFIG)


def resolve_registry_dir(registry_dir: str | Path | None = None) -> Path:
    """Resolve the directory holding the machine-readable registries.

    Precedence: explicit ``registry_dir`` argument > ``LLMAGENT_REGISTRY_DIR``
    (must exist) > compiled-adjacent ``registry/`` (only when ``__compiled__``
    is present) > repository-root development mode ``registry/``.

    Raises:
        FileNotFoundError: If ``LLMAGENT_REGISTRY_DIR`` is set to a missing path.
    """
    if registry_dir is not None:
        return Path(registry_dir)
    if env := os.environ.get("LLMAGENT_REGISTRY_DIR"):
        return _assert_env_path(env, must_be_dir=True)
    if "__compiled__" in globals():
        return Path(_COMPILED_REGISTRY_ROOT)
    return Path(_REPO_ROOT_REGISTRY)


def resolve_repo_root(repo_root: str | Path | None = None) -> Path:
    """Resolve the repository root a loader confines its configured paths to.

    Precedence: explicit ``repo_root`` argument > ``LLMAGENT_REPO_ROOT`` (must
    exist) > compiled-adjacent install root (only when ``__compiled__`` is
    present) > repository-root development mode.

    Raises:
        FileNotFoundError: If ``LLMAGENT_REPO_ROOT`` is set to a missing path.
    """
    if repo_root is not None:
        return Path(repo_root)
    if env := os.environ.get("LLMAGENT_REPO_ROOT"):
        return _assert_env_path(env, must_be_dir=True)
    if "__compiled__" in globals():
        return Path(_COMPILED_REPO_ROOT)
    return Path(_REPO_ROOT)


def resolve_sudachi_dict_path(
    dict_path: str | None = None,
) -> str:
    """Resolve the Sudachi dictionary argument for ``Dictionary(...)``.

    Precedence: ``dict_path`` argument > ``LLMAGENT_SUDACHI_DICT`` (must exist)
    > compiled default ``/opt/llm/dict/system.dic`` (only when ``__compiled__``
    is present) > the literal ``"core"`` for ``uv run`` development.

    Returns:
        A dictionary path string or the literal ``"core"``. sudachipy's
        ``Dictionary`` accepts only strings; a ``Path`` raises ``TypeError``.

    Raises:
        FileNotFoundError: If ``LLMAGENT_SUDACHI_DICT`` or the compiled default
            points at a missing file.
    """
    if dict_path is not None:
        return str(dict_path)
    if env := os.environ.get("LLMAGENT_SUDACHI_DICT"):
        return str(_assert_env_path(env, must_be_dir=False))
    if "__compiled__" in globals():
        default = Path(_COMPILED_SUDACHI_DICT)
        if not default.is_file():
            raise FileNotFoundError(f"Sudachi dictionary not found: {default}")
        return str(default)
    return "core"
