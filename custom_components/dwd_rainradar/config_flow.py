"""Config flow for the DWD Rain Radar integration."""

# Derived in part from DWD Precipitation by Hoffmann77.
# Substantially modified for DWD Rain Radar by Turavien, 2026.
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import logging
import sys
from typing import TYPE_CHECKING, Any

from aiohttp import ClientError
# Current Core aliases voluptuous to probatio. Older Core uses voluptuous directly.
if TYPE_CHECKING and sys.version_info >= (3, 14):  # pragma: no cover (static alias)
    import probatio as vol
else:
    import voluptuous as vol

from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from .runtime import RadarConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector
from homeassistant.helpers.translation import async_get_translations

from .const import (
    CONF_COORDS,
    CONF_SENSOR_GROUPS,
    DEFAULT_SENSOR_GROUPS,
    DOMAIN,
)
from .entity_groups import enabled_sensor_groups
from .fetcher import Fetcher
from .metrics import error_summary
from .radar import get_dwd_grid_cell

_LOGGER = logging.getLogger(__name__)
_CONTINUE_OFFLINE = "continue_offline"


async def _sensor_group_selector(
    hass: HomeAssistant,
) -> selector.SelectSelector:
    """Provide readable form labels even with an older frontend translation cache."""
    translations = await async_get_translations(hass, hass.config.language, "selector", [DOMAIN])
    prefix = f"component.{DOMAIN}.selector.sensor_groups.options."
    options: list[selector.SelectOptionDict] = [
        {"value": group, "label": translations.get(prefix + group, group)}
        for group in DEFAULT_SENSOR_GROUPS
    ]

    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            multiple=True,
            mode=selector.SelectSelectorMode.LIST,
            options=options,
            translation_key="sensor_groups",
        ),
    )


