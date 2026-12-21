from __future__ import annotations

import json as _json
import logging
import signal
import sys

from fastmcp import FastMCP
from mcp.types import ToolAnnotations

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
from spectre_mcp.tools import suite as suite_tools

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


_DEFAULT_OUTPUT_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {"ok": {"type": "boolean"}},
    "required": ["ok"],
}


def _register(
    func,
    description: str,
    annotations: ToolAnnotations | None = None,
    output_schema: dict[str, object] | None = None,
):
    if annotations is None:
        annotations = _READ_ONLY
    if output_schema is None:
        output_schema = _DEFAULT_OUTPUT_SCHEMA
    return mcp.tool(description=description, annotations=annotations, output_schema=output_schema)(func)


_READ_ONLY = ToolAnnotations(
    read_only_hint=True,
    destructive_hint=False,
    idempotent_hint=True,
    open_world_hint=False,
)
_NOT_READ_ONLY = ToolAnnotations(read_only_hint=False)
_DESTRUCTIVE = ToolAnnotations(destructive_hint=True)
_DESTRUCTIVE_IDEMPOTENT = ToolAnnotations(destructive_hint=True, idempotent_hint=True)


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

# Spectre suite-backed tools (bridge to the suite FastAPI control plane).
_register(suite_tools.spectre_status, "Return the Spectre suite control-plane status, optionally for one agent.", annotations=_READ_ONLY)
_register(suite_tools.spectre_health, "Return the Spectre suite monitoring health; refreshes metrics and threshold checks as a side effect.", annotations=_NOT_READ_ONLY)
_register(suite_tools.spectre_actions_list, "List registered Spectre dispatch jobs, optionally filtered by group.", annotations=_READ_ONLY)
_register(suite_tools.spectre_action_show, "Show resolved details for one Spectre dispatch job.", annotations=_READ_ONLY)
_register(suite_tools.spectre_actions_verify, "Run the Spectre dispatch registry preflight check.", annotations=_READ_ONLY)
_register(suite_tools.spectre_runs, "List recent Spectre action runs, optionally for one job.", annotations=_READ_ONLY)
_register(suite_tools.spectre_workflows_list, "List Spectre workflow definitions.", annotations=_READ_ONLY)
_register(suite_tools.spectre_workflow_history, "List Spectre workflow run history, optionally for one workflow.", annotations=_READ_ONLY)
_register(suite_tools.spectre_events, "List recent Spectre events, optionally by event type.", annotations=_READ_ONLY)
_register(suite_tools.spectre_reports_list, "List Spectre reports, optionally by report type.", annotations=_READ_ONLY)
_register(suite_tools.spectre_report_get, "Get one Spectre report by id.", annotations=_READ_ONLY)
_register(suite_tools.spectre_security_summary, "Return the Spectre security summary.", annotations=_READ_ONLY)
_register(suite_tools.spectre_config_show, "Show the Spectre suite configuration (secrets redacted).", annotations=_READ_ONLY)
_register(suite_tools.spectre_config_get, "Get one Spectre configuration key for a profile (secrets redacted).", annotations=_READ_ONLY)
_register(suite_tools.spectre_schedule_list, "List Spectre scheduled workflows.", annotations=_READ_ONLY)
_register(suite_tools.spectre_version, "Return Spectre suite version and API surface info.", annotations=_READ_ONLY)
_register(suite_tools.spectre_action_run, "Run one Spectre dispatch job; confirm=true executes, otherwise returns a preview.", annotations=_NOT_READ_ONLY)
_register(suite_tools.spectre_workflow_run, "Run a Spectre workflow; confirm=true executes, otherwise returns a preview.", annotations=_NOT_READ_ONLY)
_register(suite_tools.spectre_config_set, "Set one Spectre configuration value for a profile; confirm=true executes, otherwise returns a preview.", annotations=_NOT_READ_ONLY)
_register(suite_tools.spectre_schedule_add, "Add a Spectre scheduled workflow; confirm=true executes, otherwise returns a preview.", annotations=_NOT_READ_ONLY)
_register(suite_tools.spectre_schedule_remove, "Remove a Spectre scheduled workflow; confirm=true executes, otherwise returns a preview.", annotations=_NOT_READ_ONLY)



def main() -> None:
    from spectre_mcp.license import check as check_license

    check_license()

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
