from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class CommandResult(BaseModel):
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False
    truncated: bool = False


class OperationResult(BaseModel):
    success: bool
    message: str
    data: Any | None = None


class Finding(BaseModel):
    severity: str = Field(..., description="critical|high|medium|low|info")
    affected_resource: str
    evidence: list[str] = Field(default_factory=list)
    likely_cause: str
    recommended_remediation: str
    confidence: float = Field(ge=0.0, le=1.0)


class DiagnosticReport(BaseModel):
    title: str
    generated_at: datetime
    summary: str
    findings: list[Finding] = Field(default_factory=list)
    observed_facts: list[str] = Field(default_factory=list)
    hypotheses: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)