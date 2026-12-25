# DWD Rain Radar pro Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Poslední vydání](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Poslední commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Výsledky testů](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Otevřít v HACS nebo Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Spustit nastavení](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Kdy dorazí srážky a kolik jich spadlo za posledních 24 hodin? DWD Rain Radar na obě otázky odpoví přímo v Home Assistantu. Tato nezávislá integrace využívá otevřená radarová data německé meteorologické služby Deutscher Wetterdienst (DWD). Každé místo odpovídá buňce o rozměrech přibližně 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Typické využití

Senzory lze využít k upozornění na očekávané srážky a otevřená okna, ovládání střešních oken a markýz, zavlažování zahrady podle počasí, plánování práce robotických sekaček, upozornění na aktuální sněžení nebo mrznoucí déšť, zobrazení počasí a sledování více míst.

Radarové předpovědi mohou obsahovat nejistoty a mezery v datech. Typ srážek popisuje aktuální situaci, nikoli budoucí typ srážek. Pro aplikace související s bezpečností nebo prevencí škod používejte také místní senzory a ochranné mechanismy.

[Příklady použití a konfigurace YAML (anglicky)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Instalace a nastavení

Potřebujete Home Assistant **2024.12.0** nebo novější a místo v dosahu radarů DWD. Pro aktuální data je nutné připojení k DWD přes internet.

1. Od verze Home Assistant 2026.11 vyhledejte **DWD Rain Radar** v nabídce **Nastavení → Marketplace**, ve starších verzích v **HACS**. Stáhněte integraci.
2. Restartujte Home Assistant. Otevřete **Nastavení → Zařízení a služby → Přidat integraci** a vyhledejte **DWD Rain Radar**.
3. Zadejte název místa a vyberte je na mapě nebo zadejte souřadnice. Pokud se připojení k DWD nezdaří, vyberte **Pokračovat v nastavení offline**.
4. Vyberte požadované skupiny senzorů. Ve výchozím nastavení je vybráno všech šest skupin senzorů.

Skupiny senzorů změníte volbou **Nastavit** (⚙) u daného místa. Home Assistant odstraní entity skupin, jejichž výběr zrušíte. Pro změnu názvu nebo souřadnic vyberte v nabídce **Přenastavit**.

<details>
<summary>Výběr skupin senzorů</summary>

![Výběr skupin senzorů](images/cs/options.png)

</details>

## Co ukazují senzory?

| Produkt DWD | Význam pro dané místo |
| --- | --- |
| RADOLAN RW | Naměřený úhrn srážek v mm za poslední dostupnou hodinu a období až 48 hodin. Všechna období končí okamžikem posledního měření. |
| RADVOR RS | Předpovídaný úhrn v mm za první hodinu nebo za první dvě hodiny od času analýzy. V době zveřejnění už část první hodiny uplynula. |
| RADVOR RV | Předpovídaná intenzita v mm/h pro aktuální pětiminutový interval a za 5, 10 a 15 min. Maximum a výhled pokrývají zbytek předpovědi, nejdéle dvě hodiny od analýzy. |
| HymecNG | Analýza druhu srážek u zemského povrchu, například mrholení, sněžení nebo krupobití. Zobrazený druh srážek někdy zohledňuje i aktuální předpověď RV. |

**Čas do dalších srážek** udává minuty do prvního intervalu se srážkami a během srážek ukazuje 0. Senzor **Výhled srážek** ukazuje, zda se srážky vyskytují nyní nebo se očekávají později, i když přesný čas začátku není znám. Stav **Srážky se neočekávají** vyžaduje souvislá data bez srážek až do konce předpovědi.

<details>
<summary>Všech 20 entit podle skupin senzorů</summary>

**Úhrn za poslední hodinu**

* Úhrn za poslední hodinu [mm]

**Klouzavé úhrny (za poslední 2–48 h)**

* Úhrn za poslední 2 h [mm]
* Úhrn za poslední 3 h [mm]
* Úhrn za posledních 6 h [mm]
* Úhrn za posledních 9 h [mm]
* Úhrn za posledních 12 h [mm]
* Úhrn za posledních 24 h [mm]
* Úhrn za posledních 36 h [mm]
* Úhrn za posledních 48 h [mm]

**Předpovídané úhrny (na příští hodinu a na příští 2 h)**

* Úhrn na příští hodinu [mm]
* Úhrn na příští 2 h [mm]

**Intenzita (nyní, za 5, 10 a 15 min, maximum v příštích 2 h)**

* Aktuální intenzita [mm/h]
* Intenzita za 5 min [mm/h]
* Intenzita za 10 min [mm/h]
* Intenzita za 15 min [mm/h]
* Nejvyšší intenzita v příštích 2 h [mm/h]

**Aktuální druh srážek (např. déšť, sníh nebo kroupy)**

* Aktuální druh srážek

**Srážkové události (srážky nyní, čas do dalších srážek a výhled)**

* Čas do dalších srážek [min]
* Srážky nyní (Binární senzor)
* Výhled srážek

![Údaje senzorů pro jedno místo](images/cs/entities.png)

</details>

## Přehled a automatizace

Povolte skupinu srážkových událostí. Příklady používají místo **Home**. Pokud se vaše ID liší, najdete je v části **Nastavení → Zařízení a služby → Entity**. Upravte podle nich YAML.

### Další srážky na jednom řádku

V přehledu vyberte kartu typu **Ruční** a vložte celý příklad YAML. Karta může zobrazit **Nyní**, **Za 15 min** nebo **Srážky se neočekávají**. Pokud chybí pouze čas začátku, karta zobrazí výhled. V Home Assistantu 2024.12.0 se tento typ karty jmenuje **Manuální**.

```yaml
type: markdown
title: Srážky
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Nyní
  {% elif outlook == 'none_expected' %}
    Srážky se neočekávají
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Za {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Očekávají se srážky
  {% elif outlook == 'unavailable' %}
    Nedostupné
  {% else %}
    Neznámý
  {% endif %}
```

### Upozornění na srážky

Vytvořte prázdnou automatizaci a přes volbu **Upravit v YAML** vložte příklad. U senzoru **Čas do dalších srážek** ponechte jako jednotku minuty. Upozornění se zobrazí při vstupu do rozmezí 1 až 15 minut. Při skoku přímo na 12 minut uvede zpráva 12. Během odpočtu v tomto rozmezí se neopakuje.

```yaml
alias: DWD Rain Radar – Upozornění na srážky
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Očekávají se srážky
      message: >-
        Srážky se očekávají přibližně za {{ trigger.to_state.state | int }} min.
```

Pro upozornění na telefonu nahraďte `persistent_notification.create` akcí aplikace Companion, například `notify.mobile_app_my_phone`. [Mobilní oznámení](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Máte-li okenní kontakty, nahraďte `message` následujícím blokem a zadejte ID svých senzorů. Dodržte stejné odsazení jako u `title`. Jsou-li všechna okna zavřená, zobrazí se jen předpověď.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Srážky se očekávají přibližně za {{ trigger.to_state.state | int }} min.
  {% if windows %}Otevřená okna: {{ windows | join(', ') }}.{% endif %}
```

Před zaléváním zkontrolujte **Úhrn za posledních 24 h**. Cyklus můžete například zkrátit, pokud spadlo alespoň 24 mm. Pokud Home Assistant dokáže ovládat závlahu, může ji automatizace se senzorem **Srážky nyní** pozastavit při začátku srážek. Pomocí **Úhrn na příští hodinu** můžete do upozornění přidat očekávaný úhrn v mm.

## Aktualizace a řešení potíží

Senzory se vyhodnocují každých 30 sekund. DWD obvykle zveřejňuje RV, RS a HymecNG každých pět minut a RW každých deset. Integrace zohledňuje prodlevu zveřejnění. Stahují se jen produkty potřebné alespoň pro jedno místo. Pro určení druhu srážek se používá také RV. Chybějící hodiny RW se doplňují jen tehdy, když některé místo používá klouzavé úhrny.

### Když chybějí data

* **Nastavení se nezdařilo.** Ověřte pokrytí radarem a dostupnost `opendata.dwd.de`. Při spuštění může Home Assistant využít aktuální místní data. Pokud žádná vybraná skupina nemá použitelná data, pokus automaticky zopakuje. Místo nemusíte vytvářet znovu.
* **Skupina chybí nebo je nedostupná.** Zkontrolujte možnosti místa. Data starší než 39 min u RW nebo 13 min u RS, RV a HymecNG jsou zastaralá. Dotčené senzory jsou pak nedostupné.
* **Úhrn za 24 nebo 48 h není znám.** Chybějící hodiny se stahují na pozadí. Úhrn se zobrazí až po získání údajů za všechny hodiny daného období, a to i za sucha. Chybějící údaj se nepočítá jako 0 mm. Podle zkušeností se mezery v datech občas objevují zejména na okrajích radarového pokrytí DWD.

### Když druh a intenzita srážek nesouhlasí

* **Nezařazeno** se může zobrazit, pokud HymecNG hlásí **Beze srážek**, ale čerstvá data RV předpovídají pro aktuální pětiminutový interval srážky, například 0,02 mm/h. Samotná intenzita druh srážek neurčuje.
* Pokud je signál pod mezí detekce systému HymecNG, zobrazí se **Nelze určit**. Pokud však aktuální data RV ukazují, že v tomto intervalu nejsou žádné srážky, zobrazí se místo toho **Žádný druh srážek**.

### Diagnostika a místní archiv

Stáhněte diagnostiku integrace, kde najdete stáří dat a chyby. Název místa a souřadnice jsou vynechány. Před zveřejněním zkontrolujte celý diagnostický soubor. Před řešením konfliktu zálohujte dotčené soubory mimo složky archivu.

**Konflikt archivu.** V části **Nastavení → Systém → Opravy** najdete dotčené cesty a pokyny pro přesun složky s daty.

Místo odeberte z nabídky položky integrace. Po odebrání posledního místa lze smazat složku s radarovými daty `.cache/dwd_rainradar` v konfiguračním adresáři Home Assistantu.

## Zdroje a licence

Data poskytuje Deutscher Wetterdienst (DWD). Projekt vychází z **DWD Precipitation** od Hoffmann77. Od roku 2026 Turavien podstatně upravil odvozené soubory i tento README. Projekt se šíří pod licencí Apache 2.0 a zachovává licenční oznámení MIT dřívějších součástí wradlib. [Původní projekt](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Oznámení wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Nahlásit problém nebo navrhnout zlepšení](https://github.com/Turavien/dwd_rainradar/issues) · [Soukromě nahlásit zranitelnost](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Zásady zabezpečení](SECURITY.md) · [Testovací data a měření výkonu](tests/fixtures/dwd/README.md)
