# Spectre MCP

Spectre MCP is a read-only infrastructure operations MCP server for AI assistants. It provides structured access to host metrics, Docker, systemd services, security posture, backups, and diagnostic workflows.

## Features

- Host CPU, memory, load, uptime, disk, inodes, OS/kernel, network interfaces
- Docker daemon health, container inventory/health/inspect/logs, images, volumes
- systemd service status, journal search, failure diagnostics
- Security: listening ports, firewall, SSH audit, TLS certificate expiry, baseline
- Backups: status, age, destination verification, Restic status
- Diagnostics: incident diagnosis, backup audit, infrastructure report

## Security

- Read-only by default.
- No unrestricted shell or arbitrary Python execution.
- Allowlisted commands and validated parameters.
- Secret redaction, path traversal protection, timeouts, output truncation.
- Audit logging of tool invocations.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

Copy `.env.example` to `.env` and adjust.

## Run

```bash
spectre-mcp
```

The server uses stdio transport by default and exposes no network port.

## OpenCode configuration

Add to your OpenCode config:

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

## Docker

Build:

```bash
docker build -t spectre-mcp .
```

Run (stdio):

```bash
docker run -i --rm spectre-mcp
```

See `docker-compose.yml` for a default no-port deployment. Docker socket access is optional and has security implications; only enable with a read-only socket proxy or trusted environment.

## Testing

```bash
pytest
python scripts/smoke_test.py
```

## Limitations

- Read-only MVP; remediation is not implemented.
- Some integrations require system utilities and permissions.
- Host metrics inside containers reflect the container unless host proc is mounted.