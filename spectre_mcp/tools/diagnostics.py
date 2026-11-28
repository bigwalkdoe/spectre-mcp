from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from pydantic import Field

from spectre_mcp.audit.logger import audit_wrap
from spectre_mcp.models.common import DiagnosticReport, Finding
from spectre_mcp.tools.backups import backup_status, restic_status
from spectre_mcp.tools.docker import docker_container_health, docker_containers, docker_daemon_health
from spectre_mcp.tools.host import host_cpu_memory, host_disk_usage, host_os_info
from spectre_mcp.tools.security import listening_ports, security_baseline
from spectre_mcp.tools.services import service_failure_diagnostics, service_status


@audit_wrap("incident_diagnose")
def incident_diagnose(symptom: Annotated[str | None, Field(default=None, max_length=500)] = None, service_name: Annotated[str | None, Field(default=None, max_length=128)] = None, container: Annotated[str | None, Field(default=None, max_length=128)] = None) -> DiagnosticReport:
    observed: list[str] = []
    findings: list[Finding] = []
    hypotheses: list[str] = []
    limitations = ["Read-only diagnostics; no changes were made."]

    # Host resources
    try:
        cpu = host_cpu_memory()
        observed.append(f"CPU usage {cpu.cpu_percent}% (load {cpu.load_average_1m})")
        observed.append(f"Memory usage {cpu.memory_percent}% ({cpu.memory_used_bytes}/{cpu.memory_total_bytes} bytes)")
        if cpu.memory_percent >= 90:
            findings.append(Finding(
                severity="high",
                affected_resource="host:memory",
                evidence=[f"Memory usage {cpu.memory_percent}%"],
                likely_cause="Memory pressure or leak",
                recommended_remediation="Identify top memory consumers and restart/resize as appropriate.",
                confidence=0.7,
            ))
        if cpu.load_average_1m is not None and cpu.load_average_5m and cpu.load_average_1m > cpu.cpu_count * 2:
            findings.append(Finding(
                severity="medium",
                affected_resource="host:cpu",
                evidence=[f"Load average {cpu.load_average_1m} exceeds 2x CPU count"],
                likely_cause="CPU saturation",
                recommended_remediation="Inspect top CPU-consuming processes.",
                confidence=0.6,
            ))
    except Exception as e:
        limitations.append(f"Host metrics unavailable: {e}")

    # Disk
    try:
        disks = host_disk_usage()
        for d in disks:
            observed.append(f"Disk {d.mountpoint}: {d.percent}% used")
            if d.percent >= 90:
                findings.append(Finding(
                    severity="high" if d.percent >= 95 else "medium",
                    affected_resource=f"host:disk:{d.mountpoint}",
                    evidence=[f"{d.percent}% used ({d.free_bytes} bytes free)"],
                    likely_cause="Disk space exhaustion",
                    recommended_remediation="Clean logs/temp files or expand volume.",
                    confidence=0.85,
                ))
            if d.inodes_percent is not None and d.inodes_percent >= 90:
                findings.append(Finding(
                    severity="high",
                    affected_resource=f"host:disk:{d.mountpoint}",
                    evidence=[f"Inode usage {d.inodes_percent}%"],
                    likely_cause="Inode exhaustion (many small files)",
                    recommended_remediation="Remove small files or increase inode capacity.",
                    confidence=0.8,
                ))
    except Exception as e:
        limitations.append(f"Disk metrics unavailable: {e}")

    # Docker
    try:
        dh = docker_daemon_health()
        observed.append(f"Docker available={dh.available}, running={dh.containers_running}")
        if not dh.available:
            findings.append(Finding(
                severity="high",
                affected_resource="docker:daemon",
                evidence=[str(dh.error)],
                likely_cause="Docker daemon unavailable",
                recommended_remediation="Check docker service status and socket permissions.",
                confidence=0.9,
            ))
        else:
            containers = docker_containers()
            for c in containers:
                if c.state not in ("running",) and c.status not in ("running",):
                    findings.append(Finding(
                        severity="medium",
                        affected_resource=f"docker:container:{c.name}",
                        evidence=[f"state={c.state}, status={c.status}"],
                        likely_cause="Container not running",
                        recommended_remediation=f"Inspect logs and restart {c.name} if appropriate.",
                        confidence=0.7,
                    ))
                if c.restart_count and c.restart_count >= 3:
                    findings.append(Finding(
                        severity="medium",
                        affected_resource=f"docker:container:{c.name}",
                        evidence=[f"restart_count={c.restart_count}"],
                        likely_cause="Container crash loop",
                        recommended_remediation=f"Inspect container logs for {c.name}.",
                        confidence=0.75,
                    ))
                if c.health and c.health.lower() not in ("healthy", "none", ""):
                    findings.append(Finding(
                        severity="medium",
                        affected_resource=f"docker:container:{c.name}",
                        evidence=[f"health={c.health}"],
                        likely_cause="Container unhealthy",
                        recommended_remediation=f"Inspect health check output for {c.name}.",
                        confidence=0.7,
                    ))
    except Exception as e:
        limitations.append(f"Docker diagnostics unavailable: {e}")

    # Specific container
    if container:
        try:
            ch = docker_container_health(container)
            observed.append(f"Container {container}: state={ch.state}, restarts={ch.restart_count}")
            if ch.exit_code not in (None, 0):
                findings.append(Finding(
                    severity="medium",
                    affected_resource=f"docker:container:{container}",
                    evidence=[f"exit_code={ch.exit_code}", f"error={ch.error}"],
                    likely_cause="Container exited with error",
                    recommended_remediation="Inspect container logs and configuration.",
                    confidence=0.75,
                ))
        except Exception as e:
            limitations.append(f"Container diagnostics unavailable: {e}")

    # Service
    if service_name:
        try:
            ss = service_status(service_name)
            observed.append(f"Service {service_name}: active={ss.active}, state={ss.state}")
            if not ss.active:
                findings.append(Finding(
                    severity="high",
                    affected_resource=f"service:{service_name}",
                    evidence=[f"state={ss.state}", f"sub_state={ss.sub_state}"],
                    likely_cause="Service not active",
                    recommended_remediation=f"Inspect journal logs for {service_name} and restart if appropriate.",
                    confidence=0.8,
                ))
            fd = service_failure_diagnostics(service_name)
            if fd.likely_cause:
                hypotheses.append(fd.likely_cause)
        except Exception as e:
            limitations.append(f"Service diagnostics unavailable: {e}")

    if symptom:
        observed.append(f"Reported symptom: {symptom}")
        hypotheses.append("Symptom-based root cause not yet determined from available evidence.")

    summary = f"Diagnosed {len(findings)} finding(s) from available evidence."
    return DiagnosticReport(
        title="Incident Diagnosis",
        generated_at=datetime.now(UTC),
        summary=summary,
        findings=findings,
        observed_facts=observed,
        hypotheses=hypotheses,
        limitations=limitations,
    )


