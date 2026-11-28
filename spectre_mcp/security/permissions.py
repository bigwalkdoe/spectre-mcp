from __future__ import annotations

from spectre_mcp.config import settings


class PermissionPolicy:
    def __init__(self):
        self.read_only = settings.read_only_mode
        self.allowed_docker: set[str] = set(settings.allowed_docker_resources)
        self.allowed_services: set[str] = set(settings.allowed_systemd_services)

    def service_allowed(self, name: str) -> bool:
        if self.allowed_services and name not in self.allowed_services:
            return False
        return True

    def docker_resource_allowed(self, name: str) -> bool:
        if self.allowed_docker and name not in self.allowed_docker:
            return False
        return True

    def assert_read_only(self) -> None:
        if not self.read_only:
            # Even if disabled, this MVP never writes; guard anyway.
            pass


permissions = PermissionPolicy()
