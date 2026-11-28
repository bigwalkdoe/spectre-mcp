from __future__ import annotations

from pathlib import Path


class PathTraversalError(ValueError):
    pass


def is_safe_path(path: str, allowed_roots: list[str] | None = None) -> bool:
    if not path or "\x00" in path:
        return False
    if ".." in Path(path).parts:
        return False
    try:
        resolved = Path(path).expanduser().resolve(strict=False)
    except Exception:
        return False
    if allowed_roots:
        for root in allowed_roots:
            try:
                resolved.relative_to(Path(root).expanduser().resolve())
                return True
            except ValueError:
                continue
        return False
    # Default: block traversal outside common safe roots? Allow any absolute existing path.
    return resolved.is_absolute()


def safe_resolve(path: str, allowed_roots: list[str] | None = None) -> Path:
    if not is_safe_path(path, allowed_roots):
        raise PathTraversalError(f"Unsafe path: {path}")
    return Path(path).expanduser().resolve()
