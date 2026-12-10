# DWD Regenradar - Anwendungsbeispiele

[English](README.md) · [Integrationsdokumentation](../../README.de.md)

Diese optionalen Beispiele verwenden Home Assistant ab Version 2024.12.0.
Sie werden durch die Integration weder automatisch installiert noch aktiviert.

## Einrichtung

1. Aktiviere die benötigten Sensorgruppen für deinen Radarstandort.
2. Öffne das gewünschte YAML-Beispiel.
3. Erstelle in Home Assistant eine leere Automation und verwende
   In YAML bearbeiten. Für das Dashboard-Beispiel erstelle stattdessen
   eine manuelle Dashboard-Karte.
4. Ersetze sämtliche Beispiel-Entitäts-IDs durch die tatsächlich
   vorhandenen Entitäts-IDs.
5. Prüfe und teste die Konfiguration, bevor du die automatische
   Steuerung aktivierst.

Die Entitäts-IDs sind Platzhalter. Für die Gerätesteuerung benötigst du
zusätzlich kompatible, in Home Assistant eingebundene Geräte.

## Beispiele

| Beispiel | Benötigte Radar-Sensorgruppen | Zweck |
| --- | --- | --- |
| [Regenvorwarnung](rain_notification.yaml) | Niederschlagsereignis | Benachrichtigung beim Eintritt in das Vorwarnfenster von 15 Minuten. |
| [Offene Fenster](open_windows.yaml) | Niederschlagsereignis | Benachrichtigung bei erwartetem Niederschlag und mindestens einem geöffneten überwachten Fenster. |
| [Dachfenster](roof_windows.yaml) | Niederschlagsereignis | Schließanforderung für ein geöffnetes Dachfenster. |
| [Markisen](awnings.yaml) | Niederschlagsereignis | Einfahranforderung für eine ausgefahrene Markise. |
| [Bewässerung](irrigation.yaml) | Niederschlagsereignis, rollierende Mengen, Vorhersagemengen | Separaten Bewässerungszyklus unter geeigneten Bedingungen freigeben. |
| [Mähroboter](lawn_mower.yaml) | Niederschlagsereignis | Einen gerade mähenden Roboter zur Ladestation zurückschicken. |
| [Winterlicher Niederschlag](winter_notification.yaml) | Aktuelle Niederschlagsart | Hinweise auf aktuell erkannten Schnee, Schneeregen, gefrierenden Regen oder gefrierenden Sprühregen. |
| [Mehrere Standorte](multiple_locations.yaml) | Niederschlagsereignis an beiden Standorten | Unabhängige Vorwarnungen für Zuhause und Arbeitsplatz. |
| [Wetterdashboard](weather_dashboard.yaml) | Niederschlagsereignis, Intensitäten, rollierende Mengen, Vorhersagemengen | Aktuelle, historische und prognostizierte Niederschlagswerte anzeigen. |

## Wichtige Einschränkungen

- Verwende Minuten für den Countdown, Millimeter für Niederschlagsmengen
  und Millimeter pro Stunde für Intensitäten.
- Template-Auslöser reagieren auf den Wechsel ihrer Bedingung von
  falsch zu wahr. Solange sie wahr bleibt, wird die Aktion nicht
  fortlaufend wiederholt.
- Die Fensterbenachrichtigung reagiert, sobald die kombinierte Bedingung
  aus Vorhersage und geöffnetem Fenster erfüllt ist. Unbekannte
  Fensterzustände werden nicht als geöffnet interpretiert.
- Gerätesteuerungen prüfen den Gerätezustand zum Auslösezeitpunkt.
  Sie erzwingen nicht fortlaufend den geschlossenen Zustand und öffnen
  Fenster nicht automatisch wieder oder starten Geräte erneut.
- Radardaten können für einzelne Standorte unvollständig oder ungenau
  sein. Unabhängige lokale Regen- und Sicherheitssensoren, manuelle
  Bedienmöglichkeiten, Einklemmschutz und vorgeschriebene
  Schutzmechanismen müssen erhalten bleiben.
- Die winterliche Niederschlagsart ist eine aktuelle Radaranalyse,
  keine Vorhersage zukünftiger Niederschlagsarten und kein Nachweis
  von Straßenglätte.

## Bewässerung einrichten

Erstelle einen Helfer vom Typ Schalter (input_boolean), der eine
Bewässerungsanforderung darstellt. Eine separate Zeitsteuerung oder
manuelle Aktion kann ihn von aus auf ein schalten. Vor einer weiteren
Anforderung muss er wieder auf aus gesetzt werden.

Erstelle ein separates Bewässerungsskript mit definierter maximaler
Laufzeit und zuverlässiger Abschaltung. Ersetze die Beispiel-Entitäts-ID
des Skripts durch dessen tatsächliche ID.

Das Beispiel gibt den Start nur frei, wenn weder aktuell Niederschlag
fällt noch welcher erwartet wird, die verfügbare Niederschlagsmenge
der letzten 24 Stunden unter 5 mm und die Vorhersagemenge der ersten
Stunde unter 1 mm liegt.

Diese Schwellenwerte dienen lediglich als Beispiel und sind keine
allgemeingültige Bewässerungsempfehlung. Passe sie an Boden, Pflanzen,
Jahreszeit und Bewässerungstechnik an.

Die Vorhersagemenge bezieht sich auf den DWD-Analysezeitpunkt und nicht
zwingend auf den Beginn der Bewässerung.

Fehlende, nicht verfügbare, negative oder in falschen Einheiten
vorliegende Mengen verhindern die Startfreigabe. Die Abschaltung
eines laufenden Zyklus muss die separate Steuerung übernehmen.

## Benachrichtigungen und Tests

Die Beispiele erzeugen dauerhafte Benachrichtigungen in Home Assistant.
Bei Bedarf kannst du die Benachrichtigungsaktion durch die Aktion
deiner eingerichteten Smartphone-Benachrichtigung ersetzen.

Die YAML-Beispiele verwenden englische Meldungstexte, die du anpassen kannst.

Automatisierte Tests laden die veröffentlichten Beispiele in
Home-Assistant-Testumgebungen und prüfen ihre Aktionsaufrufe und
Template-Ergebnisse. Physische Geräte werden dabei nicht betätigt.
