from unittest.mock import patch

from spectre_mcp.tools.services import service_status


def test_service_status_missing_systemctl():
    with patch("spectre_mcp.integrations.systemd.CommandRunner.run") as m:
        m.return_value.returncode = 127
        m.return_value.stdout = ""
        m.return_value.stderr = "systemctl: not found"
        m.return_value.timed_out = False
        m.return_value.truncated = False
        res = service_status("nginx")
        assert res.loaded is False or res.error is not None