"""Spectre suite API client package."""

from .suite_api import SuiteApiClient, SuiteApiError, SuiteApiTooOldError, SuiteApiUnavailableError, resolve_api_key

__all__ = [
    "SuiteApiClient",
    "SuiteApiError",
    "SuiteApiTooOldError",
    "SuiteApiUnavailableError",
    "resolve_api_key",
]
