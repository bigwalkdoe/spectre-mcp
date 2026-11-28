from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field

from spectre_mcp.audit.logger import audit_wrap
from spectre_mcp.config import settings
from spectre_mcp.integrations.security import (
    firewall_status as _firewall_status,
)
from spectre_mcp.integrations.security import (
    listening_ports as _listening_ports,
)
from spectre_mcp.integrations.security import (
    ssh_config_audit as _ssh_config_audit,
)
from spectre_mcp.integrations.security import (
    tls_cert_expiry as _tls_cert_expiry,
)
from spectre_mcp.models.security import (
    FirewallStatus,
    ListeningPort,
    SecurityBaselineReport,
    SshConfigAudit,
    TlsCertInfo,
)


@audit_wrap("listening_ports")
def listening_ports() -> list[ListeningPort]:
    return _listening_ports()


@audit_wrap("firewall_status")
def firewall_status() -> FirewallStatus:
    return _firewall_status()


@audit_wrap("ssh_config_audit")
def ssh_config_audit() -> SshConfigAudit:
    return _ssh_config_audit()


@audit_wrap("tls_cert_expiry")
def tls_cert_expiry(host: Annotated[str | None, Field(default=None, max_length=253)] = None, port: Annotated[int, Field(ge=1, le=65535)] = 443, path: Annotated[str | None, Field(default=None, max_length=4096)] = None) -> TlsCertInfo:
    # If no args, check configured cert paths
    if host is None and path is None and settings.tls_cert_paths:
        path = settings.tls_cert_paths[0]
    return _tls_cert_expiry(host=host, port=port, path=path)


@audit_wrap("security_baseline")
def security_baseline() -> SecurityBaselineReport:
    checks: list[dict[str, Any]] = []
    findings: list[str] = []
    recommendations: list[str] = []
    score = 100

    # SSH audit
    ssh = _ssh_config_audit()
    checks.append({"check": "ssh_root_login", "result": ssh.permit_root_login})
    if ssh.permit_root_login and ssh.permit_root_login.lower() not in ("no", "prohibit-password"):
        findings.append("SSH root login permitted")
        recommendations.append("Set PermitRootLogin no or prohibit-password")
        score -= 15
    checks.append({"check": "ssh_password_auth", "result": ssh.password_authentication})
    if ssh.password_authentication and ssh.password_authentication.lower() == "yes":
        findings.append("SSH password authentication enabled")
        recommendations.append("Disable password authentication in favor of keys")
        score -= 10
    if ssh.port is None or ssh.port == 22:
        findings.append("SSH on default port")
        recommendations.append("Consider moving SSH to a non-default port")
        score -= 5

    # Firewall
    fw = _firewall_status()
    checks.append({"check": "firewall_active", "result": fw.active})
    if not fw.active:
        findings.append("Firewall not active")
        recommendations.append("Enable and configure host firewall")
        score -= 20

    # Listening ports
    ports = _listening_ports()
    checks.append({"check": "listening_ports_count", "result": len(ports)})
    if any(p.port in (23, 21, 3306, 5432) and p.address in ("0.0.0.0", "::") for p in ports):
        findings.append("Sensitive service exposed on all interfaces")
        recommendations.append("Restrict database/legacy services to localhost or firewall")
        score -= 15

    # TLS configured certs
    for cpath in settings.tls_cert_paths:
        info = _tls_cert_expiry(path=cpath)
        checks.append({"check": f"tls_cert:{cpath}", "result": info.days_remaining})
        if info.expired:
            findings.append(f"TLS certificate expired: {cpath}")
            recommendations.append(f"Renew certificate {cpath}")
            score -= 25
        elif info.days_remaining is not None and info.days_remaining < 30:
            findings.append(f"TLS certificate expiring soon: {cpath}")
            recommendations.append(f"Renew certificate {cpath}")
            score -= 10

    score = max(0, score)
    return SecurityBaselineReport(score=score, checks=checks, findings=findings, recommendations=recommendations)
