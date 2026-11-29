import os

from spectre_mcp.config import Settings


def test_log_format_json():
    s = Settings(log_format="json")
    assert s.log_format == "json"


def test_metrics_enabled_default_false():
    s = Settings()
    assert s.metrics_enabled is False
    assert s.max_concurrency == 8


def test_concurrency_guard():
    from spectre_mcp.concurrency import acquire

    with acquire():
        pass