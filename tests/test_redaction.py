from spectre_mcp.security.redactor import redact_object, redact_text


def test_redact_text_password():
    s = "password=secret123"
    assert "[REDACTED]" in redact_text(s)
    assert "secret123" not in redact_text(s)


def test_redact_text_token():
    s = "api_key: abcdef"
    assert "abcdef" not in redact_text(s)


def test_redact_object_nested():
    obj = {"user": "bob", "password": "pw", "nested": {"token": "tok"}}
    out = redact_object(obj)
    assert out["password"] == "[REDACTED]"
    assert out["nested"]["token"] == "[REDACTED]"
    assert out["user"] == "bob"