# Production Deployment

## Environment variables

All settings are prefixed with `SPECTRE_`.

| Variable | Default | Description |
|---|---|---|
| `SPECTRE_READ_ONLY_MODE` | true | Restrict to read-only operations |
| `SPECTRE_LOG_LEVEL` | INFO | Logging level |
| `SPECTRE_LOG_FORMAT` | text | `text` or `json` |
| `SPECTRE_METRICS_ENABLED` | false | Enable Prometheus metrics HTTP server |
| `SPECTRE_METRICS_PORT` | 9090 | Metrics port |
| `SPECTRE_MAX_CONCURRENCY` | 8 | Max concurrent tool invocations |
| `SPECTRE_AUDIT_LOG_PATH` | ~/.spectre/audit.log | Audit log file path |
| `SPECTRE_COMMAND_TIMEOUT_SECONDS` | 15 | Command timeout |
| `SPECTRE_MAX_LOG_OUTPUT_BYTES` | 65536 | Max log output bytes |

## Docker

```
docker compose up -d
```

The container runs as non-root, read-only rootfs, with dropped capabilities.

## Kubernetes

Use the same image with stdio transport via an MCP gateway, or run `spectre-mcp` as a sidecar. Mount audit volume at `/var/lib/spectre`.