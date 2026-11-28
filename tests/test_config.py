import pytest
from pydantic import ValidationError

from spectre_mcp.config import Settings


def test_invalid_max_log_output():
    with pytest.raises(ValidationError):
        Settings(max_log_output_bytes=10)


def test_invalid_command_timeout():
    with pytest.raises(ValidationError):
        Settings(command_timeout_seconds=0)


def test_csv_parsing():
    s = Settings(allowed_systemd_services="nginx, sshd")
    assert "nginx" in s.allowed_systemd_services
    assert "sshd" in s.allowed_systemd_services