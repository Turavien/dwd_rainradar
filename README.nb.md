# DWD Rain Radar for Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz/)
[![Siste versjon](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Siste commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Testresultater](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Åpne i HACS eller Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Start oppsett](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Når kommer nedbøren, og hvor mye har det kommet det siste døgnet? DWD Rain Radar svarer på begge spørsmålene i Home Assistant. Denne uavhengige integrasjonen bruker åpne radardata fra Deutscher Wetterdienst (DWD), Tysklands nasjonale værtjeneste. Hvert sted ligger i en rute på omtrent 1 × 1 km. Alle steder deler de samme nedlastingene. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Typiske bruksområder

Bruk sensorene til nedbørvarsler og meldinger om åpne vinduer, styring av takvinduer og markiser, væravhengig hagevanning, planlegging av robotgressklipping, meldinger om pågående snøfall eller underkjølt regn, værpaneler og overvåking av flere steder.

Radarprognoser kan inneholde usikkerhet og hull i dataene. Nedbørstypen beskriver dagens aktuelle forhold, ikke fremtidig nedbørstype. Bruk også lokale sensorer og beskyttelsesmekanismer når sikkerhet eller forebygging av skader er viktig.

[Brukseksempler og YAML-konfigurasjoner (engelsk)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Installasjon og oppsett

Du trenger Home Assistant **2024.12.0** eller nyere, internettilgang til DWD og et sted innenfor radarens dekningsområde.

1. Åpne kodelageret i HACS eller Marketplace og last ned **DWD Rain Radar**. Fra Home Assistant 2026.11 er Marketplace innebygd; eldre versjoner krever HACS. Bruk `https://github.com/Turavien/dwd_rainradar` og velg typen Integrasjon ved manuell tilføying.
2. Start Home Assistant på nytt. Åpne **Innstillinger → Enheter og tjenester → Legg til integrasjon** og søk etter **DWD Rain Radar**.
3. Gi stedet et navn og velg det på kartet eller angi koordinatene. Alle seks sensorgruppene er forhåndsvalgt.

Velg **Konfigurer** (⚙) ved stedet for å endre sensorgruppene. Home Assistant fjerner entitetene for grupper du velger bort. Velg **Rekonfigurer** i menyen for å endre navn eller koordinater.

<details>
<summary>Valg av sensorgrupper</summary>

![Valg av sensorgrupper](images/nb/options.png)

</details>

## Hva viser sensorene?

| DWD-produkt | Verdi for stedet |
| --- | --- |
| RADOLAN RW | Målt nedbør i mm for den siste tilgjengelige timen og for perioder opptil 48 timer. Alle periodene slutter ved siste måling. |
| RADVOR RS | Forventet nedbør i mm i den første timen eller de første to timene fra analysetidspunktet. En del av den første timen har gått når prognosen publiseres. |
| RADVOR RV | Forventet intensitet i mm/h for gjeldende femminuttersintervall og om 5, 10 og 15 min. Maksimum og utsikter gjelder resten av prognosen, høyst to timer etter analysen. |
| HymecNG | Analyse av nedbørtype nær bakken, for eksempel yr, snø eller hagl. Analysen er uavhengig av RV-prognosen. |

**Tid til neste nedbør** viser minutter til første intervall med nedbør, og 0 mens det kommer nedbør. **Nedbørutsikter** viser om det kommer nedbør nå eller ventes nedbør senere, selv om det nøyaktige starttidspunktet er ukjent. **Ingen nedbør ventes** krever sammenhengende tørre data helt til slutten av prognosen.

<details>
<summary>Alle 20 entiteter etter sensorgruppe</summary>

**Nedbør siste 1 t**

* Nedbør siste 1 t [mm]

**Rullerende summer (siste 2–48 timer)**

* Nedbør siste 2 t [mm]
* Nedbør siste 3 t [mm]
* Nedbør siste 6 t [mm]
* Nedbør siste 9 t [mm]
* Nedbør siste 12 t [mm]
* Nedbør siste 24 t [mm]
* Nedbør siste 36 t [mm]
* Nedbør siste 48 t [mm]

**Forventede nedbørmengder (neste time og neste 2 timer)**

* Nedbør neste 1 t [mm]
* Nedbør neste 2 t [mm]

**Intensitet (nå, om 5, 10 og 15 min, høyeste verdi neste 2 timer)**

* Gjeldende intensitet [mm/h]
* Intensitet om 5 min [mm/h]
* Intensitet om 10 min [mm/h]
* Intensitet om 15 min [mm/h]
* Høyeste intensitet neste 2 t [mm/h]

**Gjeldende nedbørtype (for eksempel regn, snø eller hagl)**

* Gjeldende nedbørtype

**Nedbørhendelser (nedbør nå, tid til neste nedbør og utsikter)**

* Tid til neste nedbør [min]
* Nedbør nå (Binær sensor)
* Nedbørutsikter

![Sensorverdier for et sted](images/nb/entities.png)

</details>

## Dashbord og automasjoner

Aktiver gruppen for nedbørhendelser. Kopier stedets entitets-ID-er fra **Innstillinger → Enheter og tjenester → Entiteter** og erstatt ID-ene i YAML-eksemplene.

### Neste nedbør på én linje

Velg korttypen **Manuell** på dashbordet og lim inn hele YAML-eksemplet. Kortet kan vise **Nå**, **Om 15 min** eller **Ingen nedbør ventes**. Mangler bare starttiden, viser kortet fortsatt utsiktene.

```yaml
type: markdown
title: Nedbør
content: |-
  {% set outlook = states('sensor.example_outlook') %}
  {% set timer = 'sensor.example_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Nå
  {% elif outlook == 'none_expected' %}
    Ingen nedbør ventes
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Om {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Nedbør ventes
  {% elif outlook == 'unavailable' %}
    Utilgjengelig
  {% else %}
    Ukjent
  {% endif %}
```

### Nedbørvarsel

Opprett en tom automasjon og lim inn eksemplet via **Rediger i YAML**. Behold minutter som enhet for sensoren **Tid til neste nedbør**. Du får ett varsel når prognosen kommer inn i intervallet 1–15 minutter. Hopper den direkte til 12 minutter, står det 12. Varselet gjentas ikke mens tiden telles ned innenfor intervallet.

```yaml
alias: DWD Rain Radar – Nedbørvarsel
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.example_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Nedbør ventes
      message: >-
        Det ventes nedbør om omtrent {{ trigger.to_state.state | int }} min.
```

Vil du ha varselet på telefonen, erstatter du `persistent_notification.create` med handlingen for Companion-appen, for eksempel `notify.mobile_app_my_phone`. [Mobilvarsler](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Har du vinduskontakter, erstatter du `message` med blokken nedenfor og fyller ut ID-ene. Gi `message` samme innrykk som `title`. Er alle vinduene lukket, vises bare prognosen.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Det ventes nedbør om omtrent {{ trigger.to_state.state | int }} min.
  {% if windows %}Åpne vinduer: {{ windows | join(', ') }}.{% endif %}
```

Sjekk **Nedbør siste 24 t** før hagevanningen. Kort for eksempel ned vanningen hvis det har kommet minst 24 mm. Hvis Home Assistant kan styre vanningsanlegget, kan en automasjon bruke **Nedbør nå** til å sette vanningen på pause når nedbøren begynner. Med **Nedbør neste 1 t** kan du oppgi den forventede mengden i mm i varselet.

## Oppdatering og feilsøking

Sensorene evalueres hvert 30. sekund. DWD publiserer normalt RV, RS og HymecNG hvert femte minutt og RW hvert tiende. Integrasjonen tar hensyn til publiseringsforsinkelsen. Ved hver oppdatering deler alle stedene de nedlastede dataene for hvert radarprodukt.

* **Oppsettet mislykkes.** Kontroller radardekningen og tilgangen til `opendata.dwd.de`.
* **En gruppe mangler eller er utilgjengelig.** Sjekk alternativene. Data eldre enn 39 min for RW eller 13 min for RS, RV og HymecNG er foreldet. Berørte sensorer blir utilgjengelige. Last ned diagnostikk fra integrasjonen for å se alder og feil. Stedsnavn og koordinater er utelatt.
* **Summen for 24 eller 48 timer er ukjent.** Manglende timer lastes ned i bakgrunnen. Summen vises først når det finnes data for alle timene i perioden, også i tørrvær.
* **Type og intensitet ser ut til å være uenige.** HymecNG og RV bruker ulike data. Hvis HymecNG ligger under deteksjonsgrensen og gjeldende RV-intervall er ferskt og tørt, vises **Ingen nedbørtype**. Ellers vises **Under deteksjonsgrensen** ved verdier under grensen. **Ingen nedbør** er en uttrykkelig klassifisering fra HymecNG.
* **Arkivkonflikt.** Åpne **Innstillinger → System → Reparasjoner** for å se berørte stier og veiledning for flytting av datamappen.

Fjern stedet via menyen for integrasjonsoppføringen. Når siste sted er fjernet, kan du slette radardatamappen `.cache/dwd_rainradar` fra konfigurasjonsmappen til Home Assistant.

## Kilder og lisens

Data fra Deutscher Wetterdienst (DWD). Prosjektet bygger på **DWD Precipitation** av Hoffmann77. Siden 2026 har Turavien gjort vesentlige endringer i de avledede filene og denne README-en. Prosjektet er utgitt under Apache-lisens 2.0 og beholder MIT-lisensmeldingen for tidligere wradlib-komponenter. [Opprinnelig prosjekt](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Lisensmelding for wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Meld fra om et problem eller foreslå en forbedring](https://github.com/Turavien/dwd_rainradar/issues) · [Testdata og ytelsesmålinger](tests/fixtures/dwd/README.md)
