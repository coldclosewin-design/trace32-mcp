"""MCP tool modules. Each exposes ``register(mcp, session)``."""

from . import command, debug, flash, script, status

__all__ = ["command", "debug", "flash", "script", "status"]


def register_all(mcp, session):
    status.register(mcp, session)
    debug.register(mcp, session)
    command.register(mcp, session)
    script.register(mcp, session)
    flash.register(mcp, session)
