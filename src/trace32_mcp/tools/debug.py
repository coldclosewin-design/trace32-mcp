"""Debugging tools: memory, registers, variables, run control, breakpoints."""

from __future__ import annotations

from typing import Any, Optional

from ..safety import require_write
from ..session import T32Session, state_label


def _make_address(dbg, address: str, access: Optional[str]):
    """Build a PyRCL Address from a hex/decimal literal or a symbol expression."""
    s = address.strip()
    try:
        value = int(s, 0)  # handles "0x1000", "4096", etc.
    except ValueError:
        # Treat as a TRACE32 address expression / symbol, e.g. "P:0x0" or "main".
        return dbg.address.from_string(s)
    if access:
        return dbg.address(value=value, access=access)
    return dbg.address(value=value)


def _hex_to_bytes(data: str) -> bytes:
    cleaned = data.strip().lower().replace("0x", "").replace(" ", "").replace("_", "")
    return bytes.fromhex(cleaned)


def register(mcp, session: T32Session) -> None:
    settings = session.settings

    # -- memory ---------------------------------------------------------------

    @mcp.tool()
    async def t32_read_memory(
        address: str, length: int, access: Optional[str] = None
    ) -> dict[str, Any]:
        """Read `length` bytes of target memory starting at `address`.

        `address` accepts a hex literal ("0x20000000"), a decimal number, or a
        TRACE32 address expression/symbol. `access` is an optional access class
        such as "D" (data) or "P" (program). Returns the data as a hex string.
        """

        def _do(dbg) -> dict[str, Any]:
            data = dbg.memory.read(_make_address(dbg, address, access), length=length)
            raw = bytes(data)
            return {"address": address, "length": len(raw), "hex": raw.hex()}

        return await session.call(_do)

    @mcp.tool()
    async def t32_write_memory(
        address: str, data: str, access: Optional[str] = None
    ) -> dict[str, Any]:
        """Write bytes (given as a hex string, e.g. "0a1b2c") to target memory.

        Guarded: requires T32_ALLOW_WRITE=true.
        """
        require_write(settings)
        payload = _hex_to_bytes(data)

        def _do(dbg) -> dict[str, Any]:
            dbg.memory.write(_make_address(dbg, address, access), payload)
            return {"address": address, "written": len(payload)}

        return await session.call(_do)

    # -- registers ------------------------------------------------------------

    @mcp.tool()
    async def t32_read_register(name: str) -> dict[str, Any]:
        """Read a single CPU register by name (e.g. "PC", "R0", "SP")."""

        def _do(dbg) -> dict[str, Any]:
            reg = dbg.register.read_by_name(name)
            return {"name": reg.name, "value": reg.value, "hex": hex(reg.value)}

        return await session.call(_do)

    @mcp.tool()
    async def t32_list_registers() -> dict[str, Any]:
        """Read all core CPU registers and return them as a name -> hex map."""

        def _do(dbg) -> dict[str, Any]:
            regs = {}
            for reg in dbg.register.read_all():
                try:
                    regs[reg.name] = hex(reg.value)
                except Exception:  # noqa: BLE001
                    regs[reg.name] = str(reg.value)
            return {"registers": regs}

        return await session.call(_do)

    @mcp.tool()
    async def t32_write_register(name: str, value: int) -> dict[str, Any]:
        """Write an integer value to a CPU register.

        Guarded: requires T32_ALLOW_WRITE=true.
        """
        require_write(settings)

        def _do(dbg) -> dict[str, Any]:
            reg = dbg.register.write_by_name(name, value)
            return {"name": name, "value": getattr(reg, "value", value)}

        return await session.call(_do)

    # -- variables ------------------------------------------------------------

    @mcp.tool()
    async def t32_read_variable(name: str) -> dict[str, Any]:
        """Read the value of a program variable/symbol by name (HLL)."""

        def _do(dbg) -> dict[str, Any]:
            var = dbg.variable.read_by_name(name)
            return {"name": var.name, "value": var.value}

        return await session.call(_do)

    @mcp.tool()
    async def t32_eval(expression: str) -> dict[str, Any]:
        """Evaluate a TRACE32 PRACTICE function expression (read-only).

        Examples: "Register(PC)", "sYmbol.RANGE(main)", "CLOCK.FREQUENCY()".
        """

        def _do(dbg) -> dict[str, Any]:
            return {"expression": expression, "value": dbg.fnc(expression)}

        return await session.call(_do)

    # -- run control ----------------------------------------------------------

    @mcp.tool()
    async def t32_go() -> dict[str, Any]:
        """Start/resume target execution (real-time go)."""

        def _do(dbg) -> dict[str, Any]:
            dbg.go()
            st = dbg.get_state()
            return {"action": "go", "state": st, "state_label": state_label(st)}

        return await session.call(_do)

    @mcp.tool()
    async def t32_break() -> dict[str, Any]:
        """Halt/stop target execution."""

        def _do(dbg) -> dict[str, Any]:
            dbg.break_()
            st = dbg.get_state()
            return {"action": "break", "state": st, "state_label": state_label(st)}

        return await session.call(_do)

    @mcp.tool()
    async def t32_step(over: bool = False) -> dict[str, Any]:
        """Single-step one instruction. Set `over=true` to step over calls."""

        def _do(dbg) -> dict[str, Any]:
            if over:
                dbg.step_over()
            else:
                dbg.step()
            st = dbg.get_state()
            return {"action": "step", "over": over, "state": st, "state_label": state_label(st)}

        return await session.call(_do)

    # -- breakpoints ----------------------------------------------------------

    @mcp.tool()
    async def t32_set_breakpoint(expression: str) -> dict[str, Any]:
        """Set a breakpoint. `expression` is passed to TRACE32 `Break.Set`,
        e.g. "main", "0x8000123", or "func /Write"."""

        def _do(dbg) -> dict[str, Any]:
            dbg.cmd(f"Break.Set {expression}")
            return {"set": expression}

        return await session.call(_do)

    @mcp.tool()
    async def t32_clear_breakpoint(expression: str) -> dict[str, Any]:
        """Delete a breakpoint via TRACE32 `Break.Delete <expression>`."""

        def _do(dbg) -> dict[str, Any]:
            dbg.cmd(f"Break.Delete {expression}")
            return {"cleared": expression}

        return await session.call(_do)

    @mcp.tool()
    async def t32_list_breakpoints() -> dict[str, Any]:
        """List all currently configured breakpoints."""

        def _do(dbg) -> dict[str, Any]:
            items = []
            for bp in dbg.breakpoint.list():
                if hasattr(bp, "to_dict"):
                    try:
                        items.append(bp.to_dict())
                        continue
                    except Exception:  # noqa: BLE001
                        pass
                items.append(str(bp))
            return {"breakpoints": items}

        return await session.call(_do)
