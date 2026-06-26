"""Connection / state / system-info tools (read-only)."""

from __future__ import annotations

from typing import Any

from ..session import T32Session, state_label


def register(mcp, session: T32Session) -> None:
    @mcp.tool()
    async def t32_status() -> dict[str, Any]:
        """Report TRACE32 connection status, run state, CPU, and software version.

        Use this first to confirm the debugger is reachable and to see whether the
        target is running or stopped.
        """

        def _do(dbg) -> dict[str, Any]:
            result: dict[str, Any] = {"connected": True}

            state = dbg.get_state()
            result["state"] = state
            result["state_label"] = state_label(state)

            for key, fn in (
                ("cpu", lambda: dbg.fnc("CPU()")),
                ("software_build", lambda: dbg.fnc.software_build()),
            ):
                try:
                    result[key] = fn()
                except Exception as exc:  # noqa: BLE001
                    result[key] = f"<unavailable: {exc}>"
            return result

        return await session.call(_do)