@audit_wrap("backup_audit")
def backup_audit() -> DiagnosticReport:
    observed: list[str] = []
    findings: list[Finding] = []
    hypotheses: list[str] = []
    limitations = ["Read-only audit; no remediation performed."]

    try:
        statuses = backup_status()
        for s in statuses:
            observed.append(f"Backup {s.name}: status={s.status}, age={s.age_hours}h")
            if s.status in ("missing", "empty"):
                findings.append(Finding(
                    severity="high",
                    affected_resource=f"backup:{s.name}",
                    evidence=[f"status={s.status}"],
                    likely_cause="Backup destination missing or empty",
                    recommended_remediation="Verify backup job and destination path.",
                    confidence=0.9,
                ))
            elif s.status == "stale":
                findings.append(Finding(
                    severity="medium",
                    affected_resource=f"backup:{s.name}",
                    evidence=[f"age={s.age_hours}h"],
                    likely_cause="Backup not running on schedule",
                    recommended_remediation="Check backup scheduler and logs.",
                    confidence=0.8,
                ))
    except Exception as e:
        limitations.append(f"Backup status unavailable: {e}")

    try:
        rs = restic_status()
        observed.append(f"Restic: reachable={rs.reachable}, snapshots={rs.snapshots}")
        if not rs.reachable:
            findings.append(Finding(
                severity="high",
                affected_resource="backup:restic",
                evidence=[str(rs.error)],
                likely_cause="Restic repository unreachable",
                recommended_remediation="Verify repository path and credentials.",
                confidence=0.85,
            ))
        elif rs.snapshots == 0:
            findings.append(Finding(
                severity="medium",
                affected_resource="backup:restic",
                evidence=["0 snapshots"],
                likely_cause="No backups captured",
                recommended_remediation="Run initial backup and verify schedule.",
                confidence=0.8,
            ))
    except Exception as e:
        limitations.append(f"Restic status unavailable: {e}")

    summary = f"Backup audit completed with {len(findings)} finding(s)."
    return DiagnosticReport(
        title="Backup Audit",
        generated_at=datetime.now(UTC),
        summary=summary,
        findings=findings,
        observed_facts=observed,
        hypotheses=hypotheses,
        limitations=limitations,
    )


