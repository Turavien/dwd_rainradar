# DWD Regenradar für Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Aktuelles Release](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Letzter Commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ab 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache-Lizenz 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Testergebnisse](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Repository in HACS oder Marketplace öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Einrichtung in Home Assistant starten](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Wann kommt der nächste Niederschlag und wie viel ist in den letzten 24 Stunden gefallen? DWD Regenradar beantwortet beides für einen Standort deiner Wahl in Home Assistant. Die unabhängige Integration nutzt die offenen Radardaten des Deutschen Wetterdienstes (DWD). Ein Standort entspricht einer Rasterzelle von etwa 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Typische Anwendungen

Nutze die Sensoren für Regenvorwarnungen und Hinweise auf offene Fenster, die Steuerung von Dachfenstern und Markisen, wetterabhängige Gartenbewässerung, die Planung von Mährobotereinsätzen, Hinweise auf aktuellen Schneefall oder gefrierenden Regen, Wetterdashboards und die Überwachung mehrerer Standorte.

Radarvorhersagen können Unsicherheiten und Datenlücken enthalten. Die Niederschlagsart beschreibt die aktuelle Situation, nicht die zukünftige Niederschlagsart. Verwende bei sicherheits- oder schadensrelevanten Anwendungen ergänzend lokale Sensoren und Schutzmechanismen.

[Anwendungsbeispiele und YAML-Konfigurationen (Deutsch)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.de.md)

## Installation und Einrichtung

Du brauchst Home Assistant ab **2024.12.0** und einen Standort im DWD-Radargebiet. Für aktuelle Radardaten benötigt Home Assistant eine Internetverbindung zum DWD.

1. Suche ab Home Assistant 2026.11 unter **Einstellungen → Marketplace** nach **DWD Rain Radar**. In älteren Versionen findest du die Integration in **HACS**. Lade sie herunter.
2. Starte Home Assistant neu. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen** und suche nach **DWD Regenradar**.
3. Vergib einen Namen und wähle den Standort auf der Karte oder gib seine Koordinaten ein. Scheitert die Verbindung zum DWD, kannst du **Einrichtung offline fortsetzen** auswählen.
4. Wähle die gewünschten Sensorgruppen. Alle sechs sind vorausgewählt.

Über **Konfigurieren** (⚙) am Standort kannst du Sensorgruppen an- oder abwählen. Home Assistant entfernt die Entitäten abgewählter Gruppen. Über **Neu konfigurieren** änderst du den Namen oder die Koordinaten.

<details>
<summary>Sensorgruppen auswählen</summary>

![Sensorgruppen auswählen](images/de/options.png)

</details>

## Was zeigen die Sensoren?

| DWD-Produkt | Was der Wert für deinen Standort bedeutet |
| --- | --- |
| RADOLAN RW | Gemessene Niederschlagsmenge in **mm** für die letzte verfügbare Stunde und für Zeiträume bis 48 Stunden. Alle Zeiträume enden mit der jüngsten Messung. |
| RADVOR RS | Erwartete Menge in **mm** für die ersten ein oder zwei Stunden ab dem DWD-Analysezeitpunkt. Ein Teil der ersten Stunde ist bei Veröffentlichung bereits verstrichen. |
| RADVOR RV | Erwartete Intensität in **mm/h** für das aktuelle Fünf-Minuten-Intervall und für +5, +10 und +15 Minuten. Höchstwert und Ausblick beziehen sich auf die verbleibende Vorhersage, maximal zwei Stunden ab Analysezeitpunkt. |
| HymecNG | Analyse der **Niederschlagsart** in Bodennähe, etwa Sprühregen, Schnee oder Hagel. Bei der Anzeige berücksichtigt die Integration in bestimmten Fällen auch die aktuelle RV-Vorhersage. |

**Nächster Niederschlag in** zählt die Minuten bis zum ersten nassen Intervall und zeigt bei laufendem Niederschlag `0`. **Ausblick** zeigt, ob Niederschlag gerade fällt oder später erwartet wird. Das ist auch dann möglich, wenn wegen einer Datenlücke der genaue Beginn offen ist. **Kein Niederschlag erwartet** erscheint nur, wenn der verbleibende Vorhersagezeitraum lückenlos trocken ist.

<details>
<summary>Alle 20 Entitäten nach Sensorgruppe und eine Beispielansicht</summary>

**Menge letzte 1 Std**

* Menge letzte 1 Std [mm]

**Rollierende Mengen (letzte 2–48 Std)**

