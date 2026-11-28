from __future__ import annotations

import re
import socket
import ssl
from datetime import UTC, datetime

from typing import Any

from spectre_mcp.models.security import FirewallStatus, ListeningPort, SshConfigAudit, TlsCertInfo
from spectre_mcp.security.command_runner import CommandRunner
from spectre_mcp.security.path_guard import safe_resolve


def listening_ports() -> list[ListeningPort]:
    runner = CommandRunner()
    res = runner.run("ss", ["-tulnp"])
    out: list[ListeningPort] = []
    for line in res.stdout.splitlines():
        parts = line.split()
        if not parts or parts[0] in ("Netid", "State"):
            continue
        # Netid State Recv-Q Send-Q Local Address:Port Peer Address:Port Process
        if len(parts) < 5:
            continue
        netid = parts[0]
        protocol = "tcp" if netid.startswith("tcp") else "udp" if netid.startswith("udp") else netid
        local = parts[4]
        # parse address:port
        if local.startswith("["):
            # ipv6
            idx = local.rfind("]:")
            addr = local[: idx + 1] if idx != -1 else local
            port_str = local[idx + 2:] if idx != -1 else ""
        else:
            if ":" in local:
                addr, port_str = local.rsplit(":", 1)
            else:
                addr, port_str = local, ""
        try:
            port = int(port_str)
        except ValueError:
            continue
        process = None
        pid = None
        if len(parts) > 5:
            proc_field = " ".join(parts[5:])
            m = re.search(r'users:\(\("([^"]+)",pid=(\d+)', proc_field)
            if m:
                process = m.group(1)
                pid = int(m.group(2))
        out.append(ListeningPort(protocol=protocol, address=addr, port=port, process=process, pid=pid))
    return out


def firewall_status() -> FirewallStatus:
    runner = CommandRunner()
    # Try ufw first
    res = runner.run("ufw", ["status", "verbose"])
    if res.returncode == 0:
        active = "active" in res.stdout.lower()
        rules = [line for line in res.stdout.splitlines() if line.strip() and not line.lower().startswith("status")]
        for line in res.stdout.splitlines():
            if "Default:" in line:
                m = re.search(r"Default:\s*(.+)", line)
                if m:
                    txt = m.group(1)
                    if "incoming" in txt.lower():
                        pass
            if "incoming" in line.lower() and "default" in line.lower():
                pass
        return FirewallStatus(backend="ufw", active=active, rules=rules[:200])
    # Try iptables
    res2 = runner.run("iptables", ["-L", "-n"])
    if res2.returncode == 0:
        rules = res2.stdout.splitlines()[:200]
        return FirewallStatus(backend="iptables", active=True, rules=rules)
    # nft
    res3 = runner.run("nft", ["list", "ruleset"])
    if res3.returncode == 0:
        return FirewallStatus(backend="nftables", active=True, rules=res3.stdout.splitlines()[:200])
    return FirewallStatus(backend="unknown", active=False, error="No supported firewall tool available or permission denied")


def ssh_config_audit() -> SshConfigAudit:
    runner = CommandRunner()
    # Try sshd -T
    res = runner.run("sshd", ["-T"])
    findings = []
    permit_root = None
    password_auth = None
    pubkey = None
    port = None
    raw = res.stdout if res.returncode == 0 else ""
    if res.returncode != 0:
        # fallback parse config
        try:
            from pathlib import Path
            p = Path("/etc/ssh/sshd_config")
            if p.exists():
                raw = p.read_text(errors="replace")
        except Exception:
            raw = ""
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        key, val = parts[0].lower(), parts[1].strip()
        if key == "permitrootlogin":
            permit_root = val
        elif key == "passwordauthentication":
            password_auth = val
        elif key == "pubkeyauthentication":
            pubkey = val
        elif key == "port":
            try:
                port = int(val)
            except ValueError:
                pass
    if permit_root and permit_root.lower() not in ("no", "prohibit-password"):
        findings.append("Root login may be permitted")
    if password_auth and password_auth.lower() == "yes":
        findings.append("Password authentication enabled")
    if port is None or port == 22:
        findings.append("SSH running on default port 22")
    return SshConfigAudit(
        permit_root_login=permit_root,
        password_authentication=password_auth,
        pubkey_authentication=pubkey,
        port=port,
        findings=findings,
        raw=None,
    )


def tls_cert_expiry(host: str | None = None, port: int = 443, path: str | None = None) -> TlsCertInfo:
    # File path mode
    if path:
        try:
            p = safe_resolve(path)
        except Exception as e:
            return TlsCertInfo(source=path, error=str(e))
        runner = CommandRunner()
        res = runner.run("openssl", ["x509", "-in", str(p), "-noout", "-enddate", "-subject", "-issuer"])
        # parse
        subject = issuer = not_after = None
        for line in res.stdout.splitlines():
            if line.startswith("subject="):
                subject = line[len("subject="):]
            elif line.startswith("issuer="):
                issuer = line[len("issuer="):]
            elif line.startswith("notAfter="):
                not_after = line[len("notAfter="):]
        days = None
        expired = False
        if not_after:
            try:
                dt = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z")
                now = datetime.now(UTC).replace(tzinfo=None)
                delta = dt - now
                days = delta.days
                expired = days < 0
            except Exception:
                pass
        return TlsCertInfo(source=str(p), subject=subject, issuer=issuer, not_after=not_after, days_remaining=days, expired=expired, error=res.stderr if res.returncode != 0 else None)

    if not host:
        return TlsCertInfo(source="none", error="host or path required")
    # network socket
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=10) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
        cert_dict: dict[str, Any] = cert if isinstance(cert, dict) else {}
        subject = str(cert_dict.get("subject"))
        issuer = str(cert_dict.get("issuer"))
        not_before = cert_dict.get("notBefore")
        not_after = cert_dict.get("notAfter")
        days = None
        expired = False
        if not_after:
            dt = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z")
            now = datetime.now(UTC).replace(tzinfo=None)
            days = (dt - now).days
            expired = days < 0
        return TlsCertInfo(source=f"{host}:{port}", subject=subject, issuer=issuer, not_before=not_before, not_after=not_after, days_remaining=days, expired=expired)
    except Exception as e:
        return TlsCertInfo(source=f"{host}:{port}", error=str(e))
