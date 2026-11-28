from __future__ import annotations

from typing import Any

try:
    import docker
    from docker.errors import DockerException, NotFound
except Exception:  # pragma: no cover
    docker = None
    DockerException = Exception
    NotFound = Exception

from spectre_mcp.config import settings
from spectre_mcp.models.docker import (
    ContainerHealth,
    ContainerInspect,
    ContainerSummary,
    DockerDaemonHealth,
    ImageInfo,
    VolumeInfo,
)
from spectre_mcp.security.permissions import permissions
from spectre_mcp.security.redactor import redact_object, redact_text


def _client():
    if docker is None:
        raise RuntimeError("docker SDK not installed")
    return docker.from_env()


def docker_available() -> bool:
    try:
        _client().ping()
        return True
    except Exception:
        return False


def daemon_health() -> DockerDaemonHealth:

    try:
        client = _client()
        info = client.info()
        containers = client.containers.list(all=True)
        running = sum(1 for c in containers if c.status == "running")
        paused = sum(1 for c in containers if c.status == "paused")
        stopped = sum(1 for c in containers if c.status in ("exited", "dead", "created"))
        return DockerDaemonHealth(
            available=True,
            server_version=info.get("ServerVersion"),
            containers_running=running,
            containers_paused=paused,
            containers_stopped=stopped,
            images=len(client.images.list()),
        )
    except Exception as e:
        return DockerDaemonHealth(available=False, error=str(e))


def _allowed(name: str) -> bool:
    return permissions.docker_resource_allowed(name)


def list_containers(all_containers: bool = True) -> list[Any]:
    client = _client()
    containers = client.containers.list(all=all_containers)
    out = []
    for c in containers:
        name = c.name
        if not _allowed(name) and not _allowed(c.id):
            # If allowlist configured, skip non-allowed
            if permissions.allowed_docker:
                continue
        out.append(c)
    return out


def container_summary(c) -> ContainerSummary:

    attrs = c.attrs or {}
    state = attrs.get("State", {}) or {}
    health = None
    health_state = state.get("Health")
    if isinstance(health_state, dict):
        health = health_state.get("Status")
    try:

        c.attrs.get("Created")
    except Exception:
        pass
    return ContainerSummary(
        id=c.id[:12],
        name=c.name,
        image=(c.image.tags[0] if getattr(c, "image", None) and c.image.tags else str(c.image.id)[:12] if getattr(c, "image", None) else "unknown"),
        status=c.status,
        state=state.get("Status", c.status),
        created=None,
        restart_count=int(state.get("RestartCount", 0) or 0) if isinstance(state, dict) else 0,
        health=health,
    )


def inspect_container(identifier: str) -> ContainerInspect:

    if not permissions.docker_resource_allowed(identifier):
        raise PermissionError(f"Docker resource not allowed: {identifier}")
    client = _client()
    c = client.containers.get(identifier)
    attrs = c.attrs or {}
    state = attrs.get("State", {}) or {}
    config = attrs.get("Config", {}) or {}
    env_list = config.get("Env") or []
    # Do not expose env values; show keys only and redact sensitive names' values.
    safe_env = []
    for e in env_list:
        if "=" in e:
            k, _ = e.split("=", 1)
            if any(s in k.lower() for s in ("password", "token", "secret", "api_key", "apikey", "access_key", "private")):
                safe_env.append(f"{k}=[REDACTED]")
            else:
                safe_env.append(f"{k}=[set]")
        else:
            safe_env.append(e)
    return ContainerInspect(
        id=c.id[:12],
        name=c.name,
        image=str(c.image.id)[:12] if getattr(c, "image", None) else "unknown",
        created=attrs.get("Created"),
        platform=attrs.get("Platform"),
        state=redact_object(state),
        config={
            "hostname": config.get("Hostname"),
            "user": config.get("User"),
            "cmd": config.get("Cmd"),
            "entrypoint": config.get("Entrypoint"),
            "working_dir": config.get("WorkingDir"),
            "labels": config.get("Labels", {}),
        },
        network_settings=redact_object(attrs.get("NetworkSettings", {}) or {}),
        mounts=attrs.get("Mounts", []) or [],
        env_redacted=safe_env,
    )


def container_health(identifier: str) -> ContainerHealth:

    if not permissions.docker_resource_allowed(identifier):
        raise PermissionError(f"Docker resource not allowed: {identifier}")
    client = _client()
    c = client.containers.get(identifier)
    attrs = c.attrs or {}
    state = attrs.get("State", {}) or {}
    health = state.get("Health") if isinstance(state, dict) else None
    health_status = health.get("Status") if isinstance(health, dict) else None
    health_log = []
    if isinstance(health, dict):
        for entry in (health.get("Log") or [])[-5:]:
            health_log.append(redact_text(str(entry.get("Output", "")).strip()))
    return ContainerHealth(
        id=c.id[:12],
        name=c.name,
        state=state.get("Status", c.status) if isinstance(state, dict) else c.status,
        status=c.status,
        running=bool(state.get("Running")) if isinstance(state, dict) else False,
        paused=bool(state.get("Paused")) if isinstance(state, dict) else False,
        restarting=bool(state.get("Restarting")) if isinstance(state, dict) else False,
        oom_killed=bool(state.get("OOMKilled")) if isinstance(state, dict) else False,
        dead=bool(state.get("Dead")) if isinstance(state, dict) else False,
        pid=state.get("Pid") if isinstance(state, dict) else None,
        exit_code=state.get("ExitCode") if isinstance(state, dict) else None,
        error=state.get("Error") if isinstance(state, dict) else None,
        started_at=state.get("StartedAt") if isinstance(state, dict) else None,
        finished_at=state.get("FinishedAt") if isinstance(state, dict) else None,
        restart_count=int(state.get("RestartCount", 0) or 0) if isinstance(state, dict) else 0,
        health_status=health_status,
        health_log=health_log,
    )


def container_logs(identifier: str, tail: int = 100) -> str:
    if not permissions.docker_resource_allowed(identifier):
        raise PermissionError(f"Docker resource not allowed: {identifier}")
    client = _client()
    c = client.containers.get(identifier)
    raw = c.logs(tail=tail, timestamps=True)
    if isinstance(raw, (bytes, bytearray)):
        text = raw.decode("utf-8", errors="replace")
    else:
        text = str(raw)
    if len(text.encode()) > settings.max_log_output_bytes:
        text = text.encode()[: settings.max_log_output_bytes].decode("utf-8", errors="replace")
    return redact_text(text)


def list_images() -> list[ImageInfo]:

    client = _client()
    out = []
    for img in client.images.list():
        out.append(ImageInfo(
            id=img.id.split(":")[-1][:12] if ":" in img.id else img.id[:12],
            tags=img.tags or [],
            size_bytes=img.attrs.get("Size", 0) if hasattr(img, "attrs") else 0,
            created=img.attrs.get("Created") if hasattr(img, "attrs") else None,
        ))
    return out


def list_volumes() -> list[VolumeInfo]:

    client = _client()
    vol_data = client.volumes.list()
    out = []
    for v in vol_data:
        attrs = v.attrs or {}
        out.append(VolumeInfo(
            name=v.name,
            driver=attrs.get("Driver", "local"),
            mountpoint=attrs.get("Mountpoint"),
            scope=attrs.get("Scope"),
        ))
    return out
