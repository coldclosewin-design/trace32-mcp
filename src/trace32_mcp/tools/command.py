"""Arbitrary command passthrough (guarded)."""

from __future__ import annotations

from typing import Any

from ..safety import require_write
from ..session import T32Session


def register(mcp, session: T32Session) -> None:
    settings = session.settings

    @mcp.tool()
    async def t32_run_command(command: str) -> dict[str, Any]:
        """Execute an arbitrary TRACE32 PRACTICE command and return the message line.

        This is a power tool: a command can do anything, including destructive
        operations, so it is guarded. Requires T32_ALLOW_WRITE=true.
        Examples: "Data.Set 0x1000 %Long 0xDEAD", "SYStem.Up", "Register.Set PC 0x0".
        """
        require_write(settings)

        def _do(dbg) -> dict[str, Any]:
            dbg.cmd(command)
            message = ""
            try:
                message = dbg.get_message().text
            except Exception:  # noqa: BLE001
                pass
            return {"command": command, "ok": True, "message": message}

        return await session.call(_do)
