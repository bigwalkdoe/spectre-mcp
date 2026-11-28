from __future__ import annotations

from typing import Annotated

from pydantic import Field

from spectre_mcp.audit.logger import audit_wrap
from spectre_mcp.integrations.docker_client import (
    container_health,
    container_logs,
    container_summary,
    daemon_health,
    docker_available,
    list_containers,
    list_images,
    list_volumes,
)
from spectre_mcp.integrations.docker_client import (
    inspect_container as container_inspect,
)
from spectre_mcp.models.docker import (
    ContainerHealth,
    ContainerInspect,
    ContainerSummary,
    DockerDaemonHealth,
    ImageInfo,
    VolumeInfo,
)


@audit_wrap("docker_daemon_health")
def docker_daemon_health() -> DockerDaemonHealth:
    return daemon_health()


@audit_wrap("docker_containers")
def docker_containers(all_containers: bool = True) -> list[ContainerSummary]:
    if not docker_available():
        return []
    return [container_summary(c) for c in list_containers(all_containers=all_containers)]


@audit_wrap("docker_container_health")
def docker_container_health(identifier: Annotated[str, Field(min_length=1, max_length=128)]) -> ContainerHealth:
    return container_health(identifier)


@audit_wrap("docker_container_inspect")
def docker_container_inspect(identifier: Annotated[str, Field(min_length=1, max_length=128)]) -> ContainerInspect:
    return container_inspect(identifier)


@audit_wrap("docker_container_logs")
def docker_container_logs(identifier: Annotated[str, Field(min_length=1, max_length=128)], tail: Annotated[int, Field(ge=1, le=1000)] = 100) -> str:
    tail = max(1, min(tail, 1000))
    return container_logs(identifier, tail=tail)


@audit_wrap("docker_images")
def docker_images() -> list[ImageInfo]:
    if not docker_available():
        return []
    return list_images()


@audit_wrap("docker_volumes")
def docker_volumes() -> list[VolumeInfo]:
    if not docker_available():
        return []
    return list_volumes()
