from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class ContainerSummary(BaseModel):
    id: str
    name: str
    image: str
    status: str
    state: str
    created: datetime | None = None
    restart_count: int = 0
    health: str | None = None


class ContainerHealth(BaseModel):
    id: str
    name: str
    state: str
    status: str
    running: bool
    paused: bool
    restarting: bool
    oom_killed: bool
    dead: bool
    pid: int | None = None
    exit_code: int | None = None
    error: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    restart_count: int = 0
    health_status: str | None = None
    health_log: list[str] = []


class ContainerInspect(BaseModel):
    id: str
    name: str
    image: str
    created: str | None = None
    platform: str | None = None
    state: dict[str, Any] = {}
    config: dict[str, Any] = {}
    network_settings: dict[str, Any] = {}
    mounts: list[dict[str, Any]] = []
    env_redacted: list[str] = []


class ImageInfo(BaseModel):
    id: str
    tags: list[str] = []
    size_bytes: int
    created: str | None = None


class VolumeInfo(BaseModel):
    name: str
    driver: str
    mountpoint: str | None = None
    scope: str | None = None


class DockerDaemonHealth(BaseModel):
    available: bool
    server_version: str | None = None
    containers_running: int = 0
    containers_paused: int = 0
    containers_stopped: int = 0
    images: int = 0
    error: str | None = None
    warnings: list[str] = []