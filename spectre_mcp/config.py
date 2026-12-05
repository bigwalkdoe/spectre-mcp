from __future__ import annotations

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _parse_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SPECTRE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    read_only_mode: bool = Field(default=True)
    allowed_docker_resources: list[str] = Field(default_factory=list)
    allowed_systemd_services: list[str] = Field(default_factory=list)
    max_log_output_bytes: int = Field(default=65536, ge=1024, le=10_000_000)
    command_timeout_seconds: int = Field(default=15, ge=1, le=300)
    audit_log_path: Path = Field(default=Path.home() / ".spectre" / "audit.log")
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="text")  # "text" or "json"
    metrics_enabled: bool = Field(default=False)
    metrics_port: int = Field(default=9090, ge=1, le=65535)
    max_concurrency: int = Field(default=8, ge=1, le=256)

    # Suite API integration
    api_url: str = Field(default="http://127.0.0.1:8106")
    api_key: str = Field(default="")
    api_key_file: str = Field(default="")
    api_connect_timeout_seconds: int = Field(default=5, ge=1, le=60)

    # Optional integrations
    restic_repository: str = Field(default="")
    restic_password_file: str = Field(default="")
    backup_directories: list[str] = Field(default_factory=list)
    tls_cert_paths: list[str] = Field(default_factory=list)

    @field_validator("allowed_docker_resources", "allowed_systemd_services", "backup_directories", "tls_cert_paths", mode="before")
    @classmethod
    def _csv_or_list(cls, value):
        if value is None:
            return []
        if isinstance(value, str):
            return _parse_csv(value)
        return value

    @field_validator("log_format")
    @classmethod
    def _log_format(cls, value: str) -> str:
        v = value.lower()
        if v not in ("text", "json"):
            raise ValueError("log_format must be 'text' or 'json'")
        return v


settings = Settings()
