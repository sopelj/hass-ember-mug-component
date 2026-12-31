"""Test component setup."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, patch

import pytest
from bleak.backends.device import BLEDevice
from home_assistant_bluetooth import BluetoothServiceInfoBleak
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.data_entry_flow import FlowResultType

try:
    from homeassistant.data_entry_flow import InvalidData
except ImportError:
    # Fallback for older versions of Home Assistant
    from voluptuous.error import MultipleInvalid as InvalidData

from . import MUG_SERVICE_INFO, TEST_MAC, TEST_MUG_NAME, patch_async_setup_entry

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def patch_establish_connection(*, fail_for: tuple[str, ...] = (), pair_error: type[Exception] | None = None):
    """Patch establish_connection; raise TimeoutError for addresses in fail_for, and pair_error when pairing."""
    attempted: list[str] = []
    devices: list[BLEDevice] = []
    clients: list[AsyncMock] = []

    async def _establish_connection(*, device, **_kwargs):
        attempted.append(device.address)
        devices.append(device)
        if device.address in fail_for:
            raise TimeoutError
        client = AsyncMock()
        client.pair.side_effect = pair_error
        clients.append(client)
        return client

    mock = patch(
        "custom_components.ember_mug.config_flow.establish_connection",
        side_effect=_establish_connection,
    )
    mock.attempted = attempted
    mock.devices = devices
    mock.clients = clients
    return mock


def patch_last_seen(service_info: BluetoothServiceInfoBleak | None):
    """Patch the latest sighting of a device used when retrying a discovered mug."""
    return patch(
        "custom_components.ember_mug.config_flow.async_last_service_info",
        return_value=service_info,
    )


def patch_discovered(*service_infos: BluetoothServiceInfoBleak):
    """Patch the discovered devices seen by the user step."""
    return patch(
        "custom_components.ember_mug.config_flow.async_discovered_service_info",
        return_value=list(service_infos),
    )


def make_service_info(address: str, rssi: int) -> BluetoothServiceInfoBleak:
    """Clone the test mug's service info with another address and RSSI."""
    return BluetoothServiceInfoBleak(
        **{
            **MUG_SERVICE_INFO.as_dict(),
            "address": address,
            "rssi": rssi,
            "device": BLEDevice(address, MUG_SERVICE_INFO.name, {}),
        },
    )


async def test_bluetooth_discovery(hass: HomeAssistant) -> None:
    """A discovered mug that is already in pairing mode pairs straight away, without the instructions."""
    connection = patch_establish_connection()
    with connection:
        result = await hass.config_entries.flow.async_init(
            "ember_mug",
            context={"source": SOURCE_BLUETOOTH},
            data=MUG_SERVICE_INFO,
        )

    assert connection.attempted == [TEST_MAC]
    # The pairing connection is released again
    assert len(connection.clients) == 1
    connection.clients[0].disconnect.assert_awaited_once()
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"

    with patch_async_setup_entry(), pytest.raises(InvalidData):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )
    await hass.async_block_till_done()

    with patch_async_setup_entry() as mock_setup_entry:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {
                CONF_ADDRESS: TEST_MAC,
                CONF_NAME: TEST_MUG_NAME,
            },
        )
    await hass.async_block_till_done()

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["title"] == TEST_MUG_NAME
    assert result["data"] == {
        CONF_ADDRESS: TEST_MAC,
        CONF_NAME: TEST_MUG_NAME,
    }
    assert len(mock_setup_entry.mock_calls) == 1


