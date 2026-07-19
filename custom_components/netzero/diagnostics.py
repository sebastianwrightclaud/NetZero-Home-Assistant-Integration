"""Diagnostics support for the Netzero integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_API_TOKEN
from homeassistant.core import HomeAssistant

from .const import CONF_SITE_ID
from .coordinator import NetzeroConfigEntry

TO_REDACT = [CONF_API_TOKEN, CONF_SITE_ID, "din"]


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: NetzeroConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    return {
        "entry_data": async_redact_data(dict(entry.data), TO_REDACT),
        "options": dict(entry.options),
        "data": async_redact_data(coordinator.data or {}, TO_REDACT),
    }
