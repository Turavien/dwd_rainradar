"""Exercise the standalone documentation examples in Home Assistant."""

from pathlib import Path

from homeassistant.core import callback
from homeassistant.helpers.template import Template
from homeassistant.setup import async_setup_component
import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1] / "docs" / "examples"

TIMER = "sensor.example_next_precipitation_in"
ACTIVE = "binary_sensor.example_precipitation_now"
OUTLOOK = "sensor.example_outlook"
HISTORY = "sensor.example_amount_last_24_h"
FORECAST = "sensor.example_amount_next_1_h"
TYPE = "sensor.example_precipitation_type"
REQUEST = "input_boolean.example_irrigation_request"

KITCHEN = "binary_sensor.example_kitchen_window"
OFFICE = "binary_sensor.example_office_window"


def load_example(filename):
    """Read the actual published YAML, not a copied test configuration."""
    return yaml.safe_load(
        (ROOT / filename).read_text(encoding="utf-8")
    )


def set_timer(hass, value, entity_id=TIMER, unit="min"):
    """Set a countdown with its published unit."""
    hass.states.async_set(
        entity_id, value, {"unit_of_measurement": unit}
    )


def set_amount(hass, entity_id, value, unit="mm"):
    """Set a precipitation amount."""
    hass.states.async_set(
        entity_id, value, {"unit_of_measurement": unit}
    )


async def prepare_automation(hass, filename, action):
    """Load the real automation and record its requested service calls."""
    calls = []

    @callback
    def record(call):
        calls.append(dict(call.data))

    domain, service = action.split(".", 1)

    hass.services.async_register(domain, service, record)

    assert await async_setup_component(
        hass,
        "automation",
        {"automation": [load_example(filename)]},
    )

    await hass.async_block_till_done()

    # Keep physical device actions isolated even if another
    # component registered a service during automation setup.
    hass.services.async_register(domain, service, record)

    return calls


def assert_target(call, entity_id):
    """Accept HA's string or list representation of an entity target."""
    target = call["entity_id"]

    if isinstance(target, str):
        target = [target]

    assert target == [entity_id]


def test_documentation_example_files():
    """Require the documented example files and their links."""
    expected = {
        "rain_notification.yaml",
        "open_windows.yaml",
        "roof_windows.yaml",
        "awnings.yaml",
        "irrigation.yaml",
        "lawn_mower.yaml",
        "winter_notification.yaml",
        "multiple_locations.yaml",
        "weather_dashboard.yaml",
    }

    assert {path.name for path in ROOT.glob("*.yaml")} == expected

    for filename in expected:
        assert isinstance(load_example(filename), dict)

    for filename in ("README.md", "README.de.md"):
        text = (ROOT / filename).read_text(encoding="utf-8")

        for example in expected:
            assert f"]({example})" in text


async def test_rain_notification(hass):
    """Notify only when a valid countdown enters the warning window."""
    set_timer(hass, "unknown")

    calls = await prepare_automation(
        hass,
        "rain_notification.yaml",
        "persistent_notification.create",
    )

    for value, unit in (
        ("unavailable", "min"),
        ("unknown", "min"),
        ("invalid", "min"),
        ("-1", "min"),
        ("0", "min"),
        ("16", "min"),
        ("10", "h"),
    ):
        set_timer(hass, value, unit=unit)
        await hass.async_block_till_done()
        assert calls == []

    set_timer(hass, "15")
    await hass.async_block_till_done()

    assert len(calls) == 1
    assert "15 min" in calls[0]["message"]

    for value in ("14", "10", "1"):
        set_timer(hass, value)
        await hass.async_block_till_done()

    assert len(calls) == 1

    set_timer(hass, "30")
    await hass.async_block_till_done()

    set_timer(hass, "12")
    await hass.async_block_till_done()

    assert len(calls) == 2
    assert "12 min" in calls[-1]["message"]


