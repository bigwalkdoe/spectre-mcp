from __future__ import annotations

import re
import subprocess

from spectre_mcp.config import settings
from spectre_mcp.models.common import CommandResult

from .redactor import redact_text

ALLOWED_PROGRAMS = {
    "systemctl",
    "journalctl",
    "ss",
    "sshd",
    "ip",
    "uname",
    "df",
    "find",
    "openssl",
    "ufw",
    "iptables",
    "nft",
    "firewall-cmd",
    "restic",
    "cat",
    "ls",
}

ARG_SAFE_RE = re.compile(r"^[A-Za-z0-9_./:@=+,\-]+$")


class CommandNotAllowed(Exception):
    pass


class CommandRunner:
    def __init__(self, timeout: int | None = None, max_output_bytes: int | None = None):
        self.timeout = timeout or settings.command_timeout_seconds
        self.max_output_bytes = max_output_bytes or settings.max_log_output_bytes

    def _validate_program(self, program: str) -> str:
        base = program.split("/")[-1]
        if base not in ALLOWED_PROGRAMS:
            raise CommandNotAllowed(f"Program not allowlisted: {program}")
        # resolve via PATH
        return base

    def _validate_args(self, args: list[str]) -> list[str]:
        validated = []
        for arg in args:
            if not isinstance(arg, str):
                raise CommandNotAllowed("Arguments must be strings")
            if "\x00" in arg or "\n" in arg or "\r" in arg:
                raise CommandNotAllowed("Invalid control characters in argument")
            # allow flags and values; validate safe charset
            if not ARG_SAFE_RE.match(arg):
                # allow quoted spaces? We don't support shell; reject spaces to be safe
                raise CommandNotAllowed(f"Unsafe argument: {arg}")
            validated.append(arg)
        return validated

    def run(self, program: str, args: list[str] | None = None, timeout: int | None = None, max_output_bytes: int | None = None) -> CommandResult:
        prog = self._validate_program(program)
        safe_args = self._validate_args(list(args or []))
        timeout = timeout or self.timeout
        max_bytes = max_output_bytes or self.max_output_bytes
        timed_out = False
        truncated = False
        try:
            proc = subprocess.run(
                [prog, *safe_args],
                capture_output=True,
                text=True,
                timeout=timeout,
                shell=False,
            )
            stdout = proc.stdout or ""
            stderr = proc.stderr or ""
        except subprocess.TimeoutExpired as e:
            timed_out = True
            stdout = (e.stdout or "") if isinstance(e.stdout, str) else ""
            stderr = (e.stderr or "") if isinstance(e.stderr, str) else ""
            returncode = 124
        except FileNotFoundError:
            return CommandResult(returncode=127, stdout="", stderr=f"{prog}: not found", timed_out=False, truncated=False)
        else:
            returncode = proc.returncode

        # truncate
        if len(stdout.encode()) > max_bytes:
            stdout = stdout.encode()[:max_bytes].decode("utf-8", errors="replace")
            truncated = True
        if len(stderr.encode()) > max_bytes:
            stderr = stderr.encode()[:max_bytes].decode("utf-8", errors="replace")
            truncated = True

        stdout = redact_text(stdout)
        stderr = redact_text(stderr)

        return CommandResult(
            returncode=returncode,
            stdout=stdout,
            stderr=stderr,
            timed_out=timed_out,
            truncated=truncated,
        )