def _validate_location(
    data: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Validate name and coordinates."""

    errors: dict[str, str] = {}

    result = data.copy()

    result[CONF_NAME] = (
        result[CONF_NAME].strip()
    )

    if not result[CONF_NAME]:
        errors["base"] = "invalid_name"

    coords = result.get(CONF_COORDS)

    if coords is None:

        errors["base"] = "invalid_coordinates"

        return result, errors

    latitude = round(
        coords["latitude"],
        6,
    )

    longitude = round(
        coords["longitude"],
        6,
    )

    try:

        grid_cell = get_dwd_grid_cell(
            latitude,
            longitude,
        )

    except ValueError:

        errors["base"] = (
            "outside_dwd_coverage"
        )

        return result, errors

    result["latitude"] = latitude
    result["longitude"] = longitude
    result["grid_cell"] = grid_cell

    result.pop(
        CONF_COORDS,
        None,
    )

    return (
        result,
        errors,
    )


async def _async_check_connection(
    hass: HomeAssistant,
) -> str | None:
    """Check access to the DWD radar service."""

    try:
        await Fetcher(async_get_clientsession(hass)).async_check_connection()

    except (
        ClientError,
        TimeoutError,
    ):
        return "cannot_connect"

    except Exception as err:
        _LOGGER.error("Unexpected error while checking DWD radar service: %s", error_summary(err))
        return "unknown"

    return None


def _coordinates(data: dict[str, Any]) -> dict[str, float]:
    """Select the location fields Home Assistant uses to detect duplicate entries."""
    return {key: data[key] for key in ("latitude", "longitude")}


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle the config flow for DWD Rain Radar."""

    VERSION = 1

    MINOR_VERSION = 7

    def __init__(
        self,
    ) -> None:
        """Initialize the config flow."""

        super().__init__()

        self._entry_data: dict[str, Any] = {}
        self._offer_offline = False

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle the user step."""

        errors: dict[str, str] = {}

        if user_input is not None:

            data, errors = _validate_location(
                user_input,
            )

            if not errors:

                self._async_abort_entries_match(_coordinates(data))

                # This transient choice must never become part of a config entry.
                offline = data.pop(_CONTINUE_OFFLINE, False)
                connection_error = None
                if not (self._offer_offline and offline):
                    connection_error = await _async_check_connection(self.hass)

                if connection_error is None:

                    self._entry_data = data

                    return await self.async_step_sensor_groups()

                self._offer_offline = connection_error == "cannot_connect"
                errors["base"] = connection_error

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(self.get_schema_user_step(), user_input or {}),
            errors=errors,
        )

    async def async_step_sensor_groups(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Select enabled sensor groups."""

        if user_input is not None:

            self._async_abort_entries_match(_coordinates(self._entry_data))
            return self.async_create_entry(
                title=self._entry_data[
                    CONF_NAME
                ],
                data=self._entry_data,
                options={
                    CONF_SENSOR_GROUPS: user_input[
                        CONF_SENSOR_GROUPS
                    ],
                },
            )

        return self.async_show_form(
            step_id="sensor_groups",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SENSOR_GROUPS,
                        default=DEFAULT_SENSOR_GROUPS,
                    ): await _sensor_group_selector(self.hass),
                }
            ),
            description_placeholders={},
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Reconfigure name and location."""

        reconfigure_entry = self._get_reconfigure_entry()

        errors: dict[str, str] = {}

        if user_input is not None:

            data, errors = _validate_location(
                user_input,
            )

            if not errors:

                coordinates = _coordinates(data)
                if any(reconfigure_entry.data.get(key) != value for key, value in coordinates.items()):
                    self._async_abort_entries_match(coordinates)

                updated_data = dict(
                    reconfigure_entry.data,
                )

                updated_data.update(
                    data,
                )

                options = dict(reconfigure_entry.options)
                if CONF_SENSOR_GROUPS in updated_data:
                    # Explicit options take precedence, including an empty selection.
                    options.setdefault(CONF_SENSOR_GROUPS, updated_data.pop(CONF_SENSOR_GROUPS))

                self.hass.config_entries.async_update_entry(
                    reconfigure_entry,
                    title=data[
                        CONF_NAME
                    ],
                    data=updated_data,
                    options=options,
                )

                return self.async_abort(
                    reason="reconfigure_successful",
                )

        suggested_values: dict[str, Any] = {
            CONF_NAME: reconfigure_entry.data.get(
                CONF_NAME,
                reconfigure_entry.title,
            ),
            CONF_COORDS: {
                "latitude": reconfigure_entry.data[
                    "latitude"
                ],
                "longitude": reconfigure_entry.data[
                    "longitude"
                ],
            },
        }

        if user_input is not None:
            suggested_values.update(
                user_input,
            )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(
                    {
                        vol.Required(
                            CONF_NAME,
                        ): str,
                        vol.Required(
                            CONF_COORDS,
                        ): selector.LocationSelector(
                            selector.LocationSelectorConfig(),
                        ),
                    }
                ),
                suggested_values,
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        _config_entry: RadarConfigEntry,
    ) -> OptionsFlow:
        """Return the options flow."""

        return OptionsFlow()

    @callback
    def get_schema_user_step(self) -> vol.Schema:
        """Return the schema for the user step."""

        schema: dict[object, object] = {
            vol.Required(
                CONF_NAME,
                default=self.hass.config.location_name
            ): str,

            vol.Required(
                CONF_COORDS,
                default={
                    "latitude": round(
                        self.hass.config.latitude,
                        6
                    ),
                    "longitude": round(
                        self.hass.config.longitude,
                        6
                    ),
                },
            ): selector.LocationSelector(
                selector.LocationSelectorConfig(),
            ),
         }

        if self._offer_offline:
            schema[vol.Optional(_CONTINUE_OFFLINE, default=False)] = bool
        return vol.Schema(schema)


class OptionsFlow(config_entries.OptionsFlow):
    """Handle DWD Rain Radar options."""

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Manage enabled sensor groups."""

        if user_input is not None:

            return self.async_create_entry(
                title="",
                data={
                    **self.config_entry.options,
                    CONF_SENSOR_GROUPS: user_input[
                        CONF_SENSOR_GROUPS
                    ],
                },
            )

        enabled_groups = enabled_sensor_groups(self.config_entry)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SENSOR_GROUPS,
                        default=enabled_groups,
                    ): await _sensor_group_selector(self.hass),
                }
            ),
        )