* Menge letzte 2 Std [mm]
* Menge letzte 3 Std [mm]
* Menge letzte 6 Std [mm]
* Menge letzte 9 Std [mm]
* Menge letzte 12 Std [mm]
* Menge letzte 24 Std [mm]
* Menge letzte 36 Std [mm]
* Menge letzte 48 Std [mm]

**Vorhersagemengen (nächste 1 und 2 Std)**

* Menge nächste 1 Std [mm]
* Menge nächste 2 Std [mm]

**Intensitäten (jetzt, +5, +10, +15 Min, Maximum nächste 2 Std)**

* Aktuelle Intensität [mm/h]
* Intensität in 5 Min [mm/h]
* Intensität in 10 Min [mm/h]
* Intensität in 15 Min [mm/h]
* Maximale Intensität nächste 2 Std [mm/h]

**aktuelle Niederschlagsart (z. B. Regen, Schnee oder Hagel)**

* aktuelle Niederschlagsart

**Niederschlagsereignis (aktiv, nächster Niederschlag, Ausblick)**

* Nächster Niederschlag in [min]
* Niederschlag jetzt (Binärsensor)
* Ausblick

![Sensoren eines Standorts mit Intensität, Niederschlagsmengen und Ausblick](images/de/entities.png)

</details>

## Dashboard und Automationen

Aktiviere für beide Beispiele die Gruppe **Niederschlagsereignis**. Die Beispiele verwenden den Standort **Home**. Falls deine Entitäts-IDs abweichen, findest du sie unter **Einstellungen → Geräte & Dienste → Entitäten**. Passe sie dann im YAML an.

### Eine Zeile für den nächsten Niederschlag

Füge im Dashboard eine Karte vom Typ **Manuell** hinzu und setze das gesamte YAML ein. Die Karte zeigt beispielsweise **Jetzt**, **In 15 min** oder **Kein Niederschlag erwartet**. Ist nur der Zeitpunkt unklar, bleibt der Ausblick sichtbar.

```yaml
type: markdown
title: Niederschlag
content: |-
  {% set outlook = states('sensor.home_ausblick') %}
  {% set timer = 'sensor.home_nachster_niederschlag_in' %}
  {% if outlook == 'active' %}
    Jetzt
  {% elif outlook == 'none_expected' %}
    Kein Niederschlag erwartet
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    In {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Niederschlag erwartet
  {% elif outlook == 'unavailable' %}
    Nicht verfügbar
  {% else %}
    Unbekannt
  {% endif %}
```

### Vorwarnung bis zu 15 Minuten vorher

Erstelle eine leere Automation und füge das Beispiel über **In YAML bearbeiten** ein. Verwende für **Nächster Niederschlag in** die Standardeinheit Minuten. Die Meldung erscheint in Home Assistant, sobald die Vorhersage in das Zeitfenster von 1 bis 15 Minuten wechselt. Springt sie direkt auf 12 Minuten, meldet sie 12. Beim weiteren Herunterzählen erscheint keine zweite Meldung.

```yaml
alias: DWD Regenradar – Vorwarnung
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_nachster_niederschlag_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Niederschlag erwartet
      message: >-
        Niederschlag in etwa {{ trigger.to_state.state | int }} min erwartet.
```

