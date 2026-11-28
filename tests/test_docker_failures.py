from unittest.mock import patch

from spectre_mcp.tools.docker import docker_containers, docker_daemon_health, docker_images


def test_daemon_health_unavailable():
    with patch("spectre_mcp.integrations.docker_client._client", side_effect=RuntimeError("no docker")):
        dh = docker_daemon_health()
        assert dh.available is False
        assert dh.error is not None


def test_containers_graceful_when_unavailable():
    with patch("spectre_mcp.tools.docker.docker_available", return_value=False):
        assert docker_containers() == []


def test_images_graceful_when_unavailable():
    with patch("spectre_mcp.tools.docker.docker_available", return_value=False):
        assert docker_images() == []