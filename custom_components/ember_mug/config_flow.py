"""Add Config Flow for Ember Mug."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from bleak import BleakClient, BleakError
from bleak_retry_connector import establish_connection
from ember_mug.consts import DEVICE_SERVICE_UUIDS
from ember_mug.utils import get_model_info_from_advertiser_data
from homeassistant import config_entries
from homeassistant.components.bluetooth import async_discovered_service_info, async_last_service_info
from homeassistant.const import CONF_ADDRESS, CONF_NAME, UnitOfTemperature
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import selector
from homeassistant.util.unit_conversion import TemperatureConverter

from . import _LOGGER
from .const import (
    CONF_DEBUG,
    CONF_PRESETS,
    CONF_PRESETS_UNIT,
    CONFIG_VERSION,
    DEFAULT_PRESETS,
    DOMAIN,
    MAX_TEMP_CELSIUS,
    MIN_TEMP_CELSIUS,
)

if TYPE_CHECKING:
    from ember_mug.data import ModelInfo
    from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
    from homeassistant.data_entry_flow import FlowResult


async def _async_connect_and_pair(service_info: BluetoothServiceInfoBleak) -> bool:
    """Connect, try to pair, then disconnect. Return False if the device could not be reached or timed out."""
    try:
        client = await establish_connection(
            client_class=BleakClient,
            device=service_info.device,
            name=f"{service_info.device.address}",
        )
    except (BleakError, TimeoutError) as err:
        _LOGGER.debug("Unable to connect to %s: %s", service_info.address, err)
        return False
    try:
        # NotImplementedError: ESPHome proxies older than 2024.3 can't pair
        with contextlib.suppress(BleakError, EOFError, NotImplementedError):
            await client.pair()
    except TimeoutError as err:
        # Connected, but the device never answered the pairing request
        _LOGGER.debug("Timed out pairing with %s: %s", service_info.address, err)
        return False
    finally:
        # Release the connection (and the proxy slot) so setup can reconnect cleanly
        with contextlib.suppress(BleakError, EOFError, TimeoutError):
            await client.disconnect()
    return True


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config Flow for Ember Mug."""

    VERSION = CONFIG_VERSION

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._discovery_info: BluetoothServiceInfoBleak | None = None
        self._model_info: ModelInfo | None = None
        self._paired = False

    async def async_step_bluetooth(
        self,
        discovery_info: BluetoothServiceInfoBleak,
    ) -> FlowResult:
        """Handle the Bluetooth discovery step."""
        _LOGGER.debug("Discovered Bluetooth device: %s", discovery_info)
        await self.async_set_unique_id(discovery_info.address.replace(":", "").lower())
        self._abort_if_unique_id_configured(reload_on_update=False)

        self._discovery_info = discovery_info
        self._model_info = get_model_info_from_advertiser_data(discovery_info.advertisement)
        default_name = self._model_info.name.split("(")[0].strip() if self._model_info else "Ember Mug"
        self.context["title_placeholders"] = {
            CONF_NAME: default_name,
            CONF_ADDRESS: discovery_info.address,
        }
        # A mug is often discovered because the user just put it in pairing mode, so try
        # pairing now while that window is open. If it fails (e.g. a Mug 3, which only accepts
        # new pairings in pairing mode, isn't in it), ask the user to put it in pairing mode.
        if await _async_connect_and_pair(discovery_info):
            self._paired = True
            return await self.async_step_user()
        return await self.async_step_pair()

    def _async_candidates(self) -> list[BluetoothServiceInfoBleak]:
        """Return unconfigured Ember devices, strongest signal first."""
        current_addresses = self._async_current_ids(include_ignore=False)
        candidates = []
        for service_info in async_discovered_service_info(self.hass):
            unique_id = service_info.address.replace(":", "").lower()
            if unique_id in current_addresses:
                _LOGGER.debug("Skipping device %s which is already setup", service_info.address)
                continue
            if not set(service_info.service_uuids).intersection(DEVICE_SERVICE_UUIDS) and (
                not service_info.name or not service_info.name.startswith("Ember")
            ):
                _LOGGER.debug(
                    "Skipping unrelated device %s with services: %s",
                    service_info.name,
                    service_info.service_uuids,
                )
                continue
            candidates.append(service_info)
        # Strongest signal first, so a stale cached device (e.g. a mug with a dead
        # battery still remembered at RSSI -127) is tried last instead of first.
        return sorted(candidates, key=lambda info: info.rssi, reverse=True)

    async def async_step_pair(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Ask the user to put the mug in pairing mode, then connect and pair."""
        errors: dict[str, str] = {}
        if user_input is not None:
            # Discovered device: only that one, at its latest sighting (it may now be heard through
            # a different adapter or proxy than at discovery). Manual: every candidate, strongest first.
            if self._discovery_info:
                address = self._discovery_info.address
                candidates = [async_last_service_info(self.hass, address, connectable=True) or self._discovery_info]
            else:
                candidates = self._async_candidates()
            for service_info in candidates:
                if not await _async_connect_and_pair(service_info):
                    # Unreachable (out of range, flat battery, not in pairing mode): try the next one
                    continue
                self._discovery_info = service_info
                self._model_info = get_model_info_from_advertiser_data(service_info.advertisement)
                self._paired = True
                return await self.async_step_user()
            # Show the instructions again so the user can retry without restarting the wizard
            errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="pair", data_schema=vol.Schema({}), errors=errors)

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """First step for users."""
        errors: dict[str, str] = {}
        if user_input:
            address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(
                address.replace(":", "").lower(),
                raise_on_progress=False,
            )
            self._abort_if_unique_id_configured(reload_on_update=False)
            return self.async_create_entry(title=user_input[CONF_NAME], data=user_input)

        if not self._paired:
            if not self._discovery_info and not self._async_candidates():
                return self.async_abort(reason="no_new_devices")
            return await self.async_step_pair()

        name = self._discovery_info.name
        default_name = self._model_info.name.split("(")[0].strip() if self._model_info else name
        data_schema = vol.Schema(
            {
                vol.Required(CONF_ADDRESS): vol.In(
                    {
                        self._discovery_info.address: f"{name} ({self._discovery_info.address})",
                    },
                ),
                vol.Required(CONF_NAME, default=default_name): str,
            },
        )
        return self.async_show_form(step_id="user", data_schema=data_schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Create the OptionsFlow."""
        return OptionsFlowHandler()


class OptionsFlowHandler(config_entries.OptionsFlow):
    """Allows users to configure integration after setup."""

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Manage the options."""
        errors: dict[str, str] = {}
        presets_default = self.config_entry.options.get(CONF_PRESETS, DEFAULT_PRESETS)

        if user_input is not None:
            min_temp, max_temp = MIN_TEMP_CELSIUS, MAX_TEMP_CELSIUS
            if user_input[CONF_PRESETS_UNIT] == UnitOfTemperature.FAHRENHEIT:
                min_temp, max_temp = (
                    TemperatureConverter.convert(t, UnitOfTemperature.CELSIUS, UnitOfTemperature.FAHRENHEIT)
                    for t in [MIN_TEMP_CELSIUS, MAX_TEMP_CELSIUS]
                )
            if presets := user_input[CONF_PRESETS]:
                schema = vol.Schema(
                    {
                        str: vol.All(
                            vol.Union(float, int),
                            vol.Any(vol.Literal(0), vol.Range(min=min_temp, max=max_temp)),
                        ),
                    },
                )
                try:
                    schema(presets)
                except (vol.Invalid, vol.MultipleInvalid) as e:
                    errors[CONF_PRESETS] = str(e)
                    # Use as default to avoid clearing the field on the user they can cancel if confused
                    presets_default = presets
                else:
                    _LOGGER.debug("Got updated options: %s", user_input)
                    return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_PRESETS_UNIT,
                        default=self.config_entry.options.get(CONF_PRESETS_UNIT, UnitOfTemperature.CELSIUS),
                    ): vol.In(
                        [UnitOfTemperature.CELSIUS, UnitOfTemperature.FAHRENHEIT],
                    ),
                    vol.Required(
                        CONF_PRESETS,
                        default=presets_default,
                    ): selector.ObjectSelector(),
                    vol.Optional(CONF_DEBUG, default=self.config_entry.options.get(CONF_DEBUG, False)): cv.boolean,
                },
            ),
            errors=errors,
        )
