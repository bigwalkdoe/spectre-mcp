"""Pydantic response models for the suite-backed tools (output schemas)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class SuiteEnvelope(BaseModel):
    """Common shape of suite tool results: ok, plus status/count/reason context."""

    ok: bool = True
    status: str | None = None
    count: int | None = None
    reason: str | None = None


class JobView(SuiteEnvelope):
    """One registered dispatch job with resolved growth/runs context."""

    count: int | None = None
    jobs: list[dict[str, Any]] = []


class ActionShowResult(SuiteEnvelope):
    """Resolved action metadata for one job."""

    job: str
    summary: str
    group: str
    action: str
    sudo: bool
    mutates: bool
    timeout: int
    concurrency: str
    schedule_hint: str | None = None
    replaces: list[str] = []
    resolved: str | None = None
    commit: str | None = None
    dirty: bool | None = None


class VerifyReport(SuiteEnvelope):
    """Dispatch registry preflight report."""

    actions_root: str
    registry_jobs: int
    unreadable: list[str]
    counts: dict[str, int]
    blocking_count: int
    findings: list[dict[str, Any]]
    verdict: str


class RunResult(SuiteEnvelope):
    """Outcome of one executed action run."""

    job: str
    status: str
    exit_code: int
    duration_ms: int
    resolved_path: str | None = None
    git_commit: str | None = None
    git_dirty: bool | None = None
    stdout_tail: str | None = None
    stderr_tail: str | None = None
    payload: Any = None


class WorkflowRunResult(SuiteEnvelope):
    """Outcome of one workflow run."""

    workflow: str
    status: str
    duration_ms: int
    failed_steps: list[str] = []
    details: dict[str, Any] = {}