async def test_open_window_notification(hass):
    """Require an open window and a valid precipitation countdown."""
    set_timer(hass, "30")

    hass.states.async_set(
        KITCHEN, "off", {"friendly_name": "Kitchen"}
    )
    hass.states.async_set(
        OFFICE, "unavailable", {"friendly_name": "Office"}
    )

    calls = await prepare_automation(
        hass,
        "open_windows.yaml",
        "persistent_notification.create",
    )

    set_timer(hass, "10")
    await hass.async_block_till_done()

    assert calls == []

    hass.states.async_set(
        KITCHEN, "on", {"friendly_name": "Kitchen"}
    )
    await hass.async_block_till_done()

    assert len(calls) == 1
    assert "Kitchen" in calls[0]["message"]
    assert "Office" not in calls[0]["message"]

    set_timer(hass, "9")
    await hass.async_block_till_done()

    assert len(calls) == 1

    set_timer(hass, "30")
    await hass.async_block_till_done()

    hass.states.async_set(
        OFFICE, "on", {"friendly_name": "Office"}
    )

    set_timer(hass, "12")
    await hass.async_block_till_done()

    assert len(calls) == 2
    assert "Kitchen, Office" in calls[-1]["message"]


@pytest.mark.parametrize(
    ("filename", "entity_id", "ready_state", "idle_state", "action"),
    [
        (
            "roof_windows.yaml",
            "cover.example_roof_window",
            "open",
            "closed",
            "cover.close_cover",
        ),
        (
            "awnings.yaml",
            "cover.example_awning",
            "open",
            "closed",
            "cover.close_cover",
        ),
        (
            "lawn_mower.yaml",
            "lawn_mower.example_mower",
            "mowing",
            "docked",
            "lawn_mower.dock",
        ),
    ],
)
async def test_device_control(
    hass,
    filename,
    entity_id,
    ready_state,
    idle_state,
    action,
):
    """Check forecast and active precipitation with simulated devices."""
    set_timer(hass, "30")
    hass.states.async_set(ACTIVE, "off")
    hass.states.async_set(entity_id, ready_state)

    calls = await prepare_automation(hass, filename, action)

    for value, unit in (
        ("unknown", "min"),
        ("unavailable", "min"),
        ("-1", "min"),
        ("0", "min"),
        ("16", "min"),
        ("10", "h"),
    ):
        set_timer(hass, value, unit=unit)
        await hass.async_block_till_done()
        assert calls == []

    set_timer(hass, "15")
    await hass.async_block_till_done()

    assert len(calls) == 1
    assert_target(calls[-1], entity_id)

    set_timer(hass, "5")
    await hass.async_block_till_done()

    assert len(calls) == 1

    set_timer(hass, "30")
    await hass.async_block_till_done()

    hass.states.async_set(entity_id, idle_state)
    set_timer(hass, "10")
    await hass.async_block_till_done()

    assert len(calls) == 1

    set_timer(hass, "30")
    await hass.async_block_till_done()

    hass.states.async_set(entity_id, "unavailable")
    set_timer(hass, "10")
    await hass.async_block_till_done()

    assert len(calls) == 1

    set_timer(hass, "unknown")
    await hass.async_block_till_done()

    hass.states.async_set(entity_id, ready_state)
    hass.states.async_set(ACTIVE, "on")
    await hass.async_block_till_done()

    assert len(calls) == 2
    assert_target(calls[-1], entity_id)


