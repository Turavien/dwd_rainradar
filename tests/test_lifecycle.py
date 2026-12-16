"""Test DWD Rain Radar config-entry lifecycle."""

import asyncio
from pathlib import Path
from unittest.mock import (
    AsyncMock,
    MagicMock,
    patch,
)

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import issue_registry as ir

from custom_components.dwd_rainradar import (
    MyData,
    async_setup_entry,
    async_unload_entry,
    update_listener,
)
from custom_components.dwd_rainradar.const import (
    DOMAIN,
    PLATFORMS,
)
from custom_components.dwd_rainradar.engine import Engine


async def test_setup_entry_creates_shared_engine(
    hass: HomeAssistant,
) -> None:
    """Test setup creates and stores one shared engine."""

    entry = MagicMock()
    entry.entry_id = "test-entry-id"

    engine = MagicMock(
        spec=Engine,
    )

    coordinator = MagicMock()

    coordinator.async_config_entry_first_refresh = (
        AsyncMock()
    )

    unload_callback = MagicMock()

    entry.add_update_listener.return_value = (
        unload_callback
    )

    with (
        patch(
            "custom_components.dwd_rainradar."
            "async_remove_disabled_entities",
            new_callable=AsyncMock,
        ) as remove_disabled,
        patch(
            "custom_components.dwd_rainradar.Engine",
            return_value=engine,
        ) as engine_class,
        patch(
            "custom_components.dwd_rainradar."
            "UpdateCoordinator",
            return_value=coordinator,
        ) as coordinator_class,
        patch.object(
            hass.config_entries,
            "async_forward_entry_setups",
            new=AsyncMock(),
        ) as forward_setups,
    ):
        assert await async_setup_entry(
            hass,
            entry,
        )

    remove_disabled.assert_awaited_once_with(
        hass,
        entry,
    )

    engine_class.assert_called_once_with(
        hass,
    )

    coordinator_class.assert_called_once_with(
        hass,
        entry,
        engine,
    )

    coordinator.async_config_entry_first_refresh.assert_awaited_once_with()

    coordinator.unregister_engine.assert_not_called()

    assert hass.data[
        DOMAIN
    ][
        "engine"
    ] is engine

    assert entry.runtime_data == MyData(
        coordinator,
    )

    entry.add_update_listener.assert_called_once_with(
        update_listener,
    )

    entry.async_on_unload.assert_called_once_with(
        unload_callback,
    )

    forward_setups.assert_awaited_once_with(
        entry,
        PLATFORMS,
    )


async def test_setup_entry_reuses_shared_engine(
    hass: HomeAssistant,
) -> None:
    """Test additional entries reuse the existing engine."""

    entry = MagicMock()

    engine = MagicMock(
        spec=Engine,
    )

    hass.data[
        DOMAIN
    ] = {
        "engine": engine,
    }

    coordinator = MagicMock()

    coordinator.async_config_entry_first_refresh = (
        AsyncMock()
    )

    with (
        patch(
            "custom_components.dwd_rainradar."
            "async_remove_disabled_entities",
            new_callable=AsyncMock,
        ),
        patch(
            "custom_components.dwd_rainradar.Engine",
        ) as engine_class,
        patch(
            "custom_components.dwd_rainradar."
            "UpdateCoordinator",
            return_value=coordinator,
        ),
        patch.object(
            hass.config_entries,
            "async_forward_entry_setups",
            new=AsyncMock(),
        ),
    ):
        assert await async_setup_entry(
            hass,
            entry,
        )

    engine_class.assert_not_called()


async def test_setup_entry_unregisters_after_failed_first_refresh(
    hass: HomeAssistant,
) -> None:
    """Test failed first refresh unregisters the coordinator."""

    entry = MagicMock()

    engine = MagicMock(
        spec=Engine,
    )

    coordinator = MagicMock()

    coordinator.async_config_entry_first_refresh = (
        AsyncMock(
            side_effect=RuntimeError(
                "first refresh failed"
            )
        )
    )

    with (
        patch(
            "custom_components.dwd_rainradar."
            "async_remove_disabled_entities",
            new_callable=AsyncMock,
        ),
        patch(
            "custom_components.dwd_rainradar.Engine",
            return_value=engine,
        ),
        patch(
            "custom_components.dwd_rainradar."
            "UpdateCoordinator",
            return_value=coordinator,
        ),
    ):
        with pytest.raises(
            RuntimeError,
            match="first refresh failed",
        ):
            await async_setup_entry(
                hass,
                entry,
            )

    coordinator.unregister_engine.assert_called_once_with()


