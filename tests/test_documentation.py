"""Exercise the examples in both READMEs with Home Assistant."""

import json
from pathlib import Path
import re

from homeassistant.components import persistent_notification
from homeassistant.core import callback
from homeassistant.helpers.template import Template
from homeassistant.setup import async_setup_component
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
TRANSLATIONS = ROOT / "custom_components" / "dwd_rainradar" / "translations"


def _placeholders(tree):
    """Compare message keys and their interpolation parameters recursively."""
    if isinstance(tree, dict):
        return {key: _placeholders(value) for key, value in tree.items()}
    return sorted(re.findall(r"{\w+}", tree))


def test_translation_keys_and_placeholders_match():
    en, de = (json.loads((TRANSLATIONS / f"{lang}.json").read_text()) for lang in ("en", "de"))
    assert _placeholders(en) == _placeholders(de)


def _examples(documentation):
    """Load the examples exactly as pasted into the Home Assistant editors."""
    return [yaml.safe_load(block) for block in re.findall(r"```yaml\n(.*?)```", documentation, re.S)]


@pytest.mark.parametrize(("lang", "filename", "now", "dry", "expected", "unknown", "unavailable"), [
    ("de", "README.de.md", "Jetzt", "Kein Niederschlag erwartet", "Niederschlag erwartet", "Unbekannt", "Nicht verfügbar"),
    ("en", "README.md", "Now", "No precipitation expected", "Precipitation expected", "Unknown", "Unavailable"),
])
async def test_documented_entity_names_and_dashboard(hass, lang, filename, now, dry, expected, unknown, unavailable):
    documentation = (ROOT / filename).read_text()
    entities = json.loads((TRANSLATIONS / f"{lang}.json").read_text())["entity"]
    bullets = [line[2:] for line in documentation.splitlines() if line.startswith("* ")]
    for platform in entities.values():
        for entity in platform.values():
            name = entity["name"]
            assert any(line == name or line.startswith((name + " [", name + " (")) for line in bullets)

    card, _, _ = _examples(documentation)
    assert card["type"] == "markdown"
    template = Template(card["content"], hass)
    outlook, timer = re.findall(r"'(sensor\.[a-z_]+)'", card["content"])
    for outlook_state, time, label in (
        ("active", "0", now),
        ("expected", "15", "In 15 min"),
        ("none_expected", "unknown", dry),
        ("expected", "unknown", expected),
        ("expected", "unavailable", expected),
        ("unknown", "unknown", unknown),
        ("unavailable", "unavailable", unavailable),
    ):
        hass.states.async_set(outlook, outlook_state)
        hass.states.async_set(timer, time, {"unit_of_measurement": "min"})
        assert template.async_render(parse_result=False) == label
        if outlook_state == "expected":
            assert template.async_render_to_info().entities == {outlook, timer}


@pytest.mark.parametrize(("filename", "message", "window_label"), [
    ("README.md", "Precipitation expected in about {} min.", "Open windows"),
    ("README.de.md", "Niederschlag in etwa {} min erwartet.", "Offene Fenster"),
])
@pytest.mark.parametrize("with_windows", [False, True])
async def test_documented_automation(hass, filename, message, window_label, with_windows):
    """Drive the published trigger and check notifications actually created by HA."""
    card, automation, window_message = _examples((ROOT / filename).read_text())
    trigger = automation["triggers"][0]["value_template"]
    (timer,) = re.findall(r"'(sensor\.[a-z_]+)'", trigger)
    assert timer in card["content"]
    if with_windows:
        automation["actions"][0]["data"].update(window_message)
    kitchen, office = re.findall(r"'(binary_sensor\.[a-z_]+)'", window_message["message"])
    hass.states.async_set(kitchen, "off", {"friendly_name": "A"})
    hass.states.async_set(office, "unavailable", {"friendly_name": "B"})
    hass.states.async_set(timer, "unknown", {"unit_of_measurement": "min"})

    assert await async_setup_component(hass, "persistent_notification", {})
    assert await async_setup_component(hass, "automation", {"automation": [automation]})
    await hass.async_block_till_done()
    received = []

    @callback
    def record_notifications(update_type, notifications):
        received.extend(item["message"] for item in notifications.values())

    persistent_notification.async_register_callback(hass, record_notifications)

    async def set_minutes(value):
        hass.states.async_set(timer, value, {"unit_of_measurement": "min"})
        await hass.async_block_till_done()

    for value in ("unavailable", "0", "16"):
        await set_minutes(value)
    assert received == []
    for value in ("15", "14", "1", "0"):
        await set_minutes(value)
    assert received == [message.format(15)]

    hass.states.async_set(office, "on", {"friendly_name": "B"})
    await set_minutes("23")
    await set_minutes("12")
    one_window = f" {window_label}: B." if with_windows else ""
    expected = [message.format(15), message.format(12) + one_window]
    assert received == expected

    hass.states.async_set(kitchen, "on", {"friendly_name": "A"})
    await set_minutes("unknown")
    await set_minutes("1")
    two_windows = f" {window_label}: A, B." if with_windows else ""
    assert received == [*expected, message.format(1) + two_windows]
