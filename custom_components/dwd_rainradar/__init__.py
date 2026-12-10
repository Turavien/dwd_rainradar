"""DWD Rain Radar integration."""

# Derived in part from DWD Precipitation by Hoffmann77.
# Substantially modified for DWD Rain Radar by Turavien, 2026.
# SPDX-License-Identifier: Apache-2.0

import asyncio
import logging
from pathlib import Path

from .runtime import MyData, RadarConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import issue_registry as ir

from .cache_migration import ArchiveConflictError, migrate_archive
from .coordinator import UpdateCoordinator
from .engine import Engine
from .const import (
    CONF_SENSOR_GROUPS,
    DEFAULT_SENSOR_GROUPS,
    SENSOR_GROUP_TYPE,
    DOMAIN,
    PLATFORMS,
)
from .registry import (
    async_remove_disabled_entities,
)
from .radar import get_dwd_grid_cell

_LOGGER = logging.getLogger(__name__)

_ARCHIVE_ISSUE = "archive_migration_conflict"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RadarConfigEntry,
) -> bool:
    """Set up DWD Rain Radar from a config entry."""

    await async_remove_disabled_entities(
        hass,
        entry,
    )

    domain_data = hass.data.setdefault(
        DOMAIN,
        {},
    )

    engine = domain_data.get(
        "engine",
    )

    if engine is None:
        migration = domain_data.get("archive_migration")
        if migration is None:
            migration = hass.async_add_executor_job(
                migrate_archive, Path(hass.config.config_dir)
            )
            domain_data["archive_migration"] = migration
        try:
            await asyncio.shield(migration)
        except OSError as err:
            if domain_data.get("archive_migration") is migration:
                domain_data.pop("archive_migration")
                if isinstance(err, ArchiveConflictError):
                    ir.async_create_issue(
                        hass, DOMAIN, _ARCHIVE_ISSUE,
                        is_fixable=False,
                        severity=ir.IssueSeverity.ERROR,
                        translation_key=_ARCHIVE_ISSUE,
                        translation_placeholders={"reason": str(err)},
                    )
            raise ConfigEntryNotReady(
                translation_domain=DOMAIN,
                translation_key="archive_migration_failed",
                translation_placeholders={"reason": str(err)},
            ) from err
        engine = domain_data.get("engine")

    if engine is None:
        ir.async_delete_issue(hass, DOMAIN, _ARCHIVE_ISSUE)
        engine = Engine(
            hass,
        )

        domain_data[
            "engine"
        ] = engine

    coordinator = UpdateCoordinator(
        hass,
        entry,
        engine,
    )

    try:
        await coordinator.async_config_entry_first_refresh()
        entry.runtime_data = MyData(coordinator)
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except BaseException:
        coordinator.unregister_engine()
        if not engine.has_registered_cells:
            # Setups waiting for archive migration still share this dictionary.
            domain_data.pop("engine")
            await engine.async_shutdown()
        raise

    entry.async_on_unload(entry.add_update_listener(update_listener))
    return True


async def async_migrate_entry(
    hass: HomeAssistant,
    entry: RadarConfigEntry,
) -> bool:
    """Migrate old config entries."""

    if entry.version != 1:
        return False
    if entry.minor_version >= 7:
        return True

    data = dict(entry.data)
    options = dict(entry.options)

    if entry.minor_version < 6:
        previous = data.pop(CONF_SENSOR_GROUPS, DEFAULT_SENSOR_GROUPS)
        groups = list(options.get(CONF_SENSOR_GROUPS, previous))
        if SENSOR_GROUP_TYPE not in groups:
            groups.append(SENSOR_GROUP_TYPE)
        options[CONF_SENSOR_GROUPS] = groups

    try:
        data["grid_cell"] = get_dwd_grid_cell(
            float(data["latitude"]),
            float(data["longitude"]),
        )
    except (KeyError, TypeError, ValueError, OverflowError):
        _LOGGER.error(
            "Cannot migrate radar location %s: invalid coordinates or location outside DWD grid",
            entry.title,
        )
        return False

    hass.config_entries.async_update_entry(
        entry,
        data=data,
        options=options,
        unique_id=None if entry.minor_version < 5 else entry.unique_id,
        minor_version=7,
    )

    return True


async def update_listener(
    hass: HomeAssistant,
    entry: RadarConfigEntry,
) -> None:
    """Handle config entry updates."""

    await hass.config_entries.async_reload(
        entry.entry_id,
    )


async def async_unload_entry(
    hass: HomeAssistant,
    entry: RadarConfigEntry,
) -> bool:
    """Unload the config entry."""

    unloaded = await hass.config_entries.async_unload_platforms(
        entry,
        PLATFORMS,
    )

    if not unloaded:
        return False

    runtime_data: MyData = entry.runtime_data

    runtime_data.coordinator.unregister_engine()

    engine: Engine = hass.data[DOMAIN]["engine"]
    if not engine.has_registered_cells:
        # A new setup may start while shutdown awaits the old background tasks.
        hass.data.pop(DOMAIN)
        await engine.async_shutdown()

    return True
