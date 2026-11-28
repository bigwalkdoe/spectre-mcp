from __future__ import annotations

from pydantic import BaseModel


class CpuMemoryInfo(BaseModel):
    cpu_percent: float
    load_average_1m: float | None = None
    load_average_5m: float | None = None
    load_average_15m: float | None = None
    memory_total_bytes: int
    memory_used_bytes: int
    memory_available_bytes: int
    memory_percent: float
    swap_total_bytes: int
    swap_used_bytes: int
    swap_percent: float
    cpu_count: int
    uptime_seconds: float


class DiskUsage(BaseModel):
    mountpoint: str
    device: str
    fstype: str
    total_bytes: int
    used_bytes: int
    free_bytes: int
    percent: float
    inodes_total: int | None = None
    inodes_used: int | None = None
    inodes_free: int | None = None
    inodes_percent: float | None = None


class OsInfo(BaseModel):
    system: str
    node: str
    release: str
    version: str
    machine: str
    processor: str
    python_version: str
    distro: str | None = None
    kernel: str | None = None


class NetworkInterface(BaseModel):
    name: str
    is_up: bool
    speed_mbps: int | None = None
    addresses: list[str] = []
    mtu: int | None = None