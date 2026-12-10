"""Test config-entry migration for DWD Rain Radar."""

import pytest

from homeassistant.core import HomeAssistant

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dwd_rainradar import async_migrate_entry
from custom_components.dwd_rainradar.const import (
    CONF_SENSOR_GROUPS,
    DEFAULT_SENSOR_GROUPS,
    DOMAIN,
    SENSOR_GROUP_CURRENT,
    SENSOR_GROUP_EVENT,
    SENSOR_GROUP_TYPE,
)


async def test_migrate_minor_4_sensor_groups_to_options(
    hass: HomeAssistant,
) -> None:
    """Test migration of sensor groups from data to options."""

    selected_groups = [
        SENSOR_GROUP_CURRENT,
        SENSOR_GROUP_EVENT,
    ]

    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=4,
        data={
            "name": "Test",
            "latitude": 52.52,
            "longitude": 13.405,
            "grid_cell": (416, 784),
            CONF_SENSOR_GROUPS: selected_groups,
        },
    )
    entry.add_to_hass(hass)

    assert await async_migrate_entry(
        hass,
        entry,
    )

    assert entry.minor_version == 7
    assert entry.data["grid_cell"] == (416, 784)
    assert CONF_SENSOR_GROUPS not in entry.data
    assert entry.options[CONF_SENSOR_GROUPS] == [*selected_groups, SENSOR_GROUP_TYPE]


async def test_migrate_old_entry_adds_default_groups(
    hass: HomeAssistant,
) -> None:
    """Test migration of an old entry without sensor groups."""

    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=1,
        data={
            "name": "Test",
            "latitude": 52.52,
            "longitude": 13.405,
            "grid_cell": (416, 784),
        },
    )
    entry.add_to_hass(hass)

    assert await async_migrate_entry(
        hass,
        entry,
    )

    assert entry.minor_version == 7
    assert entry.data["grid_cell"] == (416, 784)
    assert CONF_SENSOR_GROUPS not in entry.data
    assert entry.options[CONF_SENSOR_GROUPS] == DEFAULT_SENSOR_GROUPS


async def test_migration_preserves_existing_options(
    hass: HomeAssistant,
) -> None:
    """Test that existing options take precedence during migration."""

    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=4,
        data={
            "name": "Test",
            "latitude": 52.52,
            "longitude": 13.405,
            "grid_cell": (416, 784),
            CONF_SENSOR_GROUPS: [SENSOR_GROUP_CURRENT],
        },
        options={
            CONF_SENSOR_GROUPS: [SENSOR_GROUP_EVENT],
        },
    )
    entry.add_to_hass(hass)

    assert await async_migrate_entry(
        hass,
        entry,
    )

    assert entry.minor_version == 7
    assert entry.data["grid_cell"] == (416, 784)
    assert CONF_SENSOR_GROUPS not in entry.data
    assert entry.options[CONF_SENSOR_GROUPS] == [SENSOR_GROUP_EVENT, SENSOR_GROUP_TYPE]


async def test_config_entry_setup_runs_migration(
    hass: HomeAssistant,
    mock_setup_entry,
) -> None:
    """Test Home Assistant migrates the entry before setup."""

    selected_groups = [
        SENSOR_GROUP_CURRENT,
        SENSOR_GROUP_EVENT,
    ]

    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=4,
        title="Test",
        data={
            "name": "Test",
            "latitude": 52.52,
            "longitude": 13.405,
            "grid_cell": (416, 784),
            CONF_SENSOR_GROUPS: selected_groups,
        },
    )
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(
        entry.entry_id,
    )

    await hass.async_block_till_done()

    assert entry.minor_version == 7
    assert entry.data["grid_cell"] == (416, 784)

    assert CONF_SENSOR_GROUPS not in entry.data

    assert entry.options[
        CONF_SENSOR_GROUPS
    ] == [*selected_groups, SENSOR_GROUP_TYPE]

    mock_setup_entry.assert_awaited_once_with(
        hass,
        entry,
    )


