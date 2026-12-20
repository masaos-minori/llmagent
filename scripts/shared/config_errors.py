#!/usr/bin/env python3
"""scripts/shared/config_errors.py — Configuration loading error classes."""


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
