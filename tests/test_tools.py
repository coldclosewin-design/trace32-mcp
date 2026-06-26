import pytest

from trace32_mcp.config import Settings
from trace32_mcp.safety import GuardError
from trace32_mcp.tools import command as command_tool
from trace32_mcp.tools import debug as debug_tool
from trace32_mcp.tools import flash as flash_tool
from trace32_mcp.tools import script as script_tool
from trace32_mcp.tools import status as status_tool

from conftest import FakeSession


def _register(module, fake_mcp, settings, fake_dbg):
    session = FakeSession(settings, fake_dbg)
    module.register(fake_mcp, session)
    return fake_mcp.tools


# -- read tools (always available) -------------------------------------------

async def test_status(fake_mcp, fake_dbg):
    tools = _register(status_tool, fake_mcp, Settings(), fake_dbg)
    res = await tools["t32_status"]()
    assert res["connected"] is True
    assert res["state"] == 3
    assert res["state_label"] == "stopped"
    assert res["cpu"] == "ARM Cortex-M4"
    assert res["software_build"] == 123456


async def test_read_memory(fake_mcp, fake_dbg):
    tools = _register(debug_tool, fake_mcp, Settings(), fake_dbg)
    res = await tools["t32_read_memory"](address="0x20000000", length=4)
    assert res["hex"] == "deadbeef"
    assert res["length"] == 4


async def test_read_register_and_list(fake_mcp, fake_dbg):
    tools = _register(debug_tool, fake_mcp, Settings(), fake_dbg)
    res = await tools["t32_read_register"](name="PC")
    assert res["hex"] == "0x8000100"
    listed = await tools["t32_list_registers"]()
    assert listed["registers"]["SP"] == "0x20001000"


async def test_read_variable_and_eval(fake_mcp, fake_dbg):
    tools = _register(debug_tool, fake_mcp, Settings(), fake_dbg)
    var = await tools["t32_read_variable"](name="counter")
    assert var["value"] == 42
    ev = await tools["t32_eval"](expression="CPU()")
    assert ev["value"] == "ARM Cortex-M4"


async def test_run_control(fake_mcp, fake_dbg):
    tools = _register(debug_tool, fake_mcp, Settings(), fake_dbg)
    assert (await tools["t32_go"]())["action"] == "go"
    assert (await tools["t32_break"]())["action"] == "break"
    res = await tools["t32_step"](over=True)
    fake_dbg.step_over.assert_called_once()
    assert res["over"] is True


async def test_breakpoints(fake_mcp, fake_dbg):
    tools = _register(debug_tool, fake_mcp, Settings(), fake_dbg)
    await tools["t32_set_breakpoint"](expression="main")
    fake_dbg.cmd.assert_called_with("Break.Set main")
    listed = await tools["t32_list_breakpoints"]()
    assert listed["breakpoints"][0] == {"addr": 0x8000100}


# -- guarded write tools ------------------------------------------------------

async def test_write_memory_guard(fake_mcp, fake_dbg):
    tools = _register(debug_tool, fake_mcp, Settings(allow_write=False), fake_dbg)
    with pytest.raises(GuardError):
        await tools["t32_write_memory"](address="0x1000", data="0a1b")
    fake_dbg.memory.write.assert_not_called()


async def test_write_memory_allowed(fake_mcp, fake_dbg):
    tools = _register(debug_tool, fake_mcp, Settings(allow_write=True), fake_dbg)
    res = await tools["t32_write_memory"](address="0x1000", data="0a 1b")
    assert res["written"] == 2
    fake_dbg.memory.write.assert_called_once()


async def test_run_command_guard(fake_mcp, fake_dbg):
    tools = _register(command_tool, fake_mcp, Settings(allow_write=False), fake_dbg)
    with pytest.raises(GuardError):
        await tools["t32_run_command"](command="SYStem.Up")


async def test_run_command_allowed(fake_mcp, fake_dbg):
    tools = _register(command_tool, fake_mcp, Settings(allow_write=True), fake_dbg)
    res = await tools["t32_run_command"](command="SYStem.Up")
    assert res["message"] == "done"
    fake_dbg.cmd.assert_called_with("SYStem.Up")


async def test_run_script_guard_and_allowed(fake_mcp, fake_dbg):
    tools = _register(script_tool, fake_mcp, Settings(allow_write=False), fake_dbg)
    with pytest.raises(GuardError):
        await tools["t32_run_script"](path="init.cmm")

    fake_mcp2_tools = _register(script_tool, type(fake_mcp)(), Settings(allow_write=True), fake_dbg)
    res = await fake_mcp2_tools["t32_run_script"](path="init.cmm", args="0x0")
    assert res["script"] == "init.cmm 0x0"
    fake_dbg.cmm.assert_called_with("init.cmm 0x0", timeout=120.0)


# -- guarded flash tool -------------------------------------------------------

async def test_flash_guard_independent(fake_mcp, fake_dbg):
    # allow_write on but allow_flash off -> still blocked
    tools = _register(flash_tool, fake_mcp, Settings(allow_write=True, allow_flash=False), fake_dbg)
    with pytest.raises(GuardError):
        await tools["t32_flash"](script="flash.cmm")


async def test_flash_allowed(fake_mcp, fake_dbg):
    tools = _register(flash_tool, fake_mcp, Settings(allow_flash=True), fake_dbg)
    res = await tools["t32_flash"](script="flash.cmm")
    assert res["ok"] is True
    fake_dbg.cmm.assert_called_with("flash.cmm", timeout=600.0)
