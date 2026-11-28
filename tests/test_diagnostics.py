from spectre_mcp.models.common import DiagnosticReport
from spectre_mcp.tools.diagnostics import backup_audit, incident_diagnose, infrastructure_report


def test_incident_diagnose_returns_report():
    r = incident_diagnose(symptom="high cpu")
    assert isinstance(r, DiagnosticReport)
    assert r.observed_facts


def test_backup_audit_returns_report():
    r = backup_audit()
    assert isinstance(r, DiagnosticReport)


def test_infrastructure_report_returns_report():
    r = infrastructure_report()
    assert isinstance(r, DiagnosticReport)
    assert r.title == "Infrastructure Report"