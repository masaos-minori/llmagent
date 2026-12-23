#!/usr/bin/env python3
"""scripts/shared/config_loader.py

Shared configuration loader for agent pipeline modules.
Supports both TOML (.toml) and JSON (.json) config files.

File authorization boundary: a process may load only the files it was restricted
to via ``restrict_to()``. One normalization rule is shared between the permission
check and path resolution, so the two cannot diverge. The EventBus configuration
loader is the recorded exception: it loads through ``ConfigLoader`` with an
explicit path without calling ``restrict_to()``.
"""

from __future__ import annotations

import logging
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import orjson

from shared.runtime_paths import resolve_config_dir

logger = logging.getLogger(__name__)


class ConfigMissingError(ValueError):
    """Config file does not exist.

    Raised by:
        ConfigLoader.load()
        ConfigLoader.load_all()
    """


class ConfigParseError(ValueError):
    """Config file exists but cannot be parsed.

    Raised by:
        ConfigLoader.load()
        ConfigLoader.load_all()
    """


class ConfigReadError(ValueError):
    """Config file exists but cannot be read (permission, I/O).

    Raised by:
        ConfigLoader.load()
        ConfigLoader.load_all()
    """


class ConfigPermissionError(RuntimeError):
    """Process attempted to load a config file it is not permitted to access.

    Raised by:
        ConfigLoader.load()
        ConfigLoader.load_all()
        ConfigLoader.restrict_to()
    """


class ConfigIsolationError(RuntimeError):
    """Process started with a falsy own_config_file, so config isolation cannot be enforced.

    Raised by:
        MCPServer.run_http()
    """


class ConfigLoadError(RuntimeError):
    """Raised when configuration files cannot be loaded.

    Raised by:
        AgentContext.__init__()

    Construction without a cause is a defensive branch. The only
    production construction site (load_config in agent.config_builders)
    always passes a cause, so the no-cause path is unreachable from
    production and intentionally untested.
    """

    def __init__(self, message: str, cause: Exception | None = None) -> None:
        """Initialize with an optional chained exception cause."""
        if cause is not None:
            full_message = (
                f"Config load failed ({type(cause).__name__}: {cause}): {message}"
            )
        else:
            full_message = message
        super().__init__(full_message)


_BASE_CONFIG_FILES: tuple[str, ...] = ("agent.toml",)

_REQUIRED_CONFIG_FILES: frozenset[str] = frozenset(("agent.toml",))


def base_config_files() -> tuple[str, ...]:
    """Return the names of the base config files load_all() reads."""
    return _BASE_CONFIG_FILES


def _normalized_name(name: str) -> str:
    """Return the single normalized config name used by both permission checks and path resolution.

    Appends ``.toml`` when the name lacks a recognized config extension.
    """
    basename = Path(name).name
    if basename.endswith((".toml", ".json")):
        return basename
    return f"{basename}.toml"


