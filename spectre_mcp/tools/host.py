from __future__ import annotations

import os
import platform
import time

import psutil

from spectre_mcp.audit.logger import audit_wrap
from spectre_mcp.models.host import CpuMemoryInfo, DiskUsage, NetworkInterface, OsInfo


@audit_wrap("host_cpu_memory")
def host_cpu_memory() -> CpuMemoryInfo:
    load1, load5, load15 = (psutil.getloadavg() if hasattr(psutil, "getloadavg") else (None, None, None))
    vm = psutil.virtual_memory()
    sm = psutil.swap_memory()
    boot = psutil.boot_time()
    return CpuMemoryInfo(
        cpu_percent=psutil.cpu_percent(interval=0.1),
        load_average_1m=load1,
        load_average_5m=load5,
        load_average_15m=load15,
        memory_total_bytes=vm.total,
        memory_used_bytes=vm.used,
        memory_available_bytes=vm.available,
        memory_percent=vm.percent,
        swap_total_bytes=sm.total,
        swap_used_bytes=sm.used,
        swap_percent=sm.percent,
        cpu_count=psutil.cpu_count(logical=True) or 1,
        uptime_seconds=time.time() - boot,
    )


@audit_wrap("host_disk_usage")
def host_disk_usage() -> list[DiskUsage]:
    out: list[DiskUsage] = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            continue
        inodes_total = inodes_used = inodes_free = inodes_percent = None
        # Try inode stats via os.statvfs
        try:
            st = os.statvfs(part.mountpoint) if False else __import__("os").statvfs(part.mountpoint)
            inodes_total = st.f_files
            inodes_free = st.f_ffree
            inodes_used = inodes_total - inodes_free
            if inodes_total:
                inodes_percent = round((inodes_used / inodes_total) * 100, 2)
        except Exception:
            pass
        out.append(DiskUsage(
            mountpoint=part.mountpoint,
            device=part.device,
            fstype=part.fstype,
            total_bytes=usage.total,
            used_bytes=usage.used,
            free_bytes=usage.free,
            percent=usage.percent,
            inodes_total=inodes_total,
            inodes_used=inodes_used,
            inodes_free=inodes_free,
            inodes_percent=inodes_percent,
        ))
    return out


@audit_wrap("host_os_info")
def host_os_info() -> OsInfo:
    import os as _os
    uname = _os.uname() if hasattr(_os, "uname") else None
    distro = None
    try:
        with open("/etc/os-release") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    distro = line.split("=", 1)[1].strip().strip('"')
    except FileNotFoundError:
        pass
    return OsInfo(
        system=platform.system(),
        node=platform.node(),
        release=platform.release(),
        version=platform.version(),
        machine=platform.machine(),
        processor=platform.processor(),
        python_version=platform.python_version(),
        distro=distro,
        kernel=uname.release if uname else platform.release(),
    )


@audit_wrap("host_network_interfaces")
def host_network_interfaces() -> list[NetworkInterface]:
    out: list[NetworkInterface] = []
    stats = psutil.net_if_stats()
    addrs = psutil.net_if_addrs()
    for name, st in stats.items():
        addr_list = []
        for a in addrs.get(name, []):
            addr_list.append(str(a.address))
        out.append(NetworkInterface(
            name=name,
            is_up=bool(st.isup),
            speed_mbps=st.speed if st.speed else None,
            addresses=addr_list,
            mtu=st.mtu,
        ))
    return out
