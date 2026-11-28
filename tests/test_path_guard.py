from spectre_mcp.security.path_guard import PathTraversalError, is_safe_path, safe_resolve


def test_path_traversal_rejected():
    assert is_safe_path("/etc/../etc/passwd") is False
    try:
        safe_resolve("/etc/../etc/passwd")
        raise AssertionError()
    except PathTraversalError:
        pass


def test_safe_path_ok():
    assert is_safe_path("/etc/hostname") is True