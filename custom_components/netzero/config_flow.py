"""Config flow for the Netzero (Tesla Powerwall) integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_API_TOKEN, CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import NetzeroApiClient, NetzeroAuthError, NetzeroConnectionError
from .const import (
    CONF_SITE_ID,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_SITE_ID): str,
        vol.Required(CONF_API_TOKEN): str,
    }
)


async def _async_validate(hass: HomeAssistant, site_id: str, api_token: str) -> None:
    """Validate credentials by fetching the site config."""
    client = NetzeroApiClient(async_get_clientsession(hass), site_id, api_token)
    await client.async_get_config()


class NetzeroConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Netzero."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            site_id = user_input[CONF_SITE_ID].strip()
            api_token = user_input[CONF_API_TOKEN].strip()

            await self.async_set_unique_id(site_id)
            self._abort_if_unique_id_configured()

            try:
                await _async_validate(self.hass, site_id, api_token)
            except NetzeroAuthError:
                errors["base"] = "invalid_auth"
            except NetzeroConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error validating Netzero credentials")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=f"Powerwall {site_id}",
                    data={CONF_SITE_ID: site_id, CONF_API_TOKEN: api_token},
                )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_DATA_SCHEMA, errors=errors
        )

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> ConfigFlowResult:
        """Handle reauthentication when the token stops working."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a new API token."""
        errors: dict[str, str] = {}
        reauth_entry = self._get_reauth_entry()
        if user_input is not None:
            api_token = user_input[CONF_API_TOKEN].strip()
            try:
                await _async_validate(
                    self.hass, reauth_entry.data[CONF_SITE_ID], api_token
                )
            except NetzeroAuthError:
                errors["base"] = "invalid_auth"
            except NetzeroConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error validating Netzero credentials")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    reauth_entry, data_updates={CONF_API_TOKEN: api_token}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_API_TOKEN): str}),
            description_placeholders={
                CONF_SITE_ID: reauth_entry.data[CONF_SITE_ID]
            },
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(config_entry) -> NetzeroOptionsFlow:
        """Return the options flow handler."""
        return NetzeroOptionsFlow()


class NetzeroOptionsFlow(OptionsFlow):
    """Handle Netzero options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=self.config_entry.options.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                        ),
                    ): vol.All(
                        vol.Coerce(int),
                        vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL),
                    ),
                }
            ),
        )
