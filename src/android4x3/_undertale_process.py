"""Bound output and runtime of a single UndertaleModCli process."""
from __future__ import annotations

import asyncio
import contextlib
import os
from pathlib import Path
import signal
import subprocess

from .errors import PatchError

SCRIPT_TIMEOUT = 30 * 60
TAIL_BYTES = 8192


class _OutputTail(asyncio.SubprocessProtocol):
    def __init__(self):
        self.done = asyncio.get_running_loop().create_future()
        self.streams = {1: bytearray(), 2: bytearray()}

    def pipe_data_received(self, fd: int, data: bytes) -> None:
        tail = self.streams[fd]
        tail.extend(data[-TAIL_BYTES:])
        del tail[:-TAIL_BYTES]

    def connection_lost(self, exc: Exception | None) -> None:
        if exc is None:
            self.done.set_result(None)
        else:
            self.done.set_exception(exc)


async def run_command(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    loop = asyncio.get_running_loop()
    transport, output = await loop.subprocess_exec(
        _OutputTail, *command, cwd=cwd, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        start_new_session=os.name == "posix",
    )
    try:
        # connection_lost follows process exit and EOF on both output pipes.
        # Include the drain in the deadline in case an inherited pipe stays open.
        try:
            await asyncio.wait_for(asyncio.shield(output.done), SCRIPT_TIMEOUT)
        except TimeoutError as exc:
            raise PatchError(
                f"UndertaleModCli exceeded the {SCRIPT_TIMEOUT:g}-second script limit"
            ) from exc
        stdout, stderr = (output.streams[fd].decode("utf-8", "replace") for fd in (1, 2))
        return subprocess.CompletedProcess(command, transport.get_returncode(), stdout, stderr)
    finally:
        if not output.done.done() and os.name == "posix":
            with contextlib.suppress(ProcessLookupError):
                os.killpg(transport.get_pid(), signal.SIGKILL)
        # Close the readers even if a descendant still holds a write handle.
        # Closing the transport terminates the direct child on Windows too.
        transport.close()
        if not output.done.done():
            await asyncio.shield(output.done)
