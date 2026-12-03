# Changelog

## [0.2.3] - 2026-12-03

### Added
- MCP Registry metadata (`server.json`) and `mcp-name` ownership marker in README for registry publishing.

## [0.2.0] - 2026-11-29

### Added
- Prometheus metrics endpoint (`SPECTRE_METRICS_ENABLED`)
- Concurrency guard for tool invocations (`SPECTRE_MAX_CONCURRENCY`)
- Structured JSON logging (`SPECTRE_LOG_FORMAT=json`)
- Request IDs in audit log
- Production deployment documentation
- CI workflow (ruff, mypy, pytest, Docker build)

### Changed
- Docker image runs as non-root with read-only rootfs and dropped capabilities
- Graceful SIGTERM/SIGINT handling
- Audit log path defaults to `~/.spectre/audit.log`

### Security
- Restic password file world-accessible warning
- No-new-privileges security option in compose