Für eine Push-Nachricht auf dem Handy ersetze `persistent_notification.create` durch die Benachrichtigungsaktion deiner eingerichteten Companion App, etwa `notify.mobile_app_mein_handy`. [Push-Mitteilungen einrichten](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

**Mit Fensterkontakten** kannst du zusätzlich die Namen der gerade offenen Fenster nennen. Ersetze in der Aktion das Feld `message` durch diesen Block und trage deine Kontaktsensoren ein. Rücke `message` genauso weit ein wie `title`. Sind alle Fenster geschlossen, erscheint nur die Vorwarnung.

```yaml
message: >-
  {% set windows = expand('binary_sensor.fenster_kuche', 'binary_sensor.fenster_buro')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Niederschlag in etwa {{ trigger.to_state.state | int }} min erwartet.
  {% if windows %}Offene Fenster: {{ windows | join(', ') }}.{% endif %}
```

**Für den Garten** kannst du vor dem nächsten Bewässerungszyklus **Menge letzte 24 Std** prüfen und die Laufzeit beispielsweise ab 24 mm verkürzen. Zum Pausieren bei einsetzendem Niederschlag nutze **Niederschlag jetzt**. **Menge nächste 1 Std** liefert dazu eine Prognose in mm für die Benachrichtigung. Damit Home Assistant die Laufzeit ändern oder einen laufenden Zyklus pausieren kann, muss deine Bewässerungssteuerung eingebunden sein.

## Aktualisierung und Fehlerbehebung

Alle 30 Sekunden wertet die Integration die vorhandenen Daten neu aus. Der DWD veröffentlicht RV, RS und HymecNG üblicherweise alle fünf Minuten und RW alle zehn Minuten. Die Integration berücksichtigt die Veröffentlichungsverzögerung. Sie lädt nur die Produkte, die mindestens ein Standort benötigt. Für die Niederschlagsart nutzt sie neben HymecNG auch RV. Fehlende Stunden im RW-Archiv lädt sie nur dann im Hintergrund nach, wenn mindestens ein Standort rollierende Mengen verwendet.

### Wenn Daten fehlen

* **Der Standort startet nicht.** Prüfe, ob er im DWD-Radargebiet liegt und Home Assistant `opendata.dwd.de` erreichen kann. Beim Start kann die Integration aktuelle Daten aus dem lokalen Archiv verwenden. Liefert keine der gewählten Gruppen verwertbare Daten, versucht Home Assistant es automatisch erneut. Du musst den Standort dafür nicht neu anlegen.
* **Eine Entität fehlt.** Prüfe unter **Konfigurieren**, ob die zugehörige Sensorgruppe ausgewählt ist.
* **Nicht verfügbar** bedeutet beispielsweise, dass die Radardaten zu alt sind. Für RW liegt die Grenze bei 39 Minuten, für RS, RV und HymecNG bei 13 Minuten. Sensoren mit aktuellen Daten können weiter Werte liefern.
* **Unbekannt** kann auch bei aktuellen Radardaten erscheinen. Fehlt etwa eine Stunde für die 24-Stunden-Menge, bleibt die Summe unbekannt, bis alle benötigten Stunden vorliegen. Eine Datenlücke zählt nicht als 0 mm. Erfahrungsgemäß können besonders an den Rändern des DWD-Radargebiets gelegentlich Datenlücken auftreten.

### Wenn Niederschlagsart und Intensität voneinander abweichen

HymecNG analysiert die Niederschlagsart in Bodennähe. RV liefert die vorhergesagte Intensität für das aktuelle Fünf-Minuten-Intervall. Beide können voneinander abweichen.

* **Nicht klassifiziert** erscheint unter anderem, wenn HymecNG *Kein Niederschlag* meldet, aktuelle RV-Daten aber Niederschlag anzeigen, etwa 0,02 mm/h. Die Niederschlagsart lässt sich daraus nicht ableiten.
* **Nicht bestimmbar** erscheint, wenn das Signal bei HymecNG unter der Nachweisgrenze liegt. Zeigen aktuelle RV-Daten für das laufende Intervall keinen Niederschlag an, erscheint stattdessen **keine Niederschlagsart**.

### Diagnose und lokales Archiv

Über den Integrationseintrag kannst du Diagnosedaten mit Produktalter und Fehlerangaben herunterladen. Die Integration gibt darin weder Standortnamen noch Koordinaten aus. Prüfe die gesamte Datei, bevor du sie öffentlich teilst.

Bei einem **Archivkonflikt** zeigt Home Assistant unter **Einstellungen → System → Reparaturen** die betroffenen Pfade an. Sichere die Dateien außerhalb der Archivverzeichnisse, bevor du den dortigen Hinweisen folgst.

Du kannst einen Standort über das Menü seines Integrationseintrags löschen. Nach dem Entfernen des letzten Standorts kannst du das Verzeichnis mit den lokal gespeicherten Radardaten `.cache/dwd_rainradar` im Home-Assistant-Konfigurationsverzeichnis bei Bedarf löschen.

## Herkunft und Lizenz

Datenquelle ist der Deutsche Wetterdienst. Das Projekt entstand aus **DWD Precipitation** von Hoffmann77. Turavien hat die daraus übernommenen Dateien und diese README seit 2026 wesentlich überarbeitet. Es gilt die Apache-Lizenz 2.0. Der MIT-Hinweis für frühere wradlib-Bestandteile ist im Repository enthalten. [Ursprungsprojekt](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache-Lizenz](LICENSE) · [wradlib-Lizenzhinweis](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Fehler melden oder Vorschlag einreichen](https://github.com/Turavien/dwd_rainradar/issues) · [Sicherheitslücke vertraulich melden](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Sicherheitshinweise](SECURITY.md) · [DWD-Testdaten und Laufzeitmessungen](tests/fixtures/dwd/README.md)
