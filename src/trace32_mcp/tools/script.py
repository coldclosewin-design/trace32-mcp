"""PRACTICE (.cmm) script execution (guarded)."""

from __future__ import annotations

from typing import Any, Optional

from ..safety import require_write
from ..session import T32Session


def register(mcp, session: T32Session) -> None:
    settings = session.settings

    @mcp.tool()
    async def t32_run_script(
        path: str, args: Optional[str] = None, timeout: Optional[float] = 120.0
    ) -> dict[str, Any]:
        """Run a PRACTICE script (.cmm) on the TRACE32 side via `DO <path> <args>`.

        Blocks until the script finishes (or `timeout` seconds elapse; pass null to
        wait indefinitely). The path is resolved by PowerView, not by this server.
        Guarded: requires T32_ALLOW_WRITE=true.
        """
        require_write(settings)
        do_arg = f"{path} {args}".strip() if args else path

        def _do(dbg) -> dict[str, Any]:
            dbg.cmm(do_arg, timeout=timeout)
            return {"script": do_arg, "ok": True}

        return await session.call(_do)
