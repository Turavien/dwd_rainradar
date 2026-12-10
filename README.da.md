# DWD Rain Radar til Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz/)
[![Seneste version](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Seneste commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Testresultater](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Åbn i HACS eller Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Start opsætning](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Hvornår kommer der nedbør, og hvor meget er der faldet de seneste 24 timer? DWD Rain Radar besvarer begge spørgsmål i Home Assistant. Denne uafhængige integration bruger åbne radardata fra Deutscher Wetterdienst (DWD), Tysklands nationale vejrtjeneste. Hver lokalitet ligger i en gittercelle på ca. 1 × 1 km. Alle lokaliteter deler de samme downloads. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Typiske anvendelser

Brug sensorerne til varsling om nedbør og åbne vinduer, styring af tagvinduer og markiser, vejrafhængig havevanding, planlægning af robotplæneklipning, beskeder om aktuelt snefald eller underafkølet regn, vejroversigter og overvågning af flere lokaliteter.

Radarprognoser kan indeholde usikkerheder og huller i data. Nedbørstypen beskriver de aktuelle forhold, ikke den fremtidige nedbørstype. Brug også lokale sensorer og beskyttelsesmekanismer, når sikkerhed eller forebyggelse af skader er vigtig.

[Anvendelseseksempler og YAML-konfigurationer (engelsk)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Installation og opsætning

Du skal bruge Home Assistant **2024.12.0** eller nyere, internetadgang til DWD og en lokalitet inden for radarens dækningsområde.

1. Åbn projektet i HACS eller Marketplace, og hent **DWD Rain Radar**. Fra Home Assistant 2026.11 er Marketplace indbygget; ældre versioner kræver HACS. Ved manuel tilføjelse skal du bruge `https://github.com/Turavien/dwd_rainradar` og vælge typen Integration.
2. Genstart Home Assistant. Åbn **Indstillinger → Enheder & tjenester → Tilføj integration**, og søg efter **DWD Rain Radar**.
3. Navngiv lokaliteten, og vælg den på kortet eller indtast koordinaterne. Alle seks sensorgrupper er valgt på forhånd.

Vælg **Konfigurér** (⚙) ved lokaliteten for at ændre sensorgrupperne. Home Assistant fjerner entiteter for fravalgte grupper. Vælg **Genkonfigurér** i menuen for at ændre navn eller koordinater.

<details>
<summary>Valg af sensorgrupper</summary>

![Valg af sensorgrupper](images/da/options.png)

</details>

## Hvad viser sensorerne?

| DWD-produkt | Måling for lokaliteten |
| --- | --- |
| RADOLAN RW | Målt nedbør i mm for den seneste tilgængelige time og for perioder op til 48 timer. Alle perioder slutter ved den seneste måling. |
| RADVOR RS | Forventet nedbør i mm i den første time eller de første to timer efter analysetidspunktet. En del af den første time er gået ved offentliggørelsen. |
| RADVOR RV | Forventet intensitet i mm/h i det aktuelle femminuttersinterval og om 5, 10 og 15 min. Maksimum og udsigt gælder resten af prognosen, højst to timer fra analysen. |
| HymecNG | Analyse af nedbørstypen nær jorden, fx finregn, sne eller hagl. Analysen er uafhængig af RV-prognosen. |

**Tid til næste nedbør** viser minutter til første interval med nedbør og viser 0 under nedbør. **Nedbørsudsigt** viser, om der er nedbør nu eller ventes nedbør senere, også når det præcise starttidspunkt er ukendt. **Ingen nedbør forventes** kræver en sammenhængende tør prognose frem til periodens slutning.

<details>
<summary>Alle 20 entiteter efter sensorgruppe</summary>

**Nedbør den seneste time**

* Nedbør den seneste time [mm]

**Rullende summer (de seneste 2–48 timer)**

* Nedbør de seneste 2 t [mm]
* Nedbør de seneste 3 t [mm]
* Nedbør de seneste 6 t [mm]
* Nedbør de seneste 9 t [mm]
* Nedbør de seneste 12 t [mm]
* Nedbør de seneste 24 t [mm]
* Nedbør de seneste 36 t [mm]
* Nedbør de seneste 48 t [mm]

**Forventede mængder (den næste time og de næste 2 timer)**

* Nedbør den næste time [mm]
* Nedbør de næste 2 t [mm]

**Intensitet (nu, om 5, 10 og 15 min, maksimum de næste 2 timer)**

* Aktuel intensitet [mm/h]
* Intensitet om 5 min [mm/h]
* Intensitet om 10 min [mm/h]
* Intensitet om 15 min [mm/h]
* Maksimal intensitet de næste 2 t [mm/h]

**Aktuel nedbørstype (fx regn, sne eller hagl)**

* Aktuel nedbørstype

**Nedbørshændelser (nedbør nu, tid til næste nedbør og udsigt)**

* Tid til næste nedbør [min]
* Nedbør nu (Binær sensor)
* Nedbørsudsigt

![Sensorværdier for en lokalitet](images/da/entities.png)

</details>

## Dashboard og automatiseringer

Aktivér gruppen for nedbørshændelser. Kopiér lokalitetens entitets-id’er under **Indstillinger → Enheder & tjenester → Entiteter**, og erstat eksemplernes id’er i YAML.

### Næste nedbør på én linje

Vælg korttypen **Manuel** på dit dashboard, og indsæt hele YAML-eksemplet. Kortet kan vise **Nu**, **Om 15 min** eller **Ingen nedbør forventes**. Mangler kun starttidspunktet, viser kortet stadig udsigten.

```yaml
type: markdown
title: Nedbør
content: |-
  {% set outlook = states('sensor.example_outlook') %}
  {% set timer = 'sensor.example_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Nu
  {% elif outlook == 'none_expected' %}
    Ingen nedbør forventes
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Om {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Nedbør forventes
  {% elif outlook == 'unavailable' %}
    Utilgængelig
  {% else %}
    Ukendt
  {% endif %}
```

### Varsel om nedbør

Opret en tom automatisering, og indsæt eksemplet via **Redigér i YAML**. Behold minutter som enhed for sensoren **Tid til næste nedbør**. Der kommer én besked, når prognosen kommer ind i intervallet 1–15 minutter. Springes der direkte til 12 minutter, står der 12 i beskeden. Nedtællingen gentager ikke beskeden.

```yaml
alias: DWD Rain Radar – Varsel om nedbør
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.example_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Nedbør forventes
      message: >-
        Der forventes nedbør om ca. {{ trigger.to_state.state | int }} min.
```

For at få beskeden på telefonen skal du erstatte `persistent_notification.create` med Companion-appens handling, fx `notify.mobile_app_my_phone`. [Mobilbeskeder](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Har du vindueskontakter, kan du erstatte `message` med denne blok og indsætte deres id’er. Indryk `message` som `title`. Er alle vinduer lukkede, vises kun prognosen.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Der forventes nedbør om ca. {{ trigger.to_state.state | int }} min.
  {% if windows %}Åbne vinduer: {{ windows | join(', ') }}.{% endif %}
```

Se **Nedbør de seneste 24 t** før havevandingen. Afkort fx vandingen, hvis der er faldet mindst 24 mm. Hvis Home Assistant kan styre vandingsanlægget, kan en automatisering bruge **Nedbør nu** til at sætte vandingen på pause, når nedbøren begynder. Med **Nedbør den næste time** kan du angive den forventede mængde i mm i beskeden.

## Opdatering og fejlfinding

Sensorerne vurderes hvert 30. sekund. DWD offentliggør normalt RV, RS og HymecNG hvert femte minut og RW hvert tiende. Integrationen tager højde for forsinkelsen ved offentliggørelse. Ved hver opdatering deler alle lokaliteter de data, der hentes for hvert radarprodukt.

* **Opsætningen mislykkes.** Kontrollér radardækningen og adgangen til `opendata.dwd.de`.
* **En gruppe mangler eller er utilgængelig.** Kontrollér indstillingerne. Data ældre end 39 min for RW eller 13 min for RS, RV og HymecNG er forældede. De berørte sensorer bliver utilgængelige. Hent integrationens diagnostik for at se alder og fejl. Navn og koordinater er udeladt.
* **Mængden for 24 eller 48 timer er ukendt.** Manglende timer hentes i baggrunden. Mængden vises først, når der er data for alle timer i perioden, også i tørvejr.
* **Type og intensitet ser ud til at være uenige.** HymecNG og RV bygger på forskellige data. Ligger HymecNG under detektionsgrænsen, og er det aktuelle RV-interval gyldigt og tørt, vises **Ingen nedbørstype**. Ellers vises **Under detektionsgrænsen** ved en værdi under grænsen. **Ingen nedbør** er en udtrykkelig HymecNG-klassifikation.
* **Arkivkonflikt.** Åbn **Indstillinger → System → Reparationer** for at se berørte stier og anvisninger til flytning af datamappen.

Fjern lokaliteten via menuen for integrationsposten. Når den sidste lokalitet er fjernet, kan du slette radardatamappen `.cache/dwd_rainradar` i Home Assistants konfigurationsmappe.

## Kilder og licens

Data fra Deutscher Wetterdienst (DWD). Projektet bygger på Hoffmann77s **DWD Precipitation**. Siden 2026 har Turavien ændret de afledte filer og denne README væsentligt. Projektet distribueres under Apache-licens 2.0 og bevarer MIT-licensmeddelelsen for tidligere wradlib-komponenter. [Oprindeligt projekt](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Licensmeddelelse for wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Indberet et problem, eller foreslå en forbedring](https://github.com/Turavien/dwd_rainradar/issues) · [Testdata og ydelsesmålinger](tests/fixtures/dwd/README.md)
