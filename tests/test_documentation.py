"""Check integration translations and exercise the README examples."""

import json
from pathlib import Path
import re

from homeassistant.components import persistent_notification
from homeassistant.core import callback
from homeassistant.generated.languages import LANGUAGES
from homeassistant.helpers.template import Template
from homeassistant.setup import async_setup_component
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
TRANSLATIONS = ROOT / "custom_components" / "dwd_rainradar" / "translations"
READMES = sorted(ROOT.glob("README*.md"))


def _placeholders(tree):
    """Compare message keys and their interpolation parameters recursively."""
    if isinstance(tree, dict):
        return {key: _placeholders(value) for key, value in tree.items()}
    return sorted(re.findall(r"{\w+}", tree))


def test_readme_and_translation_languages_match():
    readme_languages = {"en" if path.name == "README.md" else path.name.split(".")[1] for path in READMES}
    translation_languages = {path.stem for path in TRANSLATIONS.glob("*.json")}
    assert translation_languages == readme_languages
    assert translation_languages <= LANGUAGES
    expected_links = {path.name for path in READMES}
    for path in READMES:
        links = re.findall(r'\]\((README(?:\.[\w-]+)?\.md) "[^"]+"\)', path.read_text())
        assert sorted(links) == sorted(expected_links), path.name


def test_readme_screenshots_match_languages():
    """Require both localized screenshots in separate collapsed sections."""
    expected = set()
    for path in READMES:
        language = "en" if path.name == "README.md" else path.name.split(".")[1]
        screenshots = {f"images/{language}/{name}.png" for name in ("options", "entities")}
        documentation = path.read_text(encoding="utf-8")
        references = re.findall(r"\]\((images/[^)\s]+\.png)\)", documentation)
        assert sorted(references) == sorted(screenshots), path.name
        sections = re.findall(r"<details>\s*<summary>[^<]+</summary>(.*?)</details>", documentation, re.DOTALL)
        embedded = [re.findall(r"!\[[^\]\n]+\]\((images/[^)\s]+\.png)\)", section) for section in sections]
        assert embedded == [[f"images/{language}/options.png"], [f"images/{language}/entities.png"]], path.name
        for screenshot in screenshots:
            assert (ROOT / screenshot).is_file(), screenshot
        expected.update(screenshots)
    actual = {path.relative_to(ROOT).as_posix() for path in (ROOT / "images").rglob("*.png")}
    assert actual == expected


@pytest.mark.parametrize("language", sorted(path.stem for path in TRANSLATIONS.glob("*.json")))
def test_translation_and_documented_entity_names(language):
    baseline = json.loads((TRANSLATIONS / "en.json").read_text())
    translated = json.loads((TRANSLATIONS / f"{language}.json").read_text())
    assert _placeholders(translated) == _placeholders(baseline)
    filename = "README.md" if language == "en" else f"README.{language}.md"
    documentation = (ROOT / filename).read_text()
    group_names = translated["selector"]["sensor_groups"]["options"].values()
    for group_name in group_names:
        assert f"**{group_name}**" in documentation.splitlines()
    bullets = {line[2:] for line in documentation.splitlines() if line.startswith("* ")}
    for platform in translated["entity"].values():
        for entity in platform.values():
            name = entity["name"]
            assert name and any(line == name or line.startswith((name + " [", name + " (")) for line in bullets)
            if states := entity.get("state"):
                assert all(states.values())
                assert len(set(states.values())) == len(states)


def _examples(documentation):
    """Load the examples exactly as pasted into the Home Assistant editors."""
    return [yaml.safe_load(block) for block in re.findall(r"```yaml\n(.*?)```", documentation, re.DOTALL)]


@pytest.mark.parametrize("path", READMES, ids=lambda path: path.name)
async def test_documented_dashboard(hass, path):
    documentation = path.read_text()
    language = "en" if path.name == "README.md" else path.name.split(".")[1]
    translated = json.loads((TRANSLATIONS / f"{language}.json").read_text())
    outlook_labels = translated["entity"]["sensor"]["precipitation_outlook"]["state"]
    # The Arabic preview isolates the Latin duration for right-to-left readers.
    preview = documentation.replace('<bdi dir="ltr">', "").replace("</bdi>", "")
    card, _, _ = _examples(documentation)
    assert card["type"] == "markdown"
    template = Template(card["content"], hass)
    outlook, timer = re.findall(r"'(sensor\.[a-z_]+)'", card["content"])
    results = {}
    for outlook_state, time in (
        ("active", "0"), ("expected", "15"), ("none_expected", "unknown"),
        ("expected", "unknown"), ("expected", "unavailable"),
        ("unknown", "unknown"), ("unavailable", "unavailable"),
    ):
        hass.states.async_set(outlook, outlook_state)
        hass.states.async_set(timer, time, {"unit_of_measurement": "min"})
        result = template.async_render(parse_result=False)
        assert result.strip()
        results[outlook_state, time] = result
        if outlook_state == "expected":
            assert template.async_render_to_info().entities == {outlook, timer}
    for scenario in (("active", "0"), ("expected", "15"), ("none_expected", "unknown")):
        assert f"**{results[scenario]}**" in preview
    assert "15 min" in results["expected", "15"]
    assert results["none_expected", "unknown"] == outlook_labels["none_expected"]
    assert results["expected", "unknown"] == results["expected", "unavailable"] == outlook_labels["expected"]
    assert len(set(results.values())) == 6
    fallback_labels = {
        "de": ("Unbekannt", "Nicht verfügbar"),
        "en": ("Unknown", "Unavailable"),
        "eo": ("Nekonata", "Nedisponebla"),
    }
    if language in fallback_labels:
        assert (results["unknown", "unknown"], results["unavailable", "unavailable"]) == fallback_labels[language]


@pytest.mark.parametrize("path", READMES, ids=lambda path: path.name)
@pytest.mark.parametrize("with_windows", [False, True])
async def test_documented_automation(hass, path, with_windows):
    """Drive the published trigger and check notifications actually created by HA."""
    card, automation, window_message = _examples(path.read_text())
    trigger = automation["triggers"][0]["value_template"]
    (timer,) = re.findall(r"'(sensor\.[a-z_]+)'", trigger)
    assert timer in card["content"]
    action_data = automation["actions"][0]["data"]
    plain_forecast = Template(action_data["message"], hass)
    if with_windows:
        action_data.update(window_message)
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
    assert len(received) == 1
    first_message = received[0]
    assert first_message.count("15") == 1
    assert first_message == plain_forecast.async_render(
        {"trigger": {"to_state": {"state": "15"}}}, parse_result=False
    )

    hass.states.async_set(office, "on", {"friendly_name": "B"})
    await set_minutes("23")
    await set_minutes("12")
    assert len(received) == 2
    second_forecast = first_message.replace("15", "12")
    if with_windows:
        assert received[1].startswith(second_forecast + " ")
        window_text = received[1][len(second_forecast):]
        assert window_text.endswith("B.")
    else:
        assert received[1] == second_forecast
        window_text = ""

    hass.states.async_set(kitchen, "on", {"friendly_name": "A"})
    await set_minutes("unknown")
    await set_minutes("1")
    expected = first_message.replace("15", "1") + window_text.replace("B.", "A, B.")
    assert len(received) == 3
    assert received[2] == expected
