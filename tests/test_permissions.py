from spectre_mcp.security.permissions import PermissionPolicy


def test_service_allowed_with_allowlist():
    p = PermissionPolicy()
    p.allowed_services = {"nginx"}
    assert p.service_allowed("nginx") is True
    assert p.service_allowed("sshd") is False


def test_service_allowed_empty_allows_all():
    p = PermissionPolicy()
    p.allowed_services = set()
    assert p.service_allowed("anything") is True


def test_docker_resource_allowed():
    p = PermissionPolicy()
    p.allowed_docker = {"web"}
    assert p.docker_resource_allowed("web") is True
    assert p.docker_resource_allowed("db") is False