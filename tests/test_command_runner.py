import subprocess
from unittest.mock import patch

import pytest

from spectre_mcp.models.common import CommandResult
from spectre_mcp.security.command_runner import CommandNotAllowed, CommandRunner


def test_disallowed_program():
    runner = CommandRunner()
    with pytest.raises(CommandNotAllowed):
        runner.run("rm", ["-rf", "/"])


def test_timeout_handling():
    runner = CommandRunner(timeout=1)
    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="sleep", timeout=1, output="partial", stderr="err")):
        # program must be allowlisted; use 'find' not actually run due to mock
        res = runner.run("find", ["/"])
        assert isinstance(res, CommandResult)
        assert res.timed_out is True


def test_truncation():
    runner = CommandRunner(max_output_bytes=5)
    big = "a" * 100
    with patch("subprocess.run") as m:
        m.return_value.returncode = 0
        m.return_value.stdout = big
        m.return_value.stderr = ""
        res = runner.run("find", ["/"])
        assert res.truncated is True
        assert len(res.stdout.encode()) <= 5


def test_missing_utility():
    runner = CommandRunner()
    with patch("subprocess.run", side_effect=FileNotFoundError()):
        res = runner.run("systemctl", ["status", "x"])
        assert res.returncode == 127
        assert "not found" in res.stderr


def test_unsafe_arg():
    runner = CommandRunner()
    with pytest.raises(CommandNotAllowed):
        runner.run("find", ["/tmp; rm -rf /"])
