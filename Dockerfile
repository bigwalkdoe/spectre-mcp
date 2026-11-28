FROM python:3.12-slim

WORKDIR /app

# System utilities used by read-only integrations
RUN apt-get update && apt-get install -y --no-install-recommends \
    iproute2 procps openssl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md LICENSE ./
COPY spectre_mcp ./spectre_mcp

RUN pip install --no-cache-dir .

# Default: stdio transport, no network port exposed
ENTRYPOINT ["spectre-mcp"]