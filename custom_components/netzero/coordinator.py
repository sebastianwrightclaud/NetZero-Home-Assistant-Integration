"""Data update coordinator for the Netzero integration."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import NetzeroApiClient, NetzeroAuthError, NetzeroError
from .const import ATTR_LIVE_STATUS, CONF_SITE_ID, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

NetzeroConfigEntry = ConfigEntry["NetzeroCoordinator"]


def get_value(data: dict[str, Any] | None, key: str) -> Any:
    """Look up a field in live_status first, then at the top level.

    Netzero has moved some fields (e.g. percentage_charged, grid_status)
    between the top level and the live_status object over time, so check both.
    """
    if not data:
        return None
    live = data.get(ATTR_LIVE_STATUS) or {}
    if key in live:
        return live[key]
    return data.get(key)


class NetzeroCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator polling the Netzero config/live status endpoint."""

    config_entry: NetzeroConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: NetzeroConfigEntry,
        client: NetzeroApiClient,
    ) -> None:
        """Initialize the coordinator."""
        scan_interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_SITE_ID]}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client
        self.site_id: str = entry.data[CONF_SITE_ID]

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch the latest configuration and live status."""
        try:
            return await self.client.async_get_config()
        except NetzeroAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except NetzeroError as err:
            raise UpdateFailed(str(err)) from err

    async def async_apply_config(self, **settings: Any) -> None:
        """Push a configuration change and update local state from the response."""
        try:
            data = await self.client.async_set_config(**settings)
        except NetzeroAuthError as err:
            raise HomeAssistantError(
                f"Authentication failed while updating Powerwall settings: {err}"
            ) from err
        except NetzeroError as err:
            raise HomeAssistantError(
                f"Failed to update Powerwall settings: {err}"
            ) from err

        if isinstance(data, dict) and data:
            self.async_set_updated_data({**(self.data or {}), **data})
        else:
            await self.async_request_refresh()