class ConfigLoader:
    """Load and merge TOML or JSON config files from the config/ directory."""

    # Set by restrict_to() at process startup; None means unrestricted.
    _allowed_files: frozenset[str] | None = None

    @classmethod
    def restrict_to(cls, *filenames: str) -> None:
        """Restrict this process to loading only the specified config files.

        Call once at process startup (before any config is loaded). Any
        subsequent call to load() or load_all() that touches a file not in
        this set raises ConfigPermissionError.

        Raises:
            ConfigPermissionError: If a second, different restrict_to() call is
                attempted without first calling _reset_for_testing().
        """
        if not filenames:
            raise ValueError("restrict_to() requires at least one filename.")
        new_set = frozenset(_normalized_name(f) for f in filenames)
        if cls._allowed_files is not None and cls._allowed_files != new_set:
            msg = (
                f"Cannot change allowed-file set from {cls._allowed_files} to {new_set}. "
                "Call _reset_for_testing() first if this is a test-only reset."
            )
            raise ConfigPermissionError(msg)
        cls._allowed_files = new_set

    @classmethod
    def _reset_for_testing(cls) -> None:
        """Reset the allowed-file restriction for testing purposes only.

        This is a test-only mechanism. Production code MUST NOT call this method.
        After calling this, the next call to restrict_to() will establish a new
        allowed-file set.
        """
        cls._allowed_files = None

    def __init__(self, config_dir: Path | None = None) -> None:
        """Initialize with optional config directory path."""
        self._config_dir = resolve_config_dir(config_dir)

    # -- Public API ---------------------------------------------------------

    def load(self, *names: str) -> dict[str, Any]:
        """Read and merge one or more TOML or JSON config files; keys starting with '_' are excluded; raises ValueError on missing/parse error."""
        self._validate_names(names)
        self._check_permission(names)
        merged: dict[str, Any] = {}
        for name in names:
            filtered = self._filter_meta_keys(self._load_single(name))
            merged.update(filtered)
        return merged

    def load_all(self, strict: bool = True) -> dict[str, Any]:
        """Load all base config files from config/ in dependency order.

        Args:
            strict: If True (default), raise ConfigMissingError for any missing
                required config file. Required files are defined in
                _REQUIRED_CONFIG_FILES. If False, missing files are skipped
                with a debug log.

        Dict-valued keys are merged one level deep so that multiple MCP server
        config files can each contribute a [mcp_servers.<key>] section without
        overwriting entries from previously loaded files.
        """
        self._check_permission(_BASE_CONFIG_FILES, "load_all()")
        merged: dict[str, Any] = {}
        for name in _BASE_CONFIG_FILES:
            try:
                data = self._filter_meta_keys(self._load_single(name))
                self._merge_one_level(merged, data)
            except ConfigMissingError:
                if strict and name in _REQUIRED_CONFIG_FILES:
                    raise
                logger.debug("Config file not found: %s", name)
        return merged

    # -- Private helpers ----------------------------------------------------

    def _check_permission(self, names: tuple[str, ...], context: str = "") -> None:
        if self._allowed_files is None:
            return
        for name in names:
            basename = _normalized_name(name)
            if basename not in self._allowed_files:
                msg = f"This process is not permitted to load '{basename}'."
                if context:
                    msg += f" via {context}."
                msg += f" Allowed: {sorted(self._allowed_files)}"
                raise ConfigPermissionError(msg)

    @staticmethod
    def _validate_names(names: tuple[Any, ...]) -> None:
        """Ensure all names are non-empty strings."""
        if not names:
            raise ValueError("At least one config file name must be provided.")
        for name in names:
            if not isinstance(name, str) or not name.strip():
                raise TypeError(
                    f"Config file name must be a non-empty str, got: {name!r}"
                )

    def _load_single(self, name: str) -> dict[str, Any]:
        """Load and parse a single config file (TOML or JSON)."""
        path = self._resolve_path(name)
        suffix = path.suffix.lower()
        try:
            if suffix == ".toml":
                return tomllib.loads(path.read_text(encoding="utf-8"))
            parsed = orjson.loads(path.read_bytes())
            if not isinstance(parsed, dict):
                raise ValueError(
                    f"Config file {path} must be a top-level mapping, got {type(parsed).__name__}"
                )
            return dict(parsed)
        except FileNotFoundError as exc:
            raise ConfigMissingError(f"Config file not found: {path}") from exc
        except tomllib.TOMLDecodeError as exc:
            raise ConfigParseError(f"Invalid TOML in {path}: {exc}") from exc
        except orjson.JSONDecodeError as exc:
            raise ConfigParseError(f"Invalid JSON in {path}: {exc}") from exc
        except OSError as exc:
            raise ConfigReadError(f"Cannot read config file {path}: {exc}") from exc

    def _resolve_path(self, name: str) -> Path:
        """Resolve a config name to its full filesystem path through the single normalization rule."""
        return self._config_dir / _normalized_name(name)

    @staticmethod
    def _filter_meta_keys(data: Mapping[str, Any]) -> dict[str, Any]:
        """Remove keys starting with underscore from the config data."""
        return {k: v for k, v in data.items() if not k.startswith("_")}

    @staticmethod
    def _merge_one_level(merged: dict[str, Any], data: Mapping[str, Any]) -> None:
        """Merge `data` into `merged` in place, combining dict values one level deep."""
        for key, val in data.items():
            if isinstance(val, dict) and isinstance(merged.get(key), dict):
                merged[key] = {**merged[key], **val}
            else:
                merged[key] = val
