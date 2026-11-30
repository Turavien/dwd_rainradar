"""Check both translations and render the documented cards with Home Assistant."""

import json
from pathlib import Path
import re

from homeassistant.helpers.template import Template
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

    card, automation = (yaml.safe_load(example) for example in re.findall(r"```yaml\n(.*?)```", documentation, re.S))
    assert re.fullmatch(r"binary_sensor\.[a-z0-9_]+", automation["triggers"][0]["entity_id"])
    assert card["type"] == "markdown"
    template = Template(card["content"], hass)
    outlook, timer = re.findall(r"'(sensor\.[a-z_]+)'", card["content"])
    for outlook_state, time, label in (
        ("active", "0", now),
        ("expected", "15", "In 15 min"),
        ("none_expected", "unknown", dry),
        ("expected", "unknown", expected),
        ("unknown", "unknown", unknown),
        ("unavailable", "unavailable", unavailable),
    ):
        hass.states.async_set(outlook, outlook_state)
        hass.states.async_set(timer, time, {"unit_of_measurement": "min"})
        assert template.async_render(parse_result=False).strip() == label
