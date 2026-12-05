# Changelog

## [0.3.0] - 2026-12-05

### Added
- Suite bridge: `SuiteApiClient` (httpx, `X-API-Key` auth) and ported act policy (`spectre_mcp.security.suite_policy`) for the Spectre suite control plane.
- 21 suite-backed tools (`spectre_*`) mirroring the suite MCP surface: status, health, actions list/show/verify, runs, workflows list/history/run, events, reports list/get, security summary, config show/get/set, schedule list/add/remove, version, and action run — with env-gated mutations (`SPECTRE_MCP_ALLOW_MUTATIONS`), env-gated root (`SPECTRE_MCP_ALLOW_SUDO`), per-call `confirm` previews, and structured `suite_unavailable` errors.
- `glama.json` maintainer declaration for Glama listing.

### Changed
- All 47 tools now carry MCP annotations (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) and output schemas; `spectre_health` is intentionally not read-only (writes metric/maintenance rows).
- Configuration: new `SPECTRE_API_URL` (default `http://127.0.0.1:8106`), `SPECTRE_API_KEY`, `SPECTRE_API_KEY_FILE`, `SPECTRE_API_CONNECT_TIMEOUT_SECONDS`.
- Version bumped to 0.3.0; README documents the 47-tool surface and suite setup.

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