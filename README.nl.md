# DWD Rain Radar voor Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Nieuwste versie](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Laatste commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Testresultaten](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Openen in HACS of Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Instellen in Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Wanneer bereikt neerslag je locatie en hoeveel is er de afgelopen 24 uur gevallen? DWD Rain Radar beantwoordt beide vragen in Home Assistant. Deze onafhankelijke integratie gebruikt open radargegevens van Deutscher Wetterdienst (DWD), de Duitse nationale meteorologische dienst. Elke locatie ligt in een rastercel van circa 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Typische toepassingen

Gebruik de sensoren voor neerslagwaarschuwingen en meldingen over open ramen, bediening van dakramen en zonneschermen, weersafhankelijke tuinberegening, planning van robotmaaiers, meldingen over actuele sneeuwval of ijzel, weerdashboards en bewaking van meerdere locaties.

Radarverwachtingen kunnen onzekerheden en hiaten in de gegevens bevatten. Het neerslagtype beschrijft de actuele situatie, niet het toekomstige neerslagtype. Gebruik ook lokale sensoren en beveiligingsmechanismen wanneer veiligheid of schadepreventie belangrijk is.

[Toepassingsvoorbeelden en YAML-configuraties (Engels)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Installatie en configuratie

Je hebt Home Assistant **2024.12.0** of nieuwer nodig en een locatie binnen het radarbereik van de DWD. Voor actuele gegevens is een internetverbinding met de DWD nodig.

1. Zoek **DWD Rain Radar** vanaf Home Assistant 2026.11 onder **Instellingen → Marketplace** of bij oudere versies in **HACS**. Download de integratie.
2. Herstart Home Assistant. Ga naar **Instellingen → Apparaten en diensten → Integratie toevoegen** en zoek naar **DWD Rain Radar**.
3. Geef de locatie een naam en kies een punt op de kaart of voer de coördinaten in. Lukt de verbinding met de DWD niet, kies dan **Installatie offline voortzetten**.
4. Kies de gewenste sensorgroepen. Alle zes de sensorgroepen zijn vooraf geselecteerd.

Kies bij de locatie **Configureer** (⚙) om de sensorgroepen te wijzigen. Home Assistant verwijdert de entiteiten van uitgeschakelde groepen. Kies **Herconfigureer** in het menu om de naam of de coördinaten te wijzigen.

<details>
<summary>Sensorgroepen kiezen</summary>

![Sensorgroepen kiezen](images/nl/options.png)

</details>

## Wat meten de sensoren?

| DWD-product | Betekenis voor je locatie |
| --- | --- |
| RADOLAN RW | Gemeten neerslagsom in mm over het laatst beschikbare uur en over perioden tot 48 uur. Alle perioden eindigen bij de laatste meting. |
| RADVOR RS | Verwachte neerslagsom in mm over het eerste uur of de eerste twee uur vanaf het analysetijdstip. Bij publicatie is het eerste uur al deels verstreken. |
| RADVOR RV | Verwachte intensiteit in mm/h in het huidige vijfminuteninterval en over 5, 10 en 15 min. Het maximum en de verwachting betreffen de resterende periode, tot twee uur na de analyse. |
| HymecNG | Analyse van de neerslagsoort dicht bij de grond, bijvoorbeeld motregen, sneeuw of hagel. Soms telt ook de actuele RV-verwachting mee voor het getoonde type. |

**Tijd tot de volgende neerslag** telt de minuten tot het eerste interval met neerslag en geeft tijdens neerslag 0 aan. **Neerslagverwachting** geeft aan of er nu neerslag valt of later neerslag wordt verwacht, ook als het precieze begintijdstip onbekend is. Voor **Geen neerslag verwacht** moet de verwachting tot het einde aaneengesloten droog zijn.

<details>
<summary>Alle 20 entiteiten per sensorgroep</summary>

**Neerslagsom afgelopen uur**

* Neerslagsom afgelopen uur [mm]

**Voortschrijdende neerslagsommen (afgelopen 2–48 uur)**

* Neerslagsom afgelopen 2 uur [mm]
* Neerslagsom afgelopen 3 uur [mm]
* Neerslagsom afgelopen 6 uur [mm]
* Neerslagsom afgelopen 9 uur [mm]
* Neerslagsom afgelopen 12 uur [mm]
* Neerslagsom afgelopen 24 uur [mm]
* Neerslagsom afgelopen 36 uur [mm]
* Neerslagsom afgelopen 48 uur [mm]

**Verwachte neerslagsommen (komend uur en komende 2 uur)**

* Neerslagsom komend uur [mm]
* Neerslagsom komende 2 uur [mm]

**Intensiteit (nu, over 5, 10 en 15 min, maximum komende 2 uur)**

* Huidige intensiteit [mm/h]
* Intensiteit over 5 min [mm/h]
* Intensiteit over 10 min [mm/h]
* Intensiteit over 15 min [mm/h]
* Maximale intensiteit komende 2 uur [mm/h]

**Huidige neerslagsoort (bijvoorbeeld regen, sneeuw of hagel)**

* Huidige neerslagsoort

**Neerslaggebeurtenissen (neerslag nu, tijd tot de volgende neerslag en verwachting)**

* Tijd tot de volgende neerslag [min]
* Neerslag nu (Binaire sensor)
* Neerslagverwachting

![Sensorwaarden voor een locatie](images/nl/entities.png)

</details>

## Dashboard en automatiseringen

Schakel de groep voor neerslaggebeurtenissen in. De voorbeelden gebruiken **Home**. Wijken je entiteits-ID’s af, zoek ze dan op onder **Instellingen → Apparaten en diensten → Entiteiten** en pas de YAML aan.

### De volgende neerslag op één regel

Kies op het dashboard het kaarttype **Handmatig** en plak de volledige YAML. De kaart kan bijvoorbeeld **Nu**, **Over 15 min** of **Geen neerslag verwacht** tonen. Als alleen de begintijd onbekend is, blijft de verwachting zichtbaar.

```yaml
type: markdown
title: Neerslag
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Nu
  {% elif outlook == 'none_expected' %}
    Geen neerslag verwacht
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Over {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Neerslag verwacht
  {% elif outlook == 'unavailable' %}
    Niet beschikbaar
  {% else %}
    Onbekend
  {% endif %}
```

### Neerslagmelding

Maak een lege automatisering aan en plak het voorbeeld via **Wijzig in YAML**. Houd voor de sensor **Tijd tot de volgende neerslag** minuten als eenheid aan. Bij binnenkomst in het bereik van 1–15 minuten volgt één melding. Springt de voorspelling direct naar 12 minuten, dan vermeldt de melding 12. Tijdens het aftellen wordt ze niet herhaald.

```yaml
alias: DWD Rain Radar – Neerslagmelding
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Neerslag verwacht
      message: >-
        Over ongeveer {{ trigger.to_state.state | int }} min wordt neerslag verwacht.
```

Vervang voor een melding op je telefoon `persistent_notification.create` door de actie van je Companion-app, bijvoorbeeld `notify.mobile_app_my_phone`. [Mobiele meldingen](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Heb je raamcontacten, vervang dan `message` door dit blok. Lijn `message` uit met `title` en vul de juiste ID’s in. Zijn alle ramen dicht, dan bevat de melding alleen de verwachting.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Over ongeveer {{ trigger.to_state.state | int }} min wordt neerslag verwacht.
  {% if windows %}Open ramen: {{ windows | join(', ') }}.{% endif %}
```

Controleer vóór het sproeien **Neerslagsom afgelopen 24 uur**. Verkort bijvoorbeeld de sproeitijd als er minstens 24 mm is gevallen. Kan Home Assistant de beregening aansturen, dan kun je deze met een automatisering op basis van **Neerslag nu** pauzeren zodra er neerslag valt. Met **Neerslagsom komend uur** vermeld je de verwachte hoeveelheid in mm in de melding.

## Vernieuwing en probleemoplossing

De sensoren worden om de 30 seconden bijgewerkt. DWD publiceert RV, RS en HymecNG doorgaans om de vijf minuten en RW om de tien minuten. De integratie houdt rekening met de publicatievertraging. Alleen producten die minstens één locatie nodig heeft, worden opgehaald. Voor het neerslagtype wordt ook RV gebruikt. Ontbrekende RW-uren worden alleen opgehaald als een locatie voortschrijdende totalen gebruikt.

### Als gegevens ontbreken

* **Instellen lukt niet.** Controleer het radarbereik en de verbinding met `opendata.dwd.de`. Bij het opstarten kan Home Assistant recente lokale gegevens gebruiken. Zijn er voor geen enkele gekozen groep bruikbare gegevens, dan probeert Home Assistant het automatisch opnieuw. Je hoeft de locatie niet opnieuw aan te maken.
* **Groep ontbreekt of is niet beschikbaar.** Controleer de opties. Gegevens ouder dan 39 min voor RW of 13 min voor RS, RV en HymecNG zijn verouderd. De betrokken sensoren worden dan niet beschikbaar.
* **Som over 24 of 48 uur onbekend.** Ontbrekende uren worden op de achtergrond opgehaald. De som verschijnt pas zodra er gegevens voor alle uren zijn, ook bij droog weer. Een ontbrekende waarde telt niet als 0 mm. De ervaring leert dat er vooral aan de randen van het DWD-radargebied soms gegevens ontbreken.

### Als type en intensiteit niet overeenkomen

* **Niet geclassificeerd** kan verschijnen als HymecNG **Geen neerslag** meldt terwijl recente RV-gegevens voor het huidige interval van vijf minuten neerslag voorspellen, bijvoorbeeld 0,02 mm/h. De intensiteit alleen zegt niet welk type het is.
* Als het signaal onder de detectiegrens van HymecNG ligt, toont de sensor **Niet te bepalen**. Als recente RV-gegevens aangeven dat er in het huidige interval geen neerslag valt, toont de sensor in plaats daarvan **Geen neerslagsoort**.

### Diagnose en lokaal archief

Download de diagnostische gegevens voor ouderdom en fouten. Locatienaam en coördinaten zijn weggelaten. Controleer het hele diagnosebestand voordat je het openbaar deelt. Maak bij een conflict eerst een kopie van de betrokken bestanden buiten de archiefmappen.

**Archiefconflict.** Open **Instellingen → Systeem → Reparaties** voor de betrokken paden en de migratie-instructies. In versie 2024.12.0 heet dit onderdeel **Herstelwerkzaamheden**.

Verwijder een locatie via het menu van de integratievermelding. Na het verwijderen van de laatste locatie kun je de map met radargegevens `.cache/dwd_rainradar` in de configuratiemap van Home Assistant verwijderen.

## Bron en licentie

Gegevens van Deutscher Wetterdienst (DWD). Dit project is gebaseerd op **DWD Precipitation** van Hoffmann77. Sinds 2026 heeft Turavien de afgeleide bestanden en deze README ingrijpend gewijzigd. De Apache-licentie 2.0 is van toepassing. De MIT-licentievermelding voor eerdere wradlib-onderdelen is bewaard. [Oorspronkelijk project](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Licentievermelding wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Een probleem melden of een verbetering voorstellen](https://github.com/Turavien/dwd_rainradar/issues) · [Kwetsbaarheid privé melden](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Beveiligingsbeleid](SECURITY.md) · [Testgegevens en prestatiemetingen](tests/fixtures/dwd/README.md)
