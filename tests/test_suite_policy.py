"""Tests for the ported Spectre suite act policy."""

from __future__ import annotations

from spectre_mcp.security.suite_policy import evaluate


def test_confirm_false_returns_confirmation_required() -> None:
    decision = evaluate(
        confirm=False,
        mutates=True,
        sudo=False,
        mutations_enabled=True,
        sudo_enabled=True,
        root=False,
    )
    assert decision.status == "confirmation_required"
    assert decision.allowed is False


def test_mutations_disabled_returns_refused() -> None:
    decision = evaluate(
        confirm=True,
        mutates=True,
        sudo=False,
        mutations_enabled=False,
        sudo_enabled=True,
        root=False,
    )
    assert decision.status == "refused"
    assert decision.allowed is False


def test_sudo_requires_sudo_enabled() -> None:
    decision = evaluate(
        confirm=True,
        mutates=True,
        sudo=True,
        mutations_enabled=True,
        sudo_enabled=False,
        root=False,
    )
    assert decision.status == "refused"
    assert decision.allowed is False


def test_sudo_enabled_and_root_allows() -> None:
    decision = evaluate(
        confirm=True,
        mutates=True,
        sudo=True,
        mutations_enabled=True,
        sudo_enabled=True,
        root=True,
    )
    assert decision.status == "ok"
    assert decision.allowed is True
