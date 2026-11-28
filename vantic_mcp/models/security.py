from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ListeningPort(BaseModel):
    protocol: str
    address: str
    port: int
    process: str | None = None
    pid: int | None = None


class FirewallStatus(BaseModel):
    backend: str
    active: bool
    default_incoming: str | None = None
    default_outgoing: str | None = None
    rules: list[str] = []
    error: str | None = None


class SshConfigAudit(BaseModel):
    permit_root_login: str | None = None
    password_authentication: str | None = None
    pubkey_authentication: str | None = None
    port: int | None = None
    findings: list[str] = []
    raw: str | None = None


class TlsCertInfo(BaseModel):
    source: str
    subject: str | None = None
    issuer: str | None = None
    not_before: str | None = None
    not_after: str | None = None
    days_remaining: int | None = None
    expired: bool = False
    error: str | None = None


class SecurityBaselineReport(BaseModel):
    score: int
    checks: list[dict[str, Any]] = []
    findings: list[str] = []
    recommendations: list[str] = []