@pytest.mark.parametrize(
    (
        "history",
        "forecast",
        "history_unit",
        "forecast_unit",
        "outlook",
        "active",
        "allowed",
    ),
    [
        ("0", "0", "mm", "mm", "none_expected", "off", True),
        ("4.9", "0.9", "mm", "mm", "none_expected", "off", True),
        ("5", "0", "mm", "mm", "none_expected", "off", False),
        ("0", "1", "mm", "mm", "none_expected", "off", False),
        ("unknown", "0", "mm", "mm", "none_expected", "off", False),
        ("0", "unknown", "mm", "mm", "none_expected", "off", False),
        ("unavailable", "0", "mm", "mm", "none_expected", "off", False),
        ("0", "unavailable", "mm", "mm", "none_expected", "off", False),
        ("-1", "0", "mm", "mm", "none_expected", "off", False),
        ("0", "-1", "mm", "mm", "none_expected", "off", False),
        ("0", "0", "in", "mm", "none_expected", "off", False),
        ("0", "0", "mm", "in", "none_expected", "off", False),
        ("0", "0", "mm", "mm", "expected", "off", False),
        ("0", "0", "mm", "mm", "active", "off", False),
        ("0", "0", "mm", "mm", "unknown", "off", False),
        ("0", "0", "mm", "mm", "unavailable", "off", False),
        ("0", "0", "mm", "mm", "none_expected", "on", False),
        ("0", "0", "mm", "mm", "none_expected", "unknown", False),
        ("0", "0", "mm", "mm", "none_expected", "unavailable", False),
    ],
)
async def test_irrigation_permission(
    hass,
    history,
    forecast,
    history_unit,
    forecast_unit,
    outlook,
    active,
    allowed,
):
    """Never infer dry conditions from missing or invalid values."""
    hass.states.async_set(REQUEST, "off")
    hass.states.async_set(OUTLOOK, outlook)
    hass.states.async_set(ACTIVE, active)

    set_amount(hass, HISTORY, history, history_unit)
    set_amount(hass, FORECAST, forecast, forecast_unit)

    calls = await prepare_automation(
        hass, "irrigation.yaml", "script.turn_on"
    )

    assert calls == []

    hass.states.async_set(REQUEST, "on")
    await hass.async_block_till_done()

    assert len(calls) == int(allowed)

    if allowed:
        assert_target(calls[0], "script.example_irrigation_cycle")


async def test_winter_notification(hass):
    """Use actual precipitation classification options."""
    hass.states.async_set(TYPE, "unknown")

    calls = await prepare_automation(
        hass,
        "winter_notification.yaml",
        "persistent_notification.create",
    )

    for value in (
        "unavailable",
        "no_precipitation",
        "rain",
        "no_precipitation_type",
        "no_precipitation_detected",
    ):
        hass.states.async_set(TYPE, value)
        await hass.async_block_till_done()
        assert calls == []

    for index, (value, label) in enumerate(
        [
            ("snow", "Snow"),
            ("rain_and_snow", "Rain and snow"),
            ("freezing_rain", "Freezing rain"),
            ("freezing_drizzle", "Freezing drizzle"),
        ],
        start=1,
    ):
        hass.states.async_set(TYPE, value)
        await hass.async_block_till_done()

        assert len(calls) == index
        assert label in calls[-1]["message"]

    hass.states.async_set(
        TYPE, "freezing_drizzle", {"test": True}
    )
    await hass.async_block_till_done()

    assert len(calls) == 4


async def test_multiple_locations(hass):
    """Each location has its own forecast trigger."""
    home = "sensor.example_home_next_precipitation_in"
    work = "sensor.example_work_next_precipitation_in"

    set_timer(hass, "30", home)
    set_timer(hass, "30", work)

    calls = await prepare_automation(
        hass,
        "multiple_locations.yaml",
        "persistent_notification.create",
    )

    set_timer(hass, "12", home)
    await hass.async_block_till_done()

    assert len(calls) == 1
    assert "Home:" in calls[-1]["message"]
    assert "12 min" in calls[-1]["message"]

    set_timer(hass, "8", work)
    await hass.async_block_till_done()

    assert len(calls) == 2
    assert "Work:" in calls[-1]["message"]
    assert "8 min" in calls[-1]["message"]

    set_timer(hass, "5", home)
    set_timer(hass, "4", work)
    await hass.async_block_till_done()

    assert len(calls) == 2

    set_timer(hass, "unknown", home)
    await hass.async_block_till_done()

    set_timer(hass, "10", home)
    await hass.async_block_till_done()

    assert len(calls) == 3
    assert "Home:" in calls[-1]["message"]


