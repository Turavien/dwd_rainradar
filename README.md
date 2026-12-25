# DWD Rain Radar for Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Latest release](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Last commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Minimum Home Assistant version 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache License 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Test results](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Open in HACS or Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Start setup in Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

When will precipitation reach your location, and how much has fallen in the past 24 hours? DWD Rain Radar brings both readings into Home Assistant. This independent integration uses open radar data from Deutscher Wetterdienst (DWD), Germany’s national meteorological service. Each location uses a grid cell of about 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Typical applications

Use the sensors for precipitation alerts and notifications about open windows, automated roof windows and awnings, weather-dependent garden irrigation, lawn mower scheduling, notifications about current snowfall or freezing rain, weather dashboards and monitoring multiple locations.

Radar forecasts may contain uncertainties and data gaps. Precipitation type describes current conditions, not future precipitation type. Use additional local sensors and safeguards wherever safety or property protection is involved.

[Application examples and YAML configurations (English)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Installation and setup

You need Home Assistant **2024.12.0** or later and a location within DWD radar coverage. Home Assistant needs internet access to DWD for up-to-date radar data.

1. Find **DWD Rain Radar** under **Settings → Marketplace** in Home Assistant 2026.11 or later, or in **HACS** on earlier versions. Download the integration.
2. Restart Home Assistant. Go to **Settings → Devices & services → Add integration** and search for **DWD Rain Radar**.
3. Name the location and select it on the map or enter its coordinates. If the connection to DWD fails, select **Continue setup offline**.
4. Choose the sensor groups you want. All six are selected by default.

Choose **Configure** (⚙) for the location to change its sensor groups. Home Assistant removes the entities for groups you deselect. Choose **Reconfigure** to change the name or coordinates.

<details>
<summary>Choosing sensor groups</summary>

![Choosing sensor groups](images/en/options.png)

</details>

## What do the sensors tell me?

| DWD product | What the reading means for your location |
| --- | --- |
| RADOLAN RW | Measured precipitation in **mm** for the latest available hour and periods up to 48 hours. All periods end at the latest measurement. |
| RADVOR RS | Forecast amount in **mm** for the first one or two hours from the DWD analysis time. Part of the first hour has already passed when DWD publishes the forecast. |
| RADVOR RV | Forecast intensity in **mm/h** for the current five-minute interval and for 5, 10 and 15 minutes ahead. The peak intensity and outlook use the remaining forecast, up to two hours from the analysis time. |
| HymecNG | Analysis of **precipitation type** near the ground, such as drizzle, snow or hail. The displayed type can also depend on the current RV forecast. |

**Next precipitation in** counts the minutes until the first wet interval and reads `0` during precipitation. **Outlook** shows whether precipitation is active or expected. Even when a gap makes the start time uncertain, it can indicate precipitation later on. **No precipitation expected** requires continuous dry coverage to the end of the forecast.

<details>
<summary>All 20 entities by sensor group, with an example view</summary>

**Amount last 1 h**

* Amount last 1 h [mm]

**Rolling totals (last 2–48 h)**

* Amount last 2 h [mm]
* Amount last 3 h [mm]
* Amount last 6 h [mm]
* Amount last 9 h [mm]
* Amount last 12 h [mm]
* Amount last 24 h [mm]
* Amount last 36 h [mm]
* Amount last 48 h [mm]

**Forecast totals (next 1 and 2 h)**

* Amount next 1 h [mm]
* Amount next 2 h [mm]

**Intensity (now, +5, +10, +15 min, maximum next 2 h)**

* Current intensity [mm/h]
* Intensity in 5 min [mm/h]
* Intensity in 10 min [mm/h]
* Intensity in 15 min [mm/h]
* Maximum intensity next 2 h [mm/h]

**Current precipitation type (e.g. rain, snow or hail)**

* Current precipitation type

**Precipitation event (active, next precipitation, outlook)**

* Next precipitation in [min]
* Precipitation now (binary sensor)
* Outlook

![Sensors for one location, including precipitation amounts, intensity and outlook](images/en/entities.png)

</details>

## Dashboard and automations

Enable the **Precipitation event** group for both examples. These examples use **Home**. If your entity IDs differ, look them up under **Settings → Devices & services → Entities** and adjust the YAML.

### Next precipitation in one line

Add a **Manual** card to your dashboard and paste the full YAML. The card can show **Now**, **In 15 min** or **No precipitation expected**. When only the start time is unknown, it still shows the outlook.

```yaml
type: markdown
title: Precipitation
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Now
  {% elif outlook == 'none_expected' %}
    No precipitation expected
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    In {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Precipitation expected
  {% elif outlook == 'unavailable' %}
    Unavailable
  {% else %}
    Unknown
  {% endif %}
```

### Get up to 15 minutes’ notice

Create an empty automation and paste the example using **Edit in YAML**. Keep **Next precipitation in** set to its default unit of minutes. The notification appears in Home Assistant when the forecast enters the 1–15 minute window. If it jumps straight to 12 minutes, the message says 12. The countdown does not send another notification while it stays in that window.

```yaml
alias: DWD Rain Radar – Precipitation alert
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Precipitation expected
      message: >-
        Precipitation expected in about {{ trigger.to_state.state | int }} min.
```

For a push notification on your phone, replace `persistent_notification.create` with the notification action for your configured Companion App, such as `notify.mobile_app_my_phone`. [Set up mobile notifications](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

**If you have window contacts**, you can include the names of the windows that are open. Replace the action’s `message` field with this block, keeping `message` aligned with `title`, and enter your contact sensor IDs. When all windows are closed, the message contains just the forecast.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Precipitation expected in about {{ trigger.to_state.state | int }} min.
  {% if windows %}Open windows: {{ windows | join(', ') }}.{% endif %}
```

**For the garden**, check **Amount last 24 h** before a scheduled irrigation cycle. For example, shorten the cycle if at least 24 mm has fallen. To pause watering when precipitation starts, use **Precipitation now**. **Amount next 1 h** gives you a forecast in mm to include in the notification. Changing the watering time or pausing a cycle requires an irrigation controller that Home Assistant can operate.

## Updates and troubleshooting

The sensors are evaluated every 30 seconds. DWD normally publishes RV, RS and HymecNG every five minutes and RW every ten minutes. The integration allows for publication delays. It fetches only products needed by at least one location. Precipitation type also uses RV. Missing RW hours are retrieved only when a location uses rolling totals.

### When data is missing

* **Setup fails.** Check that the location is within DWD radar coverage and that Home Assistant can reach `opendata.dwd.de`. At startup, Home Assistant can use recent local radar data. If none of the selected groups has usable data, it retries automatically. Keep the existing location.
* **A sensor group is missing or unavailable.** Check the location’s options first. Data older than 39 minutes for RW or 13 minutes for RS, RV and HymecNG is stale. The affected sensors become *unavailable*.
* **The 24- or 48-hour amount is unknown.** The integration downloads missing hours in the background. A total appears once the entire period has data. An unknown total is possible even in dry weather. Missing data never counts as 0 mm. In our experience, occasional gaps are more common near the edges of DWD radar coverage.

### When type and intensity disagree

* **Unclassified** can appear when HymecNG reports **No precipitation** but fresh RV data predicts precipitation in the current five-minute interval, for example 0.02 mm/h. Intensity alone cannot identify the type.
* The sensor shows **Cannot be determined** when the signal is below the HymecNG detection threshold. If fresh RV data indicates no precipitation in the current interval, the sensor shows **No precipitation type** instead.

### Diagnostics and local archive

Download diagnostics from the integration entry to see product age and errors. The location name and coordinates are omitted. Review the entire diagnostic file before sharing it publicly. Back up affected files outside the archive directories before resolving a conflict.

**Home Assistant reports an archive conflict.** Open **Settings → System → Repairs** for the affected paths and instructions on migrating the locally stored radar data.

To remove a location, delete it from its integration entry menu. Once the last location has been removed, you can delete the local radar data folder `.cache/dwd_rainradar` in the Home Assistant configuration directory.

## Credits and license

Data provided by Deutscher Wetterdienst (DWD). This project originated from Hoffmann77’s **DWD Precipitation**. Turavien has substantially modified the derived files and this README since 2026. The project is distributed under the Apache License 2.0. The repository retains the MIT notice for earlier wradlib components. [Original project](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache license](LICENSE) · [wradlib notice](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Report an issue or suggest an improvement](https://github.com/Turavien/dwd_rainradar/issues) · [Report a vulnerability privately](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Security policy](SECURITY.md) · [DWD test data and performance measurements](tests/fixtures/dwd/README.md)
