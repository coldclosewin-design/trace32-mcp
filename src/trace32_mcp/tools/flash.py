"""SW target flash programming (most strongly guarded)."""

from __future__ import annotations

from typing import Any, Optional

from ..safety import require_flash
from ..session import T32Session


def register(mcp, session: T32Session) -> None:
    settings = session.settings

    @mcp.tool()
    async def t32_flash(
        script: str, args: Optional[str] = None, timeout: Optional[float] = 600.0
    ) -> dict[str, Any]:
        """Program the target flash by running a PRACTICE flash script (.cmm).

        The script is expected to contain the FLASH/FLASHFILE sequence (e.g.
        FLASH.ReProgram / Data.LOAD / FLASH.ProgramAuto) appropriate for the target.
        Blocks until completion or `timeout` seconds. This erases/programs the
        target's flash memory.

        Guarded: requires T32_ALLOW_FLASH=true (separate from T32_ALLOW_WRITE).
        """
        require_flash(settings)
        do_arg = f"{script} {args}".strip() if args else script

        def _do(dbg) -> dict[str, Any]:
            dbg.cmm(do_arg, timeout=timeout)
            return {"flash_script": do_arg, "ok": True}

        return await session.call(_do)