async def test_bluetooth_discovery_cannot_connect_then_retry(hass: HomeAssistant) -> None:
    """A discovered mug that isn't in pairing mode gets the instructions, and a retry works."""
    with patch_establish_connection(fail_for=(TEST_MAC,)), patch_last_seen(None):
        result = await hass.config_entries.flow.async_init(
            "ember_mug",
            context={"source": SOURCE_BLUETOOTH},
            data=MUG_SERVICE_INFO,
        )
        # Instructions, not an abort and not an error yet
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "pair"
        assert not result["errors"]

        # Submitting while it still isn't in pairing mode shows an error on the same step
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "pair"
    assert result["errors"] == {"base": "cannot_connect"}

    # The user puts the mug in pairing mode again and presses Submit. By now it is heard
    # through another adapter/proxy, so the retry must use that latest sighting.
    moved = make_service_info(TEST_MAC, rssi=-45)
    connection = patch_establish_connection()
    with connection, patch_last_seen(moved):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert connection.devices == [moved.device]
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"

    with patch_async_setup_entry() as mock_setup_entry:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_ADDRESS: TEST_MAC, CONF_NAME: TEST_MUG_NAME},
        )
    await hass.async_block_till_done()
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert len(mock_setup_entry.mock_calls) == 1


async def test_user_step_skips_unreachable_and_tries_strongest_first(hass: HomeAssistant) -> None:
    """A stale cached mug (RSSI -127) must not block a reachable one."""
    stale = make_service_info("11:22:33:44:55:66", rssi=-127)
    near = make_service_info("AA:BB:CC:DD:EE:01", rssi=-40)
    far = make_service_info("AA:BB:CC:DD:EE:02", rssi=-80)
    connection = patch_establish_connection(fail_for=(near.address,))
    with patch_discovered(stale, near, far), connection:
        result = await hass.config_entries.flow.async_init("ember_mug", context={"source": SOURCE_USER})
        # Pairing instructions first, nothing connected yet
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "pair"
        assert connection.attempted == []

        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})

    # Tried strongest first, skipped the unreachable one, stopped at the first that worked
    assert connection.attempted == [near.address, far.address]
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"
    assert far.address in str(result["data_schema"].schema[CONF_ADDRESS].container)


async def test_user_step_all_unreachable(hass: HomeAssistant) -> None:
    """If every candidate is unreachable, show the pairing step again with cannot_connect."""
    stale = make_service_info("11:22:33:44:55:66", rssi=-127)
    with patch_discovered(stale), patch_establish_connection(fail_for=(stale.address,)):
        result = await hass.config_entries.flow.async_init("ember_mug", context={"source": SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "pair"
    assert result["errors"] == {"base": "cannot_connect"}


async def test_user_step_no_devices(hass: HomeAssistant) -> None:
    """With no Ember devices around, abort with no_new_devices."""
    with patch_discovered(), patch_establish_connection():
        result = await hass.config_entries.flow.async_init("ember_mug", context={"source": SOURCE_USER})
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "no_new_devices"


async def test_pairing_timeout_shows_pair_step_then_retry(hass: HomeAssistant) -> None:
    """A mug that connects but never answers the pairing request can be retried."""
    timed_out = patch_establish_connection(pair_error=TimeoutError)
    with timed_out, patch_last_seen(None):
        result = await hass.config_entries.flow.async_init(
            "ember_mug",
            context={"source": SOURCE_BLUETOOTH},
            data=MUG_SERVICE_INFO,
        )
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "pair"
        assert not result["errors"]

        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "pair"
    assert result["errors"] == {"base": "cannot_connect"}
    # Every timed out attempt still releases its connection
    assert len(timed_out.clients) == 2
    for client in timed_out.clients:
        client.disconnect.assert_awaited_once()

    with patch_establish_connection(), patch_last_seen(None):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"


async def test_pairing_not_supported_by_proxy(hass: HomeAssistant) -> None:
    """ESPHome proxies older than 2024.3 can't pair; carry on, as for other pairing errors."""
    connection = patch_establish_connection(pair_error=NotImplementedError)
    with connection:
        result = await hass.config_entries.flow.async_init(
            "ember_mug",
            context={"source": SOURCE_BLUETOOTH},
            data=MUG_SERVICE_INFO,
        )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"
    connection.clients[0].disconnect.assert_awaited_once()
