"""Exercise the external-tool boundary with the current Python interpreter."""
import asyncio
import os
from pathlib import Path
import sys

import pytest

from android4x3 import _undertale_process as runner
from android4x3 import gamemaker
from android4x3.errors import PatchError


def test_undertale_script_keeps_utf8_tails_and_disconnects_stdin(tmp_path, monkeypatch):
    # Python treats the CLI's first argument ("load") as a script filename.
    # Run the real interpreter from this cwd to exercise the public API.
    script = tmp_path / "load"
    script.write_text(
        "import os, sys\n"
        "assert sys.stdin.buffer.read() == b''\n"
        "assert sys.argv[1:] == ['input APK', '--scripts', 'check.csx', '--output', 'output APK']\n"
        "for fd in (1, 2):\n"
        "    for i in range(12): os.write(fd, b'X' * 65536)\n"
        "    os.write(fd, '最後'.encode())\n"
        "raise SystemExit(7)\n", encoding="utf-8",
    )
    # Windows and POSIX both support sys.executable as a child process. Override
    # only its cwd, which normally contains the user's tool distribution.
    original = runner.run_command

    async def from_fixture(command, cwd):
        assert cwd == Path(sys.executable).parent
        return await original(command, tmp_path)

    monkeypatch.setattr(runner, "run_command", from_fixture)
    result = gamemaker.run_undertale_script(Path(sys.executable), Path("input APK"),
                                            Path("check.csx"), Path("output APK"))
    assert result.returncode == 7
    for stream in (result.stdout, result.stderr):
        assert len(stream.encode()) == runner.TAIL_BYTES
        assert stream.endswith("最後")


def test_undertale_timeout_reports_script_deadline(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "SCRIPT_TIMEOUT", 0.35)
    marker = tmp_path / "late output"
    child = "import time, pathlib, sys; time.sleep(2); pathlib.Path(sys.argv[1]).touch()"
    with pytest.raises(PatchError, match="script limit"):
        asyncio.run(runner.run_command([sys.executable, "-c", child, str(marker)], tmp_path))
    assert not marker.exists()


@pytest.mark.skipif(os.name != "posix", reason="POSIX process-group cancellation")
def test_undertale_cancellation_reaps_child(tmp_path):
    pid_file = tmp_path / "pid"
    child = ("import os, sys, pathlib, time; "
             "pathlib.Path(sys.argv[1]).write_text(str(os.getpid())); time.sleep(60)")

    async def cancel():
        job = asyncio.create_task(runner.run_command([sys.executable, "-c", child, str(pid_file)], tmp_path))
        async with asyncio.timeout(5):
            while not pid_file.exists() or not pid_file.read_text():
                await asyncio.sleep(0.02)
            job.cancel()
            with pytest.raises(asyncio.CancelledError):
                await job

    asyncio.run(cancel())
    with pytest.raises(ProcessLookupError):
        os.kill(int(pid_file.read_text()), 0)


@pytest.mark.skipif(os.name != "posix", reason="POSIX process-group cancellation")
def test_undertale_timeout_also_bounds_inherited_open_pipes(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "SCRIPT_TIMEOUT", 0.4)
    # The immediate process exits successfully. Its helper inherits stdout and
    # stderr, so EOF alone would leave the patch waiting for the helper.
    child = (
        "import subprocess, sys; "
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])"
    )
    with pytest.raises(PatchError, match="script limit"):
        asyncio.run(runner.run_command([sys.executable, "-c", child], tmp_path))
