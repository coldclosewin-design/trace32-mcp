"""FastMCP server exposing TRACE32 remote-API tools over stdio."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from .config import Settings
from .session import T32Session
from .tools import register_all


def build_server() -> FastMCP:
    settings = Settings.from_env()
    session = T32Session(settings)

    mcp = FastMCP("trace32")
    register_all(mcp, session)

    # Keep a reference so the session isn't garbage-collected.
    mcp._t32_session = session  # type: ignore[attr-defined]
    return mcp


mcp = build_server()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
