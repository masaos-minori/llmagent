"""scripts/agent/shared/exceptions.py

Startup control flow exception, defined here so the startup modules can import it at
module level without an import cycle:
  - startup interruption -> StartupInterrupted (this module)

Canonical sources of the other errors:
  - command errors  -> agent.commands.exceptions
  - service errors  -> agent.services.exceptions
  - memory errors   -> agent.memory.exceptions
  - tool errors     -> agent.tool_exceptions
"""


class StartupInterrupted(BaseException):
    """Raised when a SIGINT/SIGTERM shutdown request interrupts the startup sequence."""