async def test_update_listener_reloads_entry(
    hass: HomeAssistant,
) -> None:
    """Test config-entry updates trigger one reload."""

    entry = MagicMock()
    entry.entry_id = "test-entry-id"

    with patch.object(
        hass.config_entries,
        "async_reload",
        new=AsyncMock(
            return_value=True,
        ),
    ) as reload_entry:

        await update_listener(
            hass,
            entry,
        )

    reload_entry.assert_awaited_once_with(
        "test-entry-id",
    )


async def test_unload_entry_failure_keeps_runtime_registered(
    hass: HomeAssistant,
) -> None:
    """Test failed platform unload keeps runtime registrations."""

    entry = MagicMock()

    coordinator = MagicMock()

    entry.runtime_data = MyData(
        coordinator,
    )

    with patch.object(
        hass.config_entries,
        "async_unload_platforms",
        new=AsyncMock(
            return_value=False,
        ),
    ):

        assert not await async_unload_entry(
            hass,
            entry,
        )

    coordinator.unregister_engine.assert_not_called()


async def test_unload_last_entry_shuts_down_shared_engine(
    hass: HomeAssistant,
) -> None:
    """Test unloading the last entry shuts down the shared engine."""

    entry = MagicMock()

    coordinator = MagicMock()

    entry.runtime_data = MyData(
        coordinator,
    )

    engine = object.__new__(
        Engine,
    )

    engine._grid_cell_references = {}
    engine.async_shutdown = AsyncMock()

    hass.data[
        DOMAIN
    ] = {
        "engine": engine,
    }

    with (
        patch.object(
            hass.config_entries,
            "async_unload_platforms",
            new=AsyncMock(
                return_value=True,
            ),
        ),
        patch.object(
            hass.config_entries,
            "async_loaded_entries",
            return_value=[],
        ),
    ):
        assert await async_unload_entry(
            hass,
            entry,
        )

    coordinator.unregister_engine.assert_called_once_with()

    engine.async_shutdown.assert_awaited_once_with()

    assert DOMAIN not in hass.data

async def test_migration_gates_parallel_entries(hass: HomeAssistant) -> None:
    """Both entries wait for the same migration before creating an engine."""
    pending = hass.loop.create_future()
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock()
    with (
        patch("custom_components.dwd_rainradar.async_remove_disabled_entities", new_callable=AsyncMock),
        patch.object(hass, "async_add_executor_job", return_value=pending) as submit,
        patch("custom_components.dwd_rainradar.Engine") as engine,
        patch("custom_components.dwd_rainradar.UpdateCoordinator", return_value=coordinator),
        patch.object(hass.config_entries, "async_forward_entry_setups", new_callable=AsyncMock),
    ):
        entries = [asyncio.create_task(async_setup_entry(hass, MagicMock())) for _ in range(2)]
        await asyncio.sleep(0)
        submit.assert_called_once()
        engine.assert_not_called()
        pending.set_result(None)
        assert all(await asyncio.gather(*entries))
        engine.assert_called_once_with(hass)


async def test_migration_error_is_retryable(hass: HomeAssistant, tmp_path: Path) -> None:
    """An on-disk conflict blocks startup and a later attempt checks again."""
    hass.config.config_dir = str(tmp_path)
    source = tmp_path / DOMAIN
    source.write_text("conflict")
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock()
    with (
        patch("custom_components.dwd_rainradar.async_remove_disabled_entities", new_callable=AsyncMock),
        patch("custom_components.dwd_rainradar.Engine") as engine,
        patch("custom_components.dwd_rainradar.UpdateCoordinator", return_value=coordinator),
        patch.object(hass.config_entries, "async_forward_entry_setups", new_callable=AsyncMock),
    ):
        with pytest.raises(ConfigEntryNotReady) as raised:
            await async_setup_entry(hass, MagicMock())
        engine.assert_not_called()
        assert raised.value.translation_key == "archive_migration_failed"
        assert "archive directory" in raised.value.translation_placeholders["reason"]
        issue = ir.async_get(hass).async_get_issue(DOMAIN, "archive_migration_conflict")
        assert issue.severity == ir.IssueSeverity.ERROR
        assert str(source) in issue.translation_placeholders["reason"]
        assert source.read_text() == "conflict"
        source.unlink()
        assert await async_setup_entry(hass, MagicMock())
        engine.assert_called_once_with(hass)
        assert ir.async_get(hass).async_get_issue(DOMAIN, "archive_migration_conflict") is None