@audit_wrap("infrastructure_report")
def infrastructure_report() -> DiagnosticReport:
    observed: list[str] = []
    findings: list[Finding] = []
    hypotheses: list[str] = []
    limitations = ["Read-only report."]

    # Host
    try:
        osinfo = host_os_info()
        observed.append(f"OS: {osinfo.distro or osinfo.system} {osinfo.release}")
    except Exception as e:
        limitations.append(f"OS info unavailable: {e}")
    try:
        cpu = host_cpu_memory()
        observed.append(f"CPU {cpu.cpu_percent}%, memory {cpu.memory_percent}%")
        if cpu.memory_percent >= 90:
            findings.append(Finding(severity="high", affected_resource="host:memory", evidence=[f"{cpu.memory_percent}%"], likely_cause="Memory pressure", recommended_remediation="Investigate memory usage.", confidence=0.7))
    except Exception as e:
        limitations.append(f"Host metrics unavailable: {e}")
    try:
        for d in host_disk_usage():
            observed.append(f"Disk {d.mountpoint} {d.percent}%")
            if d.percent >= 90:
                findings.append(Finding(severity="high", affected_resource=f"host:disk:{d.mountpoint}", evidence=[f"{d.percent}%"], likely_cause="Disk full", recommended_remediation="Free space.", confidence=0.85))
    except Exception as e:
        limitations.append(f"Disk metrics unavailable: {e}")

    # Docker
    try:
        dh = docker_daemon_health()
        observed.append(f"Docker available={dh.available}, running={dh.containers_running}")
        if not dh.available:
            findings.append(Finding(severity="medium", affected_resource="docker:daemon", evidence=[str(dh.error)], likely_cause="Docker unavailable", recommended_remediation="Check docker service.", confidence=0.8))
    except Exception as e:
        limitations.append(f"Docker unavailable: {e}")

    # Security
    try:
        sb = security_baseline()
        observed.append(f"Security score {sb.score}")
        for f in sb.findings:
            findings.append(Finding(severity="medium", affected_resource="security:baseline", evidence=[f], likely_cause=f, recommended_remediation="See recommendations.", confidence=0.7))
    except Exception as e:
        limitations.append(f"Security baseline unavailable: {e}")

    # Backups
    try:
        ba = backup_audit()
        observed.extend(ba.observed_facts)
        findings.extend(ba.findings)
    except Exception as e:
        limitations.append(f"Backup audit unavailable: {e}")

    # Ports
    try:
        ps = listening_ports()
        observed.append(f"Listening ports: {len(ps)}")
    except Exception as e:
        limitations.append(f"Port inventory unavailable: {e}")

    summary = f"Infrastructure report: {len(findings)} finding(s)."
    return DiagnosticReport(
        title="Infrastructure Report",
        generated_at=datetime.now(UTC),
        summary=summary,
        findings=findings,
        observed_facts=observed,
        hypotheses=hypotheses,
        limitations=limitations,
    )