@pytest.mark.parametrize(
    ("outlook", "minutes", "unit", "expected"),
    [
        ("active", "0", "min", "Precipitation now"),
        ("none_expected", "unknown", "min", "No precipitation expected"),
        ("expected", "12", "min", "In 12 min"),
        (
            "expected", "unknown", "min",
            "Precipitation expected, start time unknown",
        ),
        (
            "expected", "unavailable", "min",
            "Precipitation expected, start time unknown",
        ),
        (
            "expected", "12", "h",
            "Precipitation expected, start time unknown",
        ),
        ("unknown", "unknown", "min", "Unknown"),
        ("unavailable", "unavailable", "min", "Unavailable"),
    ],
)
async def test_weather_dashboard(
    hass, outlook, minutes, unit, expected
):
    """Render the published card and preserve missing data semantics."""
    card = load_example("weather_dashboard.yaml")

    assert card["type"] == "markdown"

    hass.states.async_set(OUTLOOK, outlook)
    set_timer(hass, minutes, unit=unit)

    set_amount(hass, HISTORY, "2.5")
    set_amount(hass, FORECAST, "unknown")
    set_amount(
        hass,
        "sensor.example_current_intensity",
        "unavailable",
        "mm/h",
    )

    template = Template(card["content"], hass)

    result = template.async_render(parse_result=False)

    assert expected in result
    assert "**Last 24 hours:** 2.5 mm" in result
    assert "**Next hour:** Unknown" in result
    assert "**Current intensity:** Unavailable" in result

    set_amount(hass, HISTORY, "-1")
    set_amount(hass, FORECAST, "2", "in")

    result = template.async_render(parse_result=False)

    assert "**Last 24 hours:** Unknown" in result
    assert "**Next hour:** Unknown" in result


@pytest.mark.parametrize(
    "path",
    sorted(ROOT.parents[1].glob("README*.md")),
    ids=lambda path: path.name,
)
def test_main_readme_marketplace_and_examples(path):
    """Keep installation links and example documentation discoverable."""
    text = path.read_text(encoding="utf-8")

    download_url = (
        "https://my.home-assistant.io/redirect/"
        "hacs_repository/?owner=Turavien"
        "&repository=dwd_rainradar&category=integration"
    )

    setup_url = (
        "https://my.home-assistant.io/redirect/"
        "config_flow_start/?domain=dwd_rainradar"
    )

    marker_start = "<!-- ha-marketplace:exclude-start -->"
    marker_end = "<!-- ha-marketplace:exclude-end -->"

    assert text.count(download_url) == 1
    assert text.count(setup_url) == 1
    assert text.count(marker_start) == 1
    assert text.count(marker_end) == 1

    before, remainder = text.split(marker_start)
    excluded, after = remainder.split(marker_end)

    badge = excluded.strip().splitlines()

    assert len(badge) == 1
    assert badge[0].startswith("[![")
    assert "/badges/hacs_repository.svg" in badge[0]
    assert badge[0].endswith(f"]({download_url})")

    assert setup_url not in before
    assert setup_url not in excluded
    assert setup_url in after

    guide = (
        "README.de.md"
        if path.name == "README.de.md"
        else "README.md"
    )

    assert (ROOT / guide).is_file()

    guide_url = (
        "https://github.com/Turavien/dwd_rainradar/"
        f"blob/main/docs/examples/{guide}"
    )

    assert text.count(guide_url) == 1

    lines = text.splitlines()

    headings = [
        index
        for index, line in enumerate(lines)
        if line.startswith("## ")
    ]

    links = [
        index
        for index, line in enumerate(lines)
        if line.endswith(f"]({guide_url})")
    ]

    assert len(headings) >= 3
    assert len(links) == 1
    assert headings[0] < links[0] < headings[1]

    assert lines[links[0]].startswith("[")
