# DWD Rain Radar för Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Senaste version](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Senaste commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Testresultat](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Öppna i HACS eller Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Starta konfigurationen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

När kommer nederbörden och hur mycket har fallit de senaste 24 timmarna? DWD Rain Radar besvarar båda frågorna i Home Assistant. Den här fristående integrationen använder öppna radardata från Deutscher Wetterdienst (DWD), Tysklands nationella vädertjänst. Varje plats motsvarar en ruta på cirka 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Typiska användningsområden

Använd sensorerna för nederbördsvarningar och meddelanden om öppna fönster, styrning av takfönster och markiser, väderberoende trädgårdsbevattning, planering av robotgräsklippning, meddelanden om pågående snöfall eller underkylt regn, väderpaneler och övervakning av flera platser.

Radarprognoser kan innehålla osäkerheter och luckor i data. Nederbördstypen beskriver de aktuella förhållandena, inte den framtida nederbördstypen. Använd även lokala sensorer och skyddsmekanismer när säkerhet eller förebyggande av skador är viktigt.

[Användningsexempel och YAML-konfigurationer (engelska)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Installation och inställningar

Du behöver Home Assistant **2024.12.0** eller senare och en plats inom DWD:s radartäckning. Aktuella data kräver åtkomst till DWD via internet.

1. Sök efter **DWD Rain Radar** under **Inställningar → Marketplace** från och med Home Assistant 2026.11 eller i **HACS** i äldre versioner. Ladda ner integrationen.
2. Starta om Home Assistant. Öppna **Inställningar → Enheter och tjänster → Lägg till integration** och sök efter **DWD Rain Radar**.
3. Namnge platsen och välj den på kartan eller ange koordinaterna. Välj **Fortsätt konfigurera offline** om anslutningen till DWD misslyckas.
4. Välj önskade sensorgrupper. Alla sex sensorgrupper är förvalda.

Välj **Konfigurera** (⚙) vid platsen för att ändra sensorgrupperna. Home Assistant tar bort entiteter för grupper som du väljer bort. Välj **Konfigurera om** i menyn för att ändra namn eller koordinater.

<details>
<summary>Val av sensorgrupper</summary>

![Val av sensorgrupper](images/sv/options.png)

</details>

## Vad visar sensorerna?

| DWD-produkt | Värde för platsen |
| --- | --- |
| RADOLAN RW | Uppmätt nederbörd i mm under den senaste tillgängliga timmen och perioder upp till 48 timmar. Alla perioder slutar vid den senaste mätningen. |
| RADVOR RS | Prognostiserad mängd i mm under den första timmen eller de första två timmarna från analystidpunkten. Vid publicering har en del av den första timmen redan gått. |
| RADVOR RV | Prognostiserad intensitet i mm/h för aktuellt femminutersintervall och om 5, 10 och 15 min. Maxvärdet och utsikterna gäller resten av prognosen, upp till två timmar från analysen. |
| HymecNG | Analys av nederbördstypen nära marken, exempelvis duggregn, snö eller hagel. Den visade typen kan också bero på den aktuella RV-prognosen. |

**Tid till nästa nederbörd** visar minuter till första intervallet med nederbörd och visar 0 under pågående nederbörd. **Nederbördsutsikter** visar om det faller nederbörd nu eller väntas nederbörd senare, även när den exakta starttiden är okänd. **Ingen nederbörd väntas** kräver att prognosen är sammanhängande och torr ända till slutet.

<details>
<summary>Alla 20 entiteter efter sensorgrupp</summary>

**Nederbörd senaste 1 h**

* Nederbörd senaste 1 h [mm]

**Rullande nederbördssummor (senaste 2–48 h)**

* Nederbörd senaste 2 h [mm]
* Nederbörd senaste 3 h [mm]
* Nederbörd senaste 6 h [mm]
* Nederbörd senaste 9 h [mm]
* Nederbörd senaste 12 h [mm]
* Nederbörd senaste 24 h [mm]
* Nederbörd senaste 36 h [mm]
* Nederbörd senaste 48 h [mm]

**Prognostiserade mängder (kommande timme och kommande 2 h)**

* Nederbörd kommande 1 h [mm]
* Nederbörd kommande 2 h [mm]

**Intensitet (nu, om 5, 10 och 15 min, högsta värdet kommande 2 h)**

* Aktuell intensitet [mm/h]
* Intensitet om 5 min [mm/h]
* Intensitet om 10 min [mm/h]
* Intensitet om 15 min [mm/h]
* Högsta intensitet kommande 2 h [mm/h]

**Aktuell nederbördstyp (till exempel regn, snö eller hagel)**

* Aktuell nederbördstyp

**Nederbördshändelser (nederbörd nu, tid till nästa nederbörd och utsikter)**

* Tid till nästa nederbörd [min]
* Nederbörd nu (Binär sensor)
* Nederbördsutsikter

![Sensorvärden för en plats](images/sv/entities.png)

</details>

## Kontrollpanel och automationer

Aktivera gruppen för nederbördshändelser. Exemplen använder **Home**. Om dina entitets-ID:n skiljer sig hittar du dem under **Inställningar → Enheter och tjänster → Entiteter**. Anpassa då YAML-koden.

### Nästa nederbörd på en rad

Välj korttypen **Manuell** på kontrollpanelen och klistra in hela YAML-exemplet. Kortet kan visa **Nu**, **Om 15 min** eller **Ingen nederbörd väntas**. Om bara starttiden är okänd visas ändå utsikterna.

```yaml
type: markdown
title: Nederbörd
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Nu
  {% elif outlook == 'none_expected' %}
    Ingen nederbörd väntas
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Om {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Nederbörd väntas
  {% elif outlook == 'unavailable' %}
    Otillgänglig
  {% else %}
    Okänd
  {% endif %}
```

### Nederbördsvarning

Skapa en tom automation och klistra in exemplet via **Redigera i YAML**. Behåll minuter som enhet för sensorn **Tid till nästa nederbörd**. Meddelandet visas när prognosen kommer in i intervallet 1–15 minuter. Hoppar den direkt till 12 minuter står det 12. Nedräkningen skickar inga fler meddelanden inom intervallet.

```yaml
alias: DWD Rain Radar – Nederbördsvarning
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Nederbörd väntas
      message: >-
        Nederbörd väntas om cirka {{ trigger.to_state.state | int }} min.
```

För en avisering på mobilen, ersätt `persistent_notification.create` med åtgärden för din Companion-app, till exempel `notify.mobile_app_my_phone`. [Mobilaviseringar](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Om du har fönsterkontakter kan du ersätta `message` med följande block och ange deras ID:n. Använd samma indrag som för `title`. Är alla fönster stängda visas bara prognosen.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Nederbörd väntas om cirka {{ trigger.to_state.state | int }} min.
  {% if windows %}Öppna fönster: {{ windows | join(', ') }}.{% endif %}
```

Kontrollera **Nederbörd senaste 24 h** före bevattning. Du kan till exempel korta bevattningstiden om det fallit minst 24 mm. Om Home Assistant kan styra bevattningen kan en automation använda **Nederbörd nu** för att pausa den när nederbörden börjar. Med **Nederbörd kommande 1 h** kan du ange den väntade mängden i mm i meddelandet.

## Uppdatering och felsökning

Sensorerna utvärderas var 30:e sekund. DWD publicerar normalt RV, RS och HymecNG var femte minut och RW var tionde minut. Integrationen tar hänsyn till publiceringsfördröjningen. Bara produkter som minst en plats behöver hämtas. För nederbördstypen används även RV. Saknade RW-timmar hämtas bara om någon plats använder rullande summor.

### När data saknas

* **Installationen misslyckas.** Kontrollera radartäckningen och anslutningen till `opendata.dwd.de`. Vid start kan Home Assistant använda aktuella lokala data. Om ingen vald grupp har användbara data försöker Home Assistant automatiskt igen. Du behöver inte skapa platsen på nytt.
* **En grupp saknas eller är otillgänglig.** Kontrollera alternativen. Data äldre än 39 min för RW eller 13 min för RS, RV och HymecNG är för gamla. Berörda sensorer blir otillgängliga.
* **Summan för 24 eller 48 timmar är okänd.** Saknade timmar hämtas i bakgrunden. Summan visas först när det finns data för varje timme i perioden, även vid torrt väder. Saknade värden räknas inte som 0 mm. Erfarenheten visar att data ibland saknas, särskilt i utkanten av DWD:s radartäckning.

### När typ och intensitet inte stämmer överens

* **Oklassificerad** kan visas om HymecNG anger **Ingen nederbörd** men aktuella RV-data förutser nederbörd under det pågående femminutersintervallet, till exempel 0,02 mm/h. Intensiteten räcker inte för att avgöra typen.
* När signalen ligger under detektionsgränsen för HymecNG visas **Kan inte bestämmas**. Om aktuella RV-data visar att det inte förekommer någon nederbörd under det pågående intervallet visas **Ingen nederbördstyp** i stället.

### Diagnostik och lokalt arkiv

Ladda ned diagnostiken för att se dataålder och fel. Platsens namn och koordinater utelämnas. Granska hela diagnostikfilen innan du delar den offentligt. Säkerhetskopiera berörda filer utanför arkivmapparna innan du löser en konflikt.

**Arkivkonflikt.** Öppna **Inställningar → System → Lagningar** för att se berörda sökvägar och instruktioner för att flytta datamappen.

Ta bort platsen via integrationspostens meny. När sista platsen tagits bort kan du radera mappen med radardata `.cache/dwd_rainradar` i Home Assistants konfigurationskatalog.

## Källor och licens

Data från Deutscher Wetterdienst (DWD). Projektet bygger på **DWD Precipitation** av Hoffmann77. Sedan 2026 har Turavien gjort omfattande ändringar i de härledda filerna och denna README. Projektet ges ut under Apache-licens 2.0. MIT-licenstexten för tidigare wradlib-komponenter finns kvar. [Ursprungligt projekt](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Licenstext för wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Rapportera ett problem eller föreslå en förbättring](https://github.com/Turavien/dwd_rainradar/issues) · [Rapportera en sårbarhet privat](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Säkerhetspolicy](SECURITY.md) · [Testdata och prestandamätningar](tests/fixtures/dwd/README.md)