async def test_hymec_upgrade_is_once_per_entry(hass: HomeAssistant) -> None:
    """Preserve explicit selections, unrelated options and a subsequent opt-out."""
    for selected in ([], [SENSOR_GROUP_EVENT], [SENSOR_GROUP_TYPE]):
        entry = MockConfigEntry(
            domain=DOMAIN, version=1, minor_version=5, unique_id="id-" + str(len(hass.config_entries.async_entries(DOMAIN))),
            data={
                "name": "Test",
                "latitude": 52.52,
                "longitude": 13.405,
                "grid_cell": (416, 784),
            },
            options={CONF_SENSOR_GROUPS: selected, "other": 123},
        )
        entry.add_to_hass(hass)
        unique_id = entry.unique_id
        assert await async_migrate_entry(hass, entry)
        assert entry.unique_id == unique_id
        assert entry.options == {
            CONF_SENSOR_GROUPS: list(dict.fromkeys([*selected, SENSOR_GROUP_TYPE])), "other": 123,
        }
        hass.config_entries.async_update_entry(entry, options={CONF_SENSOR_GROUPS: []})
        assert await async_migrate_entry(hass, entry)
        assert entry.options[CONF_SENSOR_GROUPS] == []


async def test_future_major_is_preserved(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, version=2, minor_version=1)
    entry.add_to_hass(hass)
    assert not await async_migrate_entry(hass, entry)
    assert (entry.version, entry.minor_version) == (2, 1)


@pytest.mark.parametrize(
    ("latitude", "longitude", "old_cell", "new_cell"),
    [
        (52.52, 13.405, (416, 784), (416, 784)),
        (48.137, 11.575, (935, 669), (936, 669)),
    ],
)
async def test_minor_6_migrates_grid_before_setup(
    hass: HomeAssistant,
    mock_setup_entry,
    latitude,
    longitude,
    old_cell,
    new_cell,
) -> None:
    """Correct persisted cells before setup without resetting user options."""

    data = {
        "name": "Test",
        "latitude": latitude,
        "longitude": longitude,
        "grid_cell": old_cell,
        "other_data": "preserved",
    }

    options = {
        CONF_SENSOR_GROUPS: [SENSOR_GROUP_EVENT],
        "other": 123,
    }

    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=6,
        title="Test",
        unique_id="existing-location",
        data=data,
        options=options,
    )
    entry.add_to_hass(hass)
    entry_id = entry.entry_id

    assert await hass.config_entries.async_setup(entry_id)
    await hass.async_block_till_done()

    assert entry.entry_id == entry_id
    assert entry.title == "Test"
    assert entry.unique_id == "existing-location"
    assert entry.minor_version == 7
    assert entry.data == {**data, "grid_cell": new_cell}
    assert entry.options == options
    assert SENSOR_GROUP_TYPE not in entry.options[CONF_SENSOR_GROUPS]

    mock_setup_entry.assert_awaited_once_with(hass, entry)

    assert await async_migrate_entry(hass, entry)
    assert entry.data == {**data, "grid_cell": new_cell}
    assert entry.options == options


@pytest.mark.parametrize(
    "coordinates",
    [
        {"latitude": 0.0, "longitude": 0.0},
        {"latitude": None, "longitude": 13.405},
        {"longitude": 13.405},
        {"latitude": "invalid", "longitude": 13.405},
    ],
)
async def test_invalid_grid_migration_preserves_entry(
    hass: HomeAssistant,
    caplog,
    coordinates,
) -> None:
    """Reject invalid locations without partially migrating their data."""

    data = {
        "name": "Test",
        "grid_cell": (416, 784),
        **coordinates,
    }

    options = {
        CONF_SENSOR_GROUPS: [SENSOR_GROUP_EVENT],
    }

    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=6,
        title="Test",
        unique_id="existing-location",
        data=data,
        options=options,
    )
    entry.add_to_hass(hass)

    assert not await async_migrate_entry(hass, entry)
    assert entry.version == 1
    assert entry.minor_version == 6
    assert entry.unique_id == "existing-location"
    assert entry.data == data
    assert entry.options == options
    assert "Cannot migrate radar location" in caplog.text


async def test_future_minor_is_preserved(
    hass: HomeAssistant,
) -> None:
    """Do not overwrite a newer minor configuration schema."""

    entry = MockConfigEntry(
        domain=DOMAIN,
        version=1,
        minor_version=8,
        data={"future_data": True},
    )
    entry.add_to_hass(hass)

    assert await async_migrate_entry(hass, entry)
    assert entry.minor_version == 8
    assert entry.data == {"future_data": True}
