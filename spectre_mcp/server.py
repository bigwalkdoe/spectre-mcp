from __future__ import annotations

import json as _json
import logging
import signal
import sys

from fastmcp import FastMCP

from spectre_mcp.config import settings
from spectre_mcp.tools import (
    backup_age,
    backup_audit,
    backup_destination_verification,
    backup_status,
    docker_container_health,
    docker_container_inspect,
    docker_container_logs,
    docker_containers,
    docker_daemon_health,
    docker_images,
    docker_volumes,
    firewall_status,
    host_cpu_memory,
    host_disk_usage,
    host_network_interfaces,
    host_os_info,
    incident_diagnose,
    infrastructure_report,
    journal_search,
    listening_ports,
    restic_status,
    security_baseline,
    service_failure_diagnostics,
    service_status,
    ssh_config_audit,
    tls_cert_expiry,
)

import json as _json

if settings.log_format == "json":
    class _JsonFormatter(logging.Formatter):
        def format(self, record):
            payload = {
                "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%SZ"),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
            }
            if record.exc_info:
                payload["exc_info"] = self.formatException(record.exc_info)
            return _json.dumps(payload)
    _handler = logging.StreamHandler()
    _handler.setFormatter(_JsonFormatter())
    logging.basicConfig(level=getattr(logging, settings.log_level, logging.INFO), handlers=[_handler])
else:
    logging.basicConfig(level=getattr(logging, settings.log_level, logging.INFO))

mcp = FastMCP(
    name="Spectre MCP",
    instructions="Read-only infrastructure operations and diagnostics MCP server.",
)


def _register(func, description: str):
    mcp.tool(description=description)(func)


_register(host_cpu_memory, "Return CPU, memory, load, and uptime information for the host.")
_register(host_disk_usage, "Return disk usage and inode information for mounted filesystems.")
_register(host_os_info, "Return operating system and kernel information.")
_register(host_network_interfaces, "Return network interface status and addresses.")

_register(docker_daemon_health, "Check Docker daemon health and container counts.")
_register(docker_containers, "List Docker containers with health and restart counts.")
_register(docker_container_health, "Inspect health and state of a specific container.")
_register(docker_container_inspect, "Inspect a container's configuration and runtime details (secrets redacted).")
_register(docker_container_logs, "Return bounded logs for a container.")
_register(docker_images, "List Docker images.")
_register(docker_volumes, "List Docker volumes.")

_register(service_status, "Return systemd service status.")
_register(journal_search, "Search systemd journal logs with optional filters.")
_register(service_failure_diagnostics, "Diagnose failures for a systemd service.")

_register(listening_ports, "List listening network ports and owning processes.")
_register(firewall_status, "Return firewall status and rules.")
_register(ssh_config_audit, "Audit SSH server configuration.")
_register(tls_cert_expiry, "Check TLS certificate expiry for a host or local file.")
_register(security_baseline, "Run basic Linux security baseline checks.")

_register(backup_status, "Return backup status for configured destinations.")
_register(backup_age, "Return backup age for configured destinations.")
_register(backup_destination_verification, "Verify a backup destination path.")
_register(restic_status, "Return Restic repository status when configured.")

_register(incident_diagnose, "Diagnose an incident using host, Docker, service, and security evidence.")
_register(backup_audit, "Audit backup posture and produce structured findings.")
_register(infrastructure_report, "Generate a consolidated infrastructure report.")


import signal
import sys

def main() -> None:
    if settings.restic_password_file:
        import os
        import stat

        p = settings.restic_password_file
        try:
            mode = os.stat(p).st_mode
            if mode & stat.S_IROTH or mode & stat.S_IWOTH or mode & stat.S_IXOTH:
                logging.warning("Restic password file %s is world-accessible; restrict permissions.", p)
        except FileNotFoundError:
            logging.warning("Restic password file %s not found.", p)

    def _handle_signal(signum, frame):
        logging.info("Received signal %s, shutting down.", signum)
        sys.exit(0)

    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)
    mcp.run(transport="stdio", show_banner=False)


if __name__ == "__main__":
    main()
