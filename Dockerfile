FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

WORKDIR /app

# System utilities used by read-only integrations
RUN apt-get update && apt-get install -y --no-install-recommends \
    iproute2 procps openssl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Non-root runtime user
RUN groupadd --system spectre && useradd --system --gid spectre --home-dir /var/lib/spectre --create-home spectre

COPY pyproject.toml README.md LICENSE ./
COPY spectre_mcp ./spectre_mcp

RUN pip install --no-cache-dir .

# Writable locations for the runtime user
RUN mkdir -p /var/lib/spectre && chown -R spectre:spectre /var/lib/spectre /app

USER spectre

ENV SPECTRE_AUDIT_LOG_PATH=/var/lib/spectre/audit.log

# Liveness: ensure the module imports and config loads
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import spectre_mcp.config" || exit 1

# Default: stdio transport, no network port exposed
ENTRYPOINT ["spectre-mcp"]