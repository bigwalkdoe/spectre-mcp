def test_tampered_token_rejected_offline(monkeypatch):
    import base64
    import os

    from spectre_mcp.license import _verify_offline

    # Build a token with a valid signature shape but flip a payload byte.
    # Skips when no real token source is available (CI without a token file).
    tok = os.environ.get("SPECTRE_LICENSE_TOKEN")
    tok_path = "/tmp/opencode/token_spectre-mcp.txt"
    if not tok:
        try:
            tok = open(tok_path).read().strip()
        except FileNotFoundError:
            import pytest

            pytest.skip(f"no license token source available ({tok_path} missing)")
    h, p, s = tok.split(".")
    # tamper payload
    raw = base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))
    raw = raw.replace(b"spectre-mcp", b"spectre-other")
    bad_p = base64.urlsafe_b64encode(raw).rstrip(b"=").decode()
    tampered = f"{h}.{bad_p}.{s}"

    monkeypatch.setenv("SPECTRE_LICENSE_TOKEN", tampered)
    assert _verify_offline(tampered, "spectre-mcp") is False


def test_expired_lease_rejected(monkeypatch):
    # token with offline_until in the past
    import time
    # reuse signing via arcvanti-devtools if available
    try:
        sys_path = __import__("sys").path
        sys_path.insert(0, "/home/deon/dev/github/arcvanti-devtools")
        from license_signing import load_signing_keys, sign_token
    except Exception:
        import pytest
        pytest.skip("signing lib unavailable")
    keys = load_signing_keys()
    tok = sign_token({"aud": "spectre-mcp", "sub": "o", "jti": "l", "sku": "s", "tier": "t",
                      "offline_until": int(time.time()) - 10}, keys.private)
    from spectre_mcp.license import _verify_offline
    assert _verify_offline(tok, "spectre-mcp") is False
