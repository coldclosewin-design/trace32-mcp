from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from trace32_mcp.config import Settings


class FakeMCP:
    """Minimal stand-in for FastMCP that captures registered tool functions."""

    def __init__(self):
        self.tools = {}

    def tool(self, *args, **kwargs):
        def deco(fn):
            self.tools[fn.__name__] = fn
            return fn
        return deco


class FakeSession:
    """Runs the tool's blocking callable directly against a fake debugger."""

    def __init__(self, settings: Settings, dbg):
        self.settings = settings
        self._dbg = dbg

    async def call(self, fn):
        return fn(self._dbg)


def make_fake_dbg():
    dbg = MagicMock(name="dbg")
    dbg.get_state.return_value = 3
    dbg.fnc.return_value = "ARM Cortex-M4"
    dbg.fnc.software_build.return_value = 123456
    dbg.memory.read.return_value = b"\xde\xad\xbe\xef"
    dbg.register.read_by_name.return_value = SimpleNamespace(name="PC", value=0x8000100)
    dbg.register.read_all.return_value = [
        SimpleNamespace(name="PC", value=0x8000100),
        SimpleNamespace(name="SP", value=0x20001000),
    ]
    dbg.register.write_by_name.return_value = SimpleNamespace(name="R0", value=0x10)
    dbg.variable.read_by_name.return_value = SimpleNamespace(name="counter", value=42)
    dbg.breakpoint.list.return_value = [SimpleNamespace(to_dict=lambda: {"addr": 0x8000100})]
    dbg.get_message.return_value = SimpleNamespace(text="done", type=0)
    return dbg


@pytest.fixture
def fake_dbg():
    return make_fake_dbg()


@pytest.fixture
def fake_mcp():
    return FakeMCP()