@pytest.mark.parametrize("conflict", ["rs", "rw"])
async def test_nested_archive_repair_path(hass: HomeAssistant, tmp_path: Path, conflict: str) -> None:
    """Identify the conflicting product in both HA diagnostics, preserving both trees."""
    hass.config.config_dir = str(tmp_path)
    files = {}
    for product in ("rs", "rw"):
        for root in (tmp_path, tmp_path / ".cache"):
            path = root / DOMAIN / product / "metadata.json"
            path.parent.mkdir(parents=True)
            files[path] = b"new" if product == conflict and root != tmp_path else b"old"
            path.write_bytes(files[path])
    with (
        patch("custom_components.dwd_rainradar.async_remove_disabled_entities", new_callable=AsyncMock),
        patch("custom_components.dwd_rainradar.Engine") as engine,
        pytest.raises(ConfigEntryNotReady) as raised,
    ):
        await async_setup_entry(hass, MagicMock())
    engine.assert_not_called()
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "archive_migration_conflict")
    assert issue.severity == ir.IssueSeverity.ERROR
    assert raised.value.translation_key == "archive_migration_failed"
    assert all(path.read_bytes() == data for path, data in files.items())
    reason = f"Archive files differ: {conflict}/metadata.json"
    assert issue.translation_placeholders["reason"] == reason, "missing nested conflict path"
    assert raised.value.translation_placeholders["reason"] == reason


async def test_temporary_migration_error_has_no_repair(hass):
    def unavailable(config_dir):
        raise OSError("I/O error")

    with (
        patch("custom_components.dwd_rainradar.async_remove_disabled_entities", new_callable=AsyncMock),
        patch("custom_components.dwd_rainradar.migrate_archive", new=unavailable),
        pytest.raises(ConfigEntryNotReady),
    ):
        await async_setup_entry(hass, MagicMock())
    assert ir.async_get(hass).async_get_issue(DOMAIN, "archive_migration_conflict") is None


async def test_unload_keeps_engine_for_entry_still_setting_up(hass):
    engine = Engine(hass)
    engine.register_grid_cell((1, 2))
    hass.data[DOMAIN] = {"engine": engine}
    entry = MagicMock()
    with (
        patch.object(engine, "async_shutdown", new_callable=AsyncMock) as shutdown,
        patch.object(hass.config_entries, "async_unload_platforms", new=AsyncMock(return_value=True)),
    ):
        assert await async_unload_entry(hass, entry)
        shutdown.assert_not_awaited()
        assert hass.data[DOMAIN]["engine"] is engine


@pytest.mark.parametrize("other_location", [False, True])
async def test_platform_setup_failure_unregisters_coordinator(hass, other_location):
    entry = MagicMock()
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock()
    engine = Engine(hass)
    if other_location:
        engine.register_grid_cell((1, 2))
    hass.data[DOMAIN] = {"engine": engine}
    with (
        patch.object(engine, "async_shutdown", new_callable=AsyncMock) as shutdown,
        patch("custom_components.dwd_rainradar.async_remove_disabled_entities", new_callable=AsyncMock),
        patch("custom_components.dwd_rainradar.UpdateCoordinator", return_value=coordinator),
        patch.object(hass.config_entries, "async_forward_entry_setups", side_effect=RuntimeError("platform")),
        pytest.raises(RuntimeError, match="platform"),
    ):
        await async_setup_entry(hass, entry)
    coordinator.unregister_engine.assert_called_once_with()
    if other_location:
        assert hass.data[DOMAIN]["engine"] is engine
        shutdown.assert_not_awaited()
    else:
        assert "engine" not in hass.data[DOMAIN]
        shutdown.assert_awaited_once_with()


async def test_failed_migration_is_shared_by_parallel_entries(hass: HomeAssistant) -> None:
    """Both waiting entries fail cleanly and the migration can be retried."""
    pending = hass.loop.create_future()
    coordinator = MagicMock()
    coordinator.async_config_entry_first_refresh = AsyncMock()
    with (
        patch("custom_components.dwd_rainradar.async_remove_disabled_entities", new_callable=AsyncMock),
        patch.object(hass, "async_add_executor_job", return_value=pending) as submit,
        patch("custom_components.dwd_rainradar.Engine") as engine,
        patch("custom_components.dwd_rainradar.UpdateCoordinator", return_value=coordinator),
        patch.object(hass.config_entries, "async_forward_entry_setups", new_callable=AsyncMock),
    ):
        entries = [asyncio.create_task(async_setup_entry(hass, MagicMock())) for _ in range(2)]
        await asyncio.sleep(0)
        submit.assert_called_once()
        pending.set_exception(OSError("I/O error"))
        results = await asyncio.gather(*entries, return_exceptions=True)

        for result in results:
            assert isinstance(result, ConfigEntryNotReady)
            assert result.translation_key == "archive_migration_failed"
            assert result.translation_placeholders == {"reason": "I/O error"}
        engine.assert_not_called()
        assert "archive_migration" not in hass.data[DOMAIN]
        assert "engine" not in hass.data[DOMAIN]

        retry = hass.loop.create_future()
        retry.set_result(None)
        submit.return_value = retry
        assert await async_setup_entry(hass, MagicMock())
        assert submit.call_count == 2
        engine.assert_called_once_with(hass)
