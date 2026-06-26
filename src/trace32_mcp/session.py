"""Connection management for the TRACE32 remote API (PyRCL).

PyRCL is a synchronous, blocking library and a single PowerView connection is
not safe to use from multiple threads at once. This module wraps it in a lazy
singleton guarded by a lock, and offers an async ``call`` helper that runs the
blocking work in a worker thread so it never blocks the MCP event loop.
"""

from __future__ import annotations

import threading
from typing import Any, Callable

import anyio
import lauterbach.trace32.rcl as rcl

from .config import Settings

# Best-effort labels for the integer returned by Debugger.get_state().
# Values follow the classic TRACE32 remote API (T32_GetState).
STATE_LABELS = {
    0: "down",       # System down / no debug session
    1: "halted",     # System halted (no clock)
    2: "running",    # target executing
    3: "stopped",    # target stopped in debug mode (e.g. at a breakpoint)
}


class T32ConnectionError(RuntimeError):
    """Raised when PowerView cannot be reached, with a remediation hint."""


def state_label(state: int) -> str:
    return STATE_LABELS.get(state, f"unknown({state})")


class T32Session:
    """Lazily-connected, lock-guarded wrapper around a PyRCL Debugger."""

    def __init__(self, settings: Settings):
        self._settings = settings
        self._dbg: Any = None
        self._lock = threading.Lock()

    @property
    def settings(self) -> Settings:
        return self._settings

    # -- connection lifecycle -------------------------------------------------

    def _connect(self) -> Any:
        s = self._settings
        try:
            return rcl.connect(
                node=s.node,
                port=s.port,
                protocol=s.protocol,
                packlen=s.packlen,
                timeout=s.timeout,
            )
        except rcl.ApiConnectionError as exc:
            raise T32ConnectionError(
                f"Could not connect to TRACE32 PowerView at {s.node}:{s.port} "
                f"({s.protocol}). Check that PowerView is running and that RCL is "
                f"enabled in config.t32 (RCL=NETTCP, PORT={s.port}). Original error: {exc}"
            ) from exc

    def _ensure(self) -> Any:
        if self._dbg is None:
            self._dbg = self._connect()
        return self._dbg

    def _drop(self) -> None:
        if self._dbg is not None:
            try:
                self._dbg.disconnect()
            except Exception:  # noqa: BLE001 - best effort cleanup
                pass
            self._dbg = None

    # -- execution ------------------------------------------------------------

    def _call_sync(self, fn: Callable[[Any], Any]) -> Any:
        with self._lock:
            dbg = self._ensure()
            try:
                return fn(dbg)
            except rcl.ApiConnectionError:
                # Connection went stale; reconnect once and retry.
                self._drop()
                dbg = self._ensure()
                return fn(dbg)

    async def call(self, fn: Callable[[Any], Any]) -> Any:
        """Run ``fn(dbg)`` in a worker thread, serialized by the session lock."""
        return await anyio.to_thread.run_sync(self._call_sync, fn)

    def close(self) -> None:
        with self._lock:
            self._drop()
