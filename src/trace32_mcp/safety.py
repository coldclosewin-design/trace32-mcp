"""Safety guards for destructive operations.

Write/flash operations act on real hardware, so they are gated behind
environment flags that default to OFF. When a guard is closed we raise a
``GuardError`` whose message tells the caller exactly which flag to set.
"""

from __future__ import annotations

from .config import Settings


class GuardError(RuntimeError):
    """Raised when a destructive tool is called while its guard is disabled."""


def require_write(settings: Settings) -> None:
    """Allow memory/register writes, arbitrary commands, and script execution."""
    if not settings.allow_write:
        raise GuardError(
            "This operation can modify the target and is disabled. "
            "Set T32_ALLOW_WRITE=true (e.g. in .vscode/mcp.json env) to enable "
            "writes, arbitrary commands, and script execution."
        )


def require_flash(settings: Settings) -> None:
    """Allow flash programming (the most dangerous operation)."""
    if not settings.allow_flash:
        raise GuardError(
            "Flash programming is disabled. Set T32_ALLOW_FLASH=true to enable "
            "t32_flash. This will erase/program the target's flash memory."
        )
