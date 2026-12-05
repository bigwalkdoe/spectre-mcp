"""HTTP client for the Spectre suite FastAPI control plane."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx

SUITE_API_VERSION = (0, 3, 0)


class SuiteApiError(Exception):
    """The suite API answered with a non-success status."""

    def __init__(self, status: int, detail: Any) -> None:
        super().__init__(f"Spectre suite API error: {status} {detail}")
        self.status = status
        self.detail = detail


class SuiteApiUnavailableError(Exception):
    """The suite API could not be reached or timed out."""


class SuiteApiTooOldError(Exception):
    """The suite API is older than the surface this client speaks."""

    def __init__(self, api_surface: str) -> None:
        super().__init__(f"Spectre suite API too old: {api_surface}")
        self.api_surface = api_surface


def _parse_surface(value: Any) -> tuple[int, ...]:
    text = str(value or "0")
    parts: list[int] = []
    for piece in text.split("."):
        try:
            parts.append(int(piece))
        except ValueError:
            break
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def resolve_api_key(api_key: str, api_key_file: str) -> str:
    """Resolve the suite API key: env, env file, user config, cwd, unconfigured."""
    if api_key:
        return api_key
    if api_key_file:
        candidate = Path(api_key_file).expanduser()
        if candidate.exists():
            resolved = candidate.read_text(encoding="utf-8").strip()
            if resolved:
                return resolved
    for candidate in (
        Path.home() / ".config" / "spectre" / "spectre-api-key",
        Path.home() / ".config" / "spectre" / "api-key",
    ):
        if candidate.exists():
            resolved = candidate.read_text(encoding="utf-8").strip()
            if resolved:
                return resolved
    cwd_key = Path.cwd() / ".spectre-api-key"
    if cwd_key.exists():
        resolved = cwd_key.read_text(encoding="utf-8").strip()
        if resolved:
            return resolved
    return ""


class SuiteApiClient:
    """Async HTTP client for the Spectre suite control plane."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        connect_timeout_seconds: float = 5.0,
        read_timeout_seconds: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.connect_timeout_seconds = connect_timeout_seconds
        self.read_timeout_seconds = read_timeout_seconds
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"X-API-Key": api_key},
            timeout=httpx.Timeout(
                connect=connect_timeout_seconds,
                read=read_timeout_seconds,
                write=read_timeout_seconds,
                pool=read_timeout_seconds,
            ),
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def get(self, path: str, params: dict[str, Any] | None = None, timeout_seconds: float | None = None) -> dict[str, Any]:
        try:
            response = await self._client.get(path, params=params, timeout=timeout_seconds or self.read_timeout_seconds)
        except httpx.HTTPError as exc:
            raise SuiteApiUnavailableError(str(exc)) from exc
        return self._decode(response)

    async def post(self, path: str, json_body: dict[str, Any] | None = None, params: dict[str, Any] | None = None, timeout_seconds: float | None = None) -> dict[str, Any]:
        try:
            response = await self._client.post(path, json=json_body, params=params, timeout=timeout_seconds or self.read_timeout_seconds)
        except httpx.HTTPError as exc:
            raise SuiteApiUnavailableError(str(exc)) from exc
        return self._decode(response)

    async def put(self, path: str, json_body: dict[str, Any] | None = None, params: dict[str, Any] | None = None, timeout_seconds: float | None = None) -> dict[str, Any]:
        try:
            response = await self._client.put(path, json=json_body, params=params, timeout=timeout_seconds or self.read_timeout_seconds)
        except httpx.HTTPError as exc:
            raise SuiteApiUnavailableError(str(exc)) from exc
        return self._decode(response)

    def _decode(self, response: httpx.Response) -> dict[str, Any]:
        if response.status_code >= 400:
            detail: Any = response.text
            try:
                decoded = response.json()
                if isinstance(decoded, dict):
                    detail = decoded.get("detail")
            except Exception:  # noqa: BLE001
                detail = response.text
            raise SuiteApiError(response.status_code, detail)
        return response.json()

    async def version(self) -> dict[str, Any]:
        data = await self.get("/api/version")
        surface = _parse_surface(data.get("api"))
        if surface < SUITE_API_VERSION:
            raise SuiteApiTooOldError(str(data.get("api")))
        return data

    # Suite surface: reads -------------------------------------------------

    async def status(self, agent: str | None = None) -> dict[str, Any]:
        params = {"agent": agent} if agent else None
        return await self.get("/api/system/status", params=params)

    async def health(self) -> dict[str, Any]:
        return await self.get("/api/monitoring/health")

    async def actions_list(self, group: str | None = None, include_runs: bool = True) -> dict[str, Any]:
        params: dict[str, Any] = {}
        if group:
            params["group"] = group
        if not include_runs:
            params["include_runs"] = False
        return await self.get("/api/control-plane/actions", params=params or None)

    async def action_show(self, job: str) -> dict[str, Any]:
        return await self.get(f"/api/control-plane/actions/{job}")

    async def actions_verify(self) -> dict[str, Any]:
        return await self.get("/api/control-plane/verify")

    async def runs(self, limit: int, job: str | None = None) -> dict[str, Any]:
        params: dict[str, Any] = {"limit": limit}
        if job:
            params["job"] = job
        return await self.get("/api/control-plane/runs", params=params)

    async def workflows_list(self) -> dict[str, Any]:
        return await self.get("/api/workflows/definitions")

    async def workflow_history(self, limit: int, workflow: str | None = None) -> dict[str, Any]:
        params: dict[str, Any] = {"limit": limit}
        if workflow:
            params["workflow"] = workflow
        return await self.get("/api/workflows/history", params=params)

    async def events(self, event_type: str | None, limit: int) -> dict[str, Any]:
        params: dict[str, Any] = {"limit": limit}
        if event_type:
            params["event_type"] = event_type
        return await self.get("/api/events", params=params)

    async def reports_list(self, report_type: str | None, limit: int) -> dict[str, Any]:
        params: dict[str, Any] = {"limit": limit}
        if report_type:
            params["report_type"] = report_type
        return await self.get("/api/reports", params=params)

    async def report_get(self, report_id: int) -> dict[str, Any]:
        return await self.get(f"/api/reports/{report_id}")

    async def security_summary(self) -> dict[str, Any]:
        return await self.get("/api/security/summary")

    async def config_show(self) -> dict[str, Any]:
        return await self.get("/api/config")

    async def config_get(self, key: str, profile: str) -> dict[str, Any]:
        return await self.get(f"/api/config/{key}", params={"profile": profile})

    async def schedule_list(self) -> dict[str, Any]:
        return await self.get("/api/schedule")

    async def delete(self, path: str, params: dict[str, Any] | None = None, timeout_seconds: float | None = None) -> dict[str, Any]:
        try:
            response = await self._client.delete(path, params=params, timeout=timeout_seconds or self.read_timeout_seconds)
        except httpx.HTTPError as exc:
            raise SuiteApiUnavailableError(str(exc)) from exc
        return self._decode(response)

    # Suite surface: acts ----------------------------------------------------

    async def action_run(self, job: str, args: list[str] | None, confirm: bool, timeout_seconds: int | None) -> dict[str, Any]:
        return await self.post(
            f"/api/control-plane/actions/{job}/run",
            json_body={"confirm": confirm, "args": args, "timeout_seconds": timeout_seconds, "trigger": "mcp"},
        )

    async def workflow_run(self, name: str, confirm: bool) -> dict[str, Any]:
        # The suite API runs workflows via POST /api/workflows/{name}; there is no
        # body/confirm parameter server-side, so confirm is enforced client-side by
        # the tool layer before this is called.
        del confirm
        return await self.post(f"/api/workflows/{name}")

    async def config_set(self, key: str, value: str, profile: str, confirm: bool) -> dict[str, Any]:
        # The suite API takes value/profile as query params on PUT; confirm is
        # enforced client-side by the tool layer before this is called.
        del confirm
        return await self.put(f"/api/config/{key}", params={"value": value, "profile": profile})

    async def schedule_add(self, name: str, schedule: str, workflow: str, confirm: bool) -> dict[str, Any]:
        # The suite API takes name/schedule/workflow as query params on POST;
        # confirm is enforced client-side by the tool layer before this is called.
        del confirm
        return await self.post("/api/schedule", params={"name": name, "schedule": schedule, "workflow": workflow})

    async def schedule_remove(self, name: str, confirm: bool) -> dict[str, Any]:
        # The suite API removes schedules via DELETE /api/schedule/{name}; confirm
        # is enforced client-side by the tool layer before this is called.
        del confirm
        return await self.delete(f"/api/schedule/{name}")

