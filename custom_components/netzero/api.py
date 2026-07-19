"""Async client for the Netzero Developer API.

API documentation: https://docs.netzero.energy/docs/tesla/API
"""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

API_BASE_URL = "https://api.netzero.energy/api/v1"
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)


class NetzeroError(Exception):
    """Base exception for Netzero API errors."""


class NetzeroConnectionError(NetzeroError):
    """Raised when the Netzero API cannot be reached."""


class NetzeroAuthError(NetzeroError):
    """Raised when the API token is invalid or missing."""


class NetzeroApiClient:
    """Minimal async client for the Netzero Developer API."""

    def __init__(
        self, session: aiohttp.ClientSession, site_id: str, api_token: str
    ) -> None:
        """Initialize the client."""
        self._session = session
        self._site_id = site_id
        self._api_token = api_token

    @property
    def site_id(self) -> str:
        """Return the configured site id."""
        return self._site_id

    async def _request(
        self, method: str, json: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Perform a request against the config endpoint."""
        url = f"{API_BASE_URL}/{self._site_id}/config"
        headers = {"Authorization": f"Bearer {self._api_token}"}
        try:
            response = await self._session.request(
                method, url, json=json, headers=headers, timeout=REQUEST_TIMEOUT
            )
        except (aiohttp.ClientError, TimeoutError, asyncio.TimeoutError) as err:
            raise NetzeroConnectionError(
                f"Error connecting to Netzero API: {err}"
            ) from err

        if response.status in (401, 403):
            raise NetzeroAuthError("Invalid API token or unauthorized site id")
        if response.status >= 400:
            text = await response.text()
            raise NetzeroError(f"Netzero API error {response.status}: {text[:200]}")

        try:
            data: dict[str, Any] = await response.json()
        except (aiohttp.ContentTypeError, ValueError) as err:
            raise NetzeroError("Netzero API returned an invalid response") from err
        return data

    async def async_get_config(self) -> dict[str, Any]:
        """Fetch the site configuration and live status."""
        return await self._request("GET")

    async def async_set_config(self, **settings: Any) -> dict[str, Any]:
        """Update one or more configuration parameters.

        Supported settings: backup_reserve_percent (int 0-100),
        operational_mode (autonomous | self_consumption | backup),
        energy_exports (pv_only | battery_ok | never),
        grid_charging (bool).
        """
        payload = {key: value for key, value in settings.items() if value is not None}
        return await self._request("POST", json=payload)
