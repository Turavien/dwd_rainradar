# DWD Rain Radar - Application examples

[Deutsch](README.de.md) · [Integration documentation](../../README.md)

These optional examples use Home Assistant 2024.12.0 or later.
They are not automatically installed or activated by the integration.

## Setup

1. Enable the required sensor groups for your radar location.
2. Open the desired YAML example.
3. Create an empty automation in Home Assistant and use Edit in YAML.
   For the dashboard example, create a Manual dashboard card instead.
4. Replace every example entity ID with the corresponding actual entity ID.
5. Check the configuration and test it before enabling automatic control.

The entity IDs are placeholders. Device control examples additionally
require compatible devices integrated into Home Assistant.

## Examples

| Example | Required radar sensor groups | Purpose |
| --- | --- | --- |
| [Precipitation alert](rain_notification.yaml) | Precipitation event | Notify when the countdown enters the next 15 minutes. |
| [Open windows](open_windows.yaml) | Precipitation event | Notify when precipitation is expected and at least one monitored window is open. |
| [Roof windows](roof_windows.yaml) | Precipitation event | Request closing an open roof window when precipitation becomes imminent or active. |
| [Awnings](awnings.yaml) | Precipitation event | Request retraction of an extended awning. |
| [Irrigation](irrigation.yaml) | Precipitation event, rolling totals, forecast totals | Allow a separately configured irrigation cycle under suitable conditions. |
| [Lawn mower](lawn_mower.yaml) | Precipitation event | Request docking while the mower is mowing. |
| [Winter precipitation](winter_notification.yaml) | Current precipitation type | Notify about currently classified snow, mixed rain and snow, freezing rain or freezing drizzle. |
| [Multiple locations](multiple_locations.yaml) | Precipitation event at both locations | Generate separate alerts for home and work. |
| [Weather dashboard](weather_dashboard.yaml) | Precipitation event, intensity, rolling totals, forecast totals | Display current, historical and forecast precipitation values. |

## Important limitations

- Keep countdown sensors in minutes, precipitation amounts in millimetres,
  and intensity sensors in millimetres per hour for these examples.
- Template triggers run when their condition changes from false to true.
  They do not continuously repeat an action while the condition stays true.
- The open-window notification reacts when the combined forecast and
  open-window condition becomes true. Unknown window states are not
  interpreted as open.
- Device control examples check the device state at the trigger time.
  They do not continually enforce a closed or docked state and do not
  automatically reopen windows or restart equipment.
- Radar data can be incomplete or inaccurate for an individual location.
  Retain independent local rain and safety sensors, manual controls,
  obstruction protection and manufacturer-required safety mechanisms.
- Winter precipitation is a current radar classification, not a forecast
  of future precipitation type or confirmation of road ice.

## Irrigation setup

Create an input boolean helper representing an irrigation request.
A separate schedule or manual action can switch it from off to on.
Reset it to off before issuing another request.

Configure a separate irrigation script with a defined maximum duration
and reliable shutoff. Replace the example script entity ID with its ID.

This example permits the script to start only when no precipitation
is active or expected, the available last-24-hour amount is below 5 mm,
and the first-hour forecast amount is below 1 mm.

The thresholds are illustrative, not universal watering recommendations.
Adapt them to soil, plants, season and irrigation equipment.

The forecast amount is referenced to the DWD analysis time, not
necessarily the moment when irrigation starts.

Missing, unavailable, negative or incorrectly scaled amounts prevent
the irrigation request. This is a start permission only: a separate
controller must handle stopping a running cycle.

## Notifications and testing

The notification examples create persistent Home Assistant notifications.
Replace the notification action with your configured mobile notification
action if desired.

Automated tests load the published examples into Home Assistant test
environments and check their service calls and template results.
Physical equipment is not operated during these tests.
