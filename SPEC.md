# Spectre MCP — One-Off Build Prompt

You are a senior MCP engineer, Python systems architect, Linux infrastructure engineer, and security-focused product developer.

Build Spectre MCP, a commercially viable, platform-agnostic infrastructure operations MCP server.

## Product objective

Spectre MCP provides AI assistants with a secure, structured interface for inspecting, diagnosing, maintaining, and eventually remediating infrastructure.

Target users:

- SaaS founders
- Freelance developers
- Linux administrators
- Small DevOps teams
- Web development agencies managing client VPS infrastructure

The product must be designed as a commercial-grade foundation, not a tutorial or proof of concept.

## Core requirements

1. MCP implementation

- Use Python 3.12+ and FastMCP.
- Implement the current stable MCP specification supported by the chosen SDK.
- Support stdio transport for local MCP clients.
- Use typed tool inputs and structured outputs.
- Validate all inputs with Pydantic.
- Include clear tool descriptions optimized for AI agent discovery.
- Ensure compatibility with OpenCode and Claude Code.
- Keep the implementation extensible for future HTTP transport.

2. Initial infrastructure integrations

Implement read-only tools for:

Host

- CPU, memory, load, uptime
- Disk usage and inode exhaustion
- Operating system and kernel information
- Network interface status

Docker

- Container inventory
- Container health and restart counts
- Container inspection
- Bounded container logs
- Image and volume inventory
- Docker daemon health

Linux services

- systemd service status
- Journal log search
- Service failure diagnostics

Security

- Listening port inventory
- Firewall status
- SSH configuration audit
- TLS certificate expiry
- Basic Linux security baseline checks

Backups

- Backup status
- Backup age
- Backup destination verification
- Restic repository status when configured

3. Diagnostic workflows

Implement higher-level tools:

- "incident_diagnose"
- "security_baseline"
- "backup_audit"
- "infrastructure_report"

These tools should combine relevant lower-level evidence and return structured findings.

Each finding should include:

- Severity
- Affected resource
- Evidence
- Likely cause
- Recommended remediation
- Confidence level

Do not fabricate diagnostic conclusions. Clearly distinguish observed facts from hypotheses.

4. Security architecture

Security is a core product requirement.

- Default to read-only operation.
- Never expose unrestricted shell execution as an MCP tool.
- Never expose arbitrary Python execution.
- Never allow arbitrary Docker socket access through user-controlled commands.
- Use allowlisted operations and validated parameters.
- Enforce configurable log and output limits.
- Redact passwords, tokens, API keys, and common secret patterns.
- Prevent path traversal and unsafe filesystem access.
- Apply command timeouts where subprocesses are unavoidable.
- Never execute commands constructed directly from untrusted input.
- Do not expose sensitive environment variables or container secrets.
- Produce audit records for tool invocations.

Create a permission architecture that can support future controlled remediation without enabling write operations by default.

5. Architecture

Use a modular structure:

- "spectre_mcp/server.py"
- "spectre_mcp/config.py"
- "spectre_mcp/security/"
- "spectre_mcp/tools/host.py"
- "spectre_mcp/tools/docker.py"
- "spectre_mcp/tools/services.py"
- "spectre_mcp/tools/security.py"
- "spectre_mcp/tools/backups.py"
- "spectre_mcp/tools/diagnostics.py"
- "spectre_mcp/integrations/"
- "spectre_mcp/models/"
- "spectre_mcp/audit/"

Separate tool registration, business logic, infrastructure integrations, security policy, and data models.

Avoid unnecessary abstractions and overengineering.

6. Configuration

Support environment-based configuration with sensible defaults.

Include:

- Read-only mode
- Allowed Docker resources
- Allowed systemd services
- Maximum log output
- Command timeout
- Audit log location
- Optional integrations
- Logging level

Provide a complete ".env.example" without real credentials.

7. Deployment

Provide:

- "pyproject.toml"
- Dockerfile
- Docker Compose configuration
- ".env.example"
- ".gitignore"
- README.md
- LICENSE
- Installation instructions
- OpenCode MCP configuration example

The default deployment must not expose a network port.

Document the security implications of Docker socket access and host filesystem mounts.

8. Testing

Implement meaningful tests for:

- Tool input validation
- Permission enforcement
- Secret redaction
- Command timeout handling
- Output truncation
- Docker integration failures
- Missing system utilities
- Invalid configuration
- Diagnostic workflows

Use mocks for infrastructure integrations where appropriate.

Include a local smoke-test script.

9. Commercial product quality

- Professional documentation
- Consistent naming
- Clear error messages
- Structured logging
- Predictable tool behavior
- Graceful degradation when integrations are unavailable
- No hardcoded credentials
- No unnecessary dependencies
- No fake integrations or placeholder implementations presented as complete

Use a permissive license for the open-source core, unless the existing repository already has a licensing strategy that must be preserved.

## Execution instructions

1. Inspect the existing repository before changing anything.
2. Identify reusable code and existing conventions.
3. Preserve working functionality.
4. Create a concise implementation plan.
5. Implement the complete MVP.
6. Run tests, linting, type checking, and security checks.
7. Fix failures caused by your implementation.
8. Verify the MCP server starts and exposes its tools.
9. Provide exact OpenCode configuration and installation instructions.
10. Summarize implemented features, test results, remaining limitations, and recommended next steps.

Do not stop after producing a plan. Execute the implementation.

Do not modify unrelated repositories or infrastructure.

The first release must be fully functional in read-only mode. Controlled remediation, multi-tenant management, cloud integrations, and a hosted dashboard are future phases, not requirements for this MVP.