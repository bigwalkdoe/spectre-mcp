---
name: spectre-mcp
description: Inspect and diagnose a Linux host through MCP - CPU/memory/disk, Docker containers and logs, systemd services and journal, security posture (ports, firewall, SSH, TLS, baseline), backups - and, when the Spectre suite control plane is configured and gated, run suite actions with preview-first confirmation. Use when asked about the health, logs, services, security or backups of this machine or its containers.
---

# spectre-mcp

Infrastructure operations MCP server: read-only diagnostics plus gated Spectre suite actions. One way in: a **stdio MCP server** (`spectre-mcp`), 47 tools total (26 read-only infrastructure, 21 suite).

## When to use it

- "Is the machine healthy?" - CPU, memory, load, disk, inodes, network.
- "What's wrong with this container / service?" - Docker inventory, bounded logs, systemd status, journal search.
- Security posture questions - listening ports, firewall, SSH config, TLS expiry, baseline.
- Backup status or an incident triage across host/Docker/service/security evidence.

Don't use it to change infrastructure: read-only by default, and suite act tools are gated.

## Quick start

```bash
git clone https://github.com/bigwalkdoe/spectre-mcp.git && cd spectre-mcp
python -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env
spectre-mcp        # stdio server; no network port
```

- Opt-in integrations: `SPECTRE_ALLOWED_DOCKER_RESOURCES`, `SPECTRE_ALLOWED_SYSTEMD_SERVICES` (comma-separated allowlists).
- Limits: `SPECTRE_MAX_LOG_OUTPUT_BYTES` (65536), `SPECTRE_COMMAND_TIMEOUT_SECONDS` (15).
- Audit: every invocation is logged to `SPECTRE_AUDIT_LOG_PATH` (default `~/.spectre/audit.log`).

## The optimal loop

1. **Start broad** - `infrastructure_report` for a consolidated snapshot, or `incident_diagnose` with a symptom when the user reports a problem.
2. **Narrow to the subsystem** - `host_*` for resources, `docker_*` for containers, `service_status`/`journal_search` for systemd.
3. **Read bounded evidence** - `docker_container_logs` with a small `tail`, `journal_search` with `service`/`query`/`since` instead of dumping everything.
4. **Specialize** - `security_baseline`, `backup_audit`, `tls_cert_expiry` when the question is security or backups.
5. **Suite actions only with preview** - call the `spectre_*` act tool with `confirm` unset (default false) to see the gates in effect, then confirm with the user before passing `confirm: true`.

## Rules of thumb

- Prefer the composite diagnostics (`incident_diagnose`, `infrastructure_report`) over many single calls.
- Keep `tail`/`lines` small (defaults 100, max 1000); raise only when the evidence demands it.
- Secrets are redacted in inspect/config output - do not try to work around that.
- Act tools need both `confirm=true` per call and env gates: `SPECTRE_MCP_ALLOW_MUTATIONS=1`, and `SPECTRE_MCP_ALLOW_SUDO=1` for sudo jobs when running as root. Otherwise the suite refuses with the right fallback.
- If suite tools return `{"ok": false, "status": "suite_unavailable"}`, the control plane is not configured - say so instead of retrying.

## Command map

| Goal | MCP tool |
|---|---|
| Host CPU/mem/load/uptime | `host_cpu_memory` |
| Disk + inodes | `host_disk_usage` |
| OS/kernel, network | `host_os_info`, `host_network_interfaces` |
| Docker health/inventory/logs | `docker_daemon_health`, `docker_containers`, `docker_container_health`, `docker_container_inspect`, `docker_container_logs`, `docker_images`, `docker_volumes` |
| systemd service | `service_status`, `journal_search`, `service_failure_diagnostics` |
| Security | `listening_ports`, `firewall_status`, `ssh_config_audit`, `tls_cert_expiry`, `security_baseline` |
| Backups | `backup_status`, `backup_age`, `backup_destination_verification`, `restic_status` |
| Composite diagnostics | `incident_diagnose`, `backup_audit`, `infrastructure_report` |
| Suite read | `spectre_status`, `spectre_health`, `spectre_actions_list`, `spectre_action_show`, `spectre_actions_verify`, `spectre_runs`, `spectre_workflows_list`, `spectre_workflow_history`, `spectre_events`, `spectre_reports_list`, `spectre_report_get`, `spectre_security_summary`, `spectre_config_show`, `spectre_config_get`, `spectre_schedule_list`, `spectre_version` |
| Suite act (gated) | `spectre_action_run`, `spectre_workflow_run`, `spectre_config_set`, `spectre_schedule_add`, `spectre_schedule_remove` |

## Troubleshooting

- **Suite tools return `suite_unavailable`** - start the suite API as your user, create an API key (`~/.config/spectre/spectre-api-key` or `SPECTRE_API_KEY`), and check `SPECTRE_API_URL` (default `http://127.0.0.1:8106`).
- **Act tool refuses to execute** - pass `confirm: true` *and* set `SPECTRE_MCP_ALLOW_MUTATIONS=1`; sudo jobs also need `SPECTRE_MCP_ALLOW_SUDO=1` and the server running as root.
- **Container metrics look like the container's** - without host `/proc` mounted, host metrics inside a container reflect the container.
- **Docker/systemd tool sees nothing** - the resource may not be in `SPECTRE_ALLOWED_DOCKER_RESOURCES` / `SPECTRE_ALLOWED_SYSTEMD_SERVICES`.
- **Integration unavailable** - some tools need system utilities and permissions on the host.

## For other agents

- **OpenCode**: local MCP entry with command `["spectre-mcp"]` and environment such as `SPECTRE_READ_ONLY_MODE=true`.
- **Generic stdio**: run `spectre-mcp` as the server command; configure integrations through `SPECTRE_*` env vars.
