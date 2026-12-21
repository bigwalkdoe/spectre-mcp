<div align="center">

# `spectre-mcp`

**Infrastructure operations MCP server, read-only diagnostics plus gated Spectre suite actions**

[![License: Proprietary](https://img.shields.io/badge/License-Proprietary-yellow.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](pyproject.toml)
[![Tests](https://img.shields.io/badge/tests-49%20passing-brightgreen.svg)](#testing)
[![MCP Compatible](https://img.shields.io/badge/MCP-compatible-8A2BE2.svg)](https://modelcontextprotocol.io)
[![Glama](https://img.shields.io/badge/Glama-listed-4B5563.svg)](https://glama.ai/mcp/servers/bigwalkdoe/spectre-mcp)

Spectre MCP gives models a secure, structured way to inspect and diagnose Linux hosts, Docker, systemd services, security posture, and backups, and, when the Spectre suite control plane is configured and explicitly enabled, to run gated suite actions with preview-first confirmation.

</div>

MCP Registry: `mcp-name: io.github.bigwalkdoe/spectre-mcp`

---

## Table of contents

- [Features](#features)
- [Tools](#tools)
- [Spectre suite integration](#spectre-suite-integration)
- [Security model](#security-model)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the server](#running-the-server)
- [OpenCode configuration](#opencode-configuration)
- [Docker deployment](#docker-deployment)
- [Testing](#testing)
- [Project structure](#project-structure)
- [Limitations](#limitations)
- [Contributing](#contributing)
- [License](#license)

## Features

- **Host**: CPU, memory, load, uptime, disk usage, inode exhaustion, OS/kernel info, network interfaces
- **Docker**: daemon health, container inventory, health/restart counts, inspection, bounded logs, images, volumes
- **Services**: systemd status, journal search, failure diagnostics
- **Security**: listening ports, firewall status, SSH audit, TLS certificate expiry, baseline checks
- **Backups**: status, age, destination verification, Restic repository status
- **Diagnostics**: `incident_diagnose`, `security_baseline`, `backup_audit`, `infrastructure_report`
- **Spectre suite (gated)**: 16 read tools + 5 act tools bridged over the suite control-plane API, see [Spectre suite integration](#spectre-suite-integration)

## Tools

47 tools total: 26 read-only infrastructure tools and 21 Spectre suite tools. Arguments marked `?` are optional; `,` means the tool takes no arguments.

### Host

| Tool | Description | Key arguments |
|---|---|---|
| `host_cpu_memory` | CPU, memory, load, and uptime information |, |
| `host_disk_usage` | Disk usage and inode information for mounted filesystems |, |
| `host_os_info` | Operating system and kernel information |, |
| `host_network_interfaces` | Network interface status and addresses |, |

### Docker

| Tool | Description | Key arguments |
|---|---|---|
| `docker_daemon_health` | Docker daemon health and container counts |, |
| `docker_containers` | List containers with health and restart counts | `all_containers?` (default `true`) |
| `docker_container_health` | Health and state of a specific container | `identifier` |
| `docker_container_inspect` | Container configuration and runtime details (secrets redacted) | `identifier` |
| `docker_container_logs` | Bounded logs for a container | `identifier`, `tail?` (default `100`, max `1000`) |
| `docker_images` | List Docker images |, |
| `docker_volumes` | List Docker volumes |, |

### Services

| Tool | Description | Key arguments |
|---|---|---|
| `service_status` | systemd service status | `service_name` |
| `journal_search` | Search systemd journal logs with optional filters | `service?`, `query?`, `lines?` (default `100`, max `1000`), `since?` |
| `service_failure_diagnostics` | Diagnose failures for a systemd service | `service_name` |

### Security

| Tool | Description | Key arguments |
|---|---|---|
| `listening_ports` | Listening network ports and owning processes |, |
| `firewall_status` | Firewall status and rules |, |
| `ssh_config_audit` | Audit SSH server configuration |, |
| `tls_cert_expiry` | TLS certificate expiry for a host or local file | `host?`, `port?` (default `443`), `path?` |
| `security_baseline` | Basic Linux security baseline checks |, |

### Backups

| Tool | Description | Key arguments |
|---|---|---|
| `backup_status` | Backup status for configured destinations |, |
| `backup_age` | Backup age for configured destinations | `name?` |
| `backup_destination_verification` | Verify a backup destination path | `destination` |
| `restic_status` | Restic repository status when configured |, |

### Diagnostics

| Tool | Description | Key arguments |
|---|---|---|
| `incident_diagnose` | Diagnose an incident using host, Docker, service, and security evidence | `symptom?`, `service_name?`, `container?` |
| `backup_audit` | Audit backup posture and produce structured findings |, |
| `infrastructure_report` | Consolidated infrastructure report |, |

### Spectre suite (gated; requires suite API)

Read tools (read-only):

| Tool | Description | Key arguments |
|---|---|---|
| `spectre_status` | Suite control-plane status | `agent?` |
| `spectre_health` | Suite monitoring health (not read-only, refreshes metrics) |, |
| `spectre_actions_list` | Registered dispatch jobs | `group?`, `include_runs?` (default `true`) |
| `spectre_action_show` | Resolved details for one job | `job` |
| `spectre_actions_verify` | Dispatch registry preflight check |, |
| `spectre_runs` | Recent action runs | `limit?` (default `20`), `job?` |
| `spectre_workflows_list` | Workflow definitions |, |
| `spectre_workflow_history` | Workflow run history | `limit?` (default `20`), `workflow?` |
| `spectre_events` | Recent events | `event_type?`, `limit?` (default `20`) |
| `spectre_reports_list` | Reports | `report_type?`, `limit?` (default `20`) |
| `spectre_report_get` | One report by id | `report_id` |
| `spectre_security_summary` | Security summary |, |
| `spectre_config_show` | Suite configuration (secrets redacted) |, |
| `spectre_config_get` | One configuration key (secrets redacted) | `key`, `profile?` (default `default`) |
| `spectre_schedule_list` | Scheduled workflows |, |
| `spectre_version` | Suite version and API surface |, |

Act tools (env-gated, preview-first):

| Tool | Description | Key arguments |
|---|---|---|
| `spectre_action_run` | Run one dispatch job | `job`, `args?`, `confirm?` (default `false`), `timeout_seconds?` |
| `spectre_workflow_run` | Run a workflow | `name`, `confirm?` (default `false`) |
| `spectre_config_set` | Set one configuration value | `key`, `value`, `profile?` (default `default`), `confirm?` (default `false`) |
| `spectre_schedule_add` | Add a scheduled workflow | `name`, `schedule`, `workflow`, `confirm?` (default `false`) |
| `spectre_schedule_remove` | Remove a scheduled workflow | `name`, `confirm?` (default `false`) |

## Spectre suite integration

The suite tools bridge to the [spectre-suite](https://github.com/bigwalkdoe/spectre-suite) control-plane API (default `http://127.0.0.1:8106`, `X-API-Key` auth).

1. Start the suite API (as your user, not root) and create an API key (`~/.config/spectre/spectre-api-key` or `SPECTRE_API_KEY`).
2. Point `spectre-mcp` at it: `SPECTRE_API_URL` (default `http://127.0.0.1:8106`), `SPECTRE_API_KEY` or `SPECTRE_API_KEY_FILE`.
3. Act tools are **preview-first**: with `confirm=false` (default) they return the job/workflow metadata plus the gates in effect and execute nothing.
4. Execution requires both the per-call `confirm=true` **and** the environment gates:
   - `SPECTRE_MCP_ALLOW_MUTATIONS=1`, allows mutating actions (config set, schedule changes, non-sudo job runs).
   - `SPECTRE_MCP_ALLOW_SUDO=1`, allows root execution when the server itself runs as root; sudo jobs are otherwise refused with `run: sudo spectre run <job>`.

If the suite API is unreachable or unconfigured, the suite tools return a structured `{"ok": false, "status": "suite_unavailable", "reason": …}` result and the server still starts.

## Security model

- Read-only infrastructure tools by default, no write or remediation operations
- Suite act tools are opt-in: per-call `confirm=true` previews plus env gates (`SPECTRE_MCP_ALLOW_MUTATIONS`, `SPECTRE_MCP_ALLOW_SUDO`); sudo jobs are refused unless the server runs as root with the sudo gate enabled
- No unrestricted shell execution or arbitrary Python evaluation
- Allowlisted commands with validated, non-shell parameters
- Secret redaction (passwords, tokens, API keys, common patterns)
- Path traversal prevention and safe filesystem access
- Command timeouts and bounded output
- Audit logging of every tool invocation
- Permission architecture ready for future controlled remediation

## Installation

```bash
git clone https://github.com/bigwalkdoe/spectre-mcp.git
cd spectre-mcp
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Copy the example environment file and adjust:

```bash
cp .env.example .env
```

## Configuration

All settings are environment-based (prefix `SPECTRE_`):

| Variable | Default | Description |
|---|---|---|
| `SPECTRE_READ_ONLY_MODE` | `true` | Enforce read-only operation |
| `SPECTRE_ALLOWED_DOCKER_RESOURCES` | _(empty)_ | Comma-separated allowlist |
| `SPECTRE_ALLOWED_SYSTEMD_SERVICES` | _(empty)_ | Comma-separated allowlist |
| `SPECTRE_MAX_LOG_OUTPUT_BYTES` | `65536` | Output truncation limit |
| `SPECTRE_COMMAND_TIMEOUT_SECONDS` | `15` | Subprocess timeout |
| `SPECTRE_AUDIT_LOG_PATH` | `~/.spectre/audit.log` | Audit log location |
| `SPECTRE_LOG_LEVEL` | `INFO` | Logging level |
| `SPECTRE_LOG_FORMAT` | `text` | `text` or `json` |
| `SPECTRE_METRICS_ENABLED` | `false` | Enable Prometheus metrics HTTP server |
| `SPECTRE_METRICS_PORT` | `9090` | Metrics port |
| `SPECTRE_MAX_CONCURRENCY` | `8` | Max concurrent tool invocations |
| `SPECTRE_RESTIC_REPOSITORY` | _(empty)_ | Restic repository path |
| `SPECTRE_BACKUP_DIRECTORIES` | _(empty)_ | Comma-separated backup paths |
| `SPECTRE_TLS_CERT_PATHS` | _(empty)_ | Comma-separated certificate paths |
| `SPECTRE_API_URL` | `http://127.0.0.1:8106` | Spectre suite control-plane base URL |
| `SPECTRE_API_KEY` | _(empty)_ | Suite API key (`X-API-Key`) |
| `SPECTRE_API_KEY_FILE` | _(empty)_ | Path to a file containing the suite API key |
| `SPECTRE_API_CONNECT_TIMEOUT_SECONDS` | `5` | Connect timeout for suite API calls |
| `SPECTRE_MCP_ALLOW_MUTATIONS` | _(unset)_ | Set to `1` to allow mutating suite actions |
| `SPECTRE_MCP_ALLOW_SUDO` | _(unset)_ | Set to `1` to allow root execution when running as root |

## Running the server

```bash
spectre-mcp
```

The server uses **stdio transport** and exposes **no network port**. All 47 tools are listed by `tools/list`; the suite-backed tools require `SPECTRE_API_URL`/key configuration to return live data (otherwise they return a structured `suite_unavailable` result).

## OpenCode configuration

```json
{
  "mcp": {
    "spectre-mcp": {
      "type": "local",
      "command": ["spectre-mcp"],
      "environment": {
        "SPECTRE_READ_ONLY_MODE": "true"
      },
      "enabled": true
    }
  }
}
```

## Docker deployment

Build:

```bash
docker build -t spectre-mcp .
```

Run over stdio:

```bash
docker run -i --rm spectre-mcp
```

`docker-compose.yml` provides a default no-port deployment. Docker socket and host filesystem mounts are **not** enabled by default, document and enable them only in trusted environments.

## Production deployment

See [`docs/production.md`](docs/production.md) for environment reference, Docker, and Kubernetes manifests (`k8s/deployment.yaml`).

## Testing

```bash
pytest
python scripts/smoke_test.py
```

Lint and type check:

```bash
ruff check .
mypy spectre_mcp
```

## Project structure

```
spectre_mcp/
├── server.py
├── config.py
├── security/
├── tools/
├── integrations/
├── models/
└── audit/
```

## Limitations

- Read-only MVP; remediation is not implemented
- Some integrations require system utilities and permissions
- Host metrics inside containers reflect the container unless host `/proc` is mounted

## Contributing

Contributions are welcome. Please run tests, linting, and type checks before submitting a pull request.

## License

Proprietary. Copyright (c) 2026 bigwalkdoe. All rights reserved.
No use, copy, modify, distribute, or sublicense rights are granted except
under a commercial license agreement. Commercial licenses:
https://arcvanti-devtools.fly.dev/catalog/

## Commercial License

Evaluate locally. For supported/production use, get a commercial license at [Arcvanti Devtools](https://arcvanti-devtools.fly.dev/catalog/) — or get the [Bundle](https://arcvanti-devtools.fly.dev/catalog/) for all tools.

### Activate a license

```bash
export DEVTOOLS_LICENSE_KEY="your-license-key"
export DEVTOOLS_ENFORCE=1
spectre-mcp
```

License validation is opt-in. When `DEVTOOLS_ENFORCE=1`, `spectre-mcp` validates the key once at startup against the Arcvanti license server (`LICENSE_SERVER` overrides the default). When unset, no license check runs.

