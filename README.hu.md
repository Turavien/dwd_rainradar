# DWD Rain Radar a Home Assistanthoz

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Legújabb kiadás](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Utolsó commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Teszteredmények](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Megnyitás HACS-ban vagy a Marketplace-en](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Beállítás indítása](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Mikor érkezik csapadék a kiválasztott helyre, és mennyi hullott az elmúlt 24 órában? A DWD Rain Radar mindkét kérdésre választ ad a Home Assistantban. Ez a független integráció a német nemzeti meteorológiai szolgálat, a Deutscher Wetterdienst (DWD) nyílt radaradatait használja. Minden helyhez egy körülbelül 1 × 1 km-es rácscella tartozik. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Tipikus felhasználási lehetőségek

Használd az érzékelőket csapadék-előrejelzési és nyitott ablakokra vonatkozó értesítésekhez, tetőablakok és napellenzők vezérléséhez, időjárásfüggő kerti öntözéshez, robotfűnyírók működésének tervezéséhez, aktuális havazásról vagy ónos esőről szóló értesítésekhez, időjárási vezérlőpultokhoz és több hely megfigyeléséhez.

A radar-előrejelzések bizonytalanságokat és adathiányokat tartalmazhatnak. A csapadék típusa az aktuális helyzetet írja le, nem a jövőbeli csapadék típusát. Biztonsági vagy kármegelőzési célokra használj további helyi érzékelőket és védelmi mechanizmusokat.

[Felhasználási példák és YAML-konfigurációk (angolul)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Telepítés és beállítás

Home Assistant **2024.12.0** vagy újabb verzió és a DWD radarjaival lefedett területen lévő hely szükséges. A friss adatokhoz interneten keresztül kell elérni a DWD-t.

1. A Home Assistant 2026.11-es verziójától a **Beállítások → Marketplace** menüben, régebbi verziókban a **HACS** felületén keresd meg a **DWD Rain Radar** integrációt, és töltsd le.
2. Indítsd újra a Home Assistantot. Nyisd meg a **Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása** menüpontot, és keress rá a **DWD Rain Radar** névre.
3. Nevezd el a helyet, és válaszd ki a térképen, vagy add meg a koordinátáit. Ha nem sikerül csatlakozni a DWD-hez, válaszd az **Beállítás folytatása offline módban** lehetőséget.
4. Válaszd ki a kívánt érzékelőcsoportokat. Alapértelmezésben mind a hat érzékelőcsoport ki van jelölve.

Az érzékelőcsoportok módosításához válaszd a hely mellett a **Konfigurálás** (⚙) lehetőséget. A Home Assistant eltávolítja a kikapcsolt csoportok entitásait. A név vagy a koordináták módosításához válaszd a menüben az **Újrakonfigurálás** lehetőséget.

<details>
<summary>Érzékelőcsoportok kiválasztása</summary>

![Érzékelőcsoportok kiválasztása](images/hu/options.png)

</details>

## Mit mutatnak az érzékelők?

| DWD-termék | Mit jelent az érték a kiválasztott helyen? |
| --- | --- |
| RADOLAN RW | Mért csapadékösszeg mm-ben a legutolsó elérhető órára és legfeljebb 48 órás időszakokra. Minden időszak az utolsó mérés időpontjában végződik. |
| RADVOR RS | Várható csapadékösszeg mm-ben az elemzés időpontjától számított első egy, illetve két órára. Közzétételkor az első óra egy része már eltelt. |
| RADVOR RV | Várható intenzitás mm/h-ban az aktuális ötperces időszakra, valamint 5, 10 és 15 perccel későbbre. A maximum és a kilátások a hátralévő időre vonatkoznak, legfeljebb az elemzéstől számított két óráig. |
| HymecNG | A felszín közelében észlelt csapadékfajta, például szitálás, hó vagy jégeső elemzése. A kijelzett csapadékfajtát az aktuális RV-előrejelzés is befolyásolhatja. |

Az első csapadékos időszak kezdetéig hátralévő perceket a következő érzékelő mutatja: **A következő csapadékig hátralévő idő**. Csapadék idején az értéke 0. A **Csapadékkilátások** érzékelő akkor is jelzi, hogy hullik-e éppen csapadék, vagy várható-e később, ha a kezdet pontos ideje ismeretlen. A **Nem várható csapadék** állapothoz a teljes hátralévő időszakra megszakítás nélküli, száraz időt jelző adatsor kell.

<details>
<summary>Mind a 20 entitás érzékelőcsoportonként</summary>

**Csapadék az elmúlt 1 órában**

* Csapadék az elmúlt 1 órában [mm]

**Gördülő csapadékösszegek (az elmúlt 2–48 órára)**

* Csapadék az elmúlt 2 órában [mm]
* Csapadék az elmúlt 3 órában [mm]
* Csapadék az elmúlt 6 órában [mm]
* Csapadék az elmúlt 9 órában [mm]
* Csapadék az elmúlt 12 órában [mm]
* Csapadék az elmúlt 24 órában [mm]
* Csapadék az elmúlt 36 órában [mm]
* Csapadék az elmúlt 48 órában [mm]

**Várható csapadékösszegek (a következő 1 és 2 órára)**

* Csapadék a következő 1 órában [mm]
* Csapadék a következő 2 órában [mm]

**Intenzitás (most, 5, 10 és 15 perc múlva, maximum a következő 2 órában)**

* Jelenlegi intenzitás [mm/h]
* Intenzitás 5 perc múlva [mm/h]
* Intenzitás 10 perc múlva [mm/h]
* Intenzitás 15 perc múlva [mm/h]
* Legnagyobb intenzitás a következő 2 órában [mm/h]

**Jelenlegi csapadékfajta (például eső, hó vagy jégeső)**

* Jelenlegi csapadékfajta

**Csapadékesemények (jelenlegi csapadék, a következő csapadékig hátralévő idő, kilátások)**

* A következő csapadékig hátralévő idő [min]
* Jelenleg van csapadék (Bináris érzékelő)
* Csapadékkilátások

![Egy helyhez tartozó érzékelők értékei](images/hu/entities.png)

</details>

## Vezérlőpult és automatizálások

Kapcsold be a csapadékesemények csoportját. A példákban a hely neve **Home**. Ha mások az entitásazonosítóid, keresd meg őket a **Beállítások → Eszközök és szolgáltatások → Entitások** menüben, és módosítsd a YAML-kódot.

### A következő csapadék egy sorban

A vezérlőpulton válaszd a **Kézi** kártyatípust, és illeszd be a teljes YAML-kódot. A kártyán például ezek jelenhetnek meg: **Most**, **15 min múlva**, **Nem várható csapadék**. Ha csak a kezdési idő ismeretlen, a kártya a kilátásokat mutatja.

```yaml
type: markdown
title: Csapadék
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Most
  {% elif outlook == 'none_expected' %}
    Nem várható csapadék
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    {{ states(timer, with_unit=true) }} múlva
  {% elif outlook == 'expected' %}
    Csapadék várható
  {% elif outlook == 'unavailable' %}
    Nem elérhető
  {% else %}
    Ismeretlen
  {% endif %}
```

### Csapadékértesítés

Hozz létre egy üres automatizálást, válaszd a **Szerkesztés YAML-ként** lehetőséget, és illeszd be a példát. A perceket ennél az érzékelőnél tartsd meg mértékegységként: **A következő csapadékig hátralévő idő**. Az értesítés akkor érkezik, amikor az idő az 1–15 perces tartományba kerül. Ha rögtön 12 percre ugrik, az üzenetben 12 szerepel. A visszaszámlálás a tartományon belül nem küld újabb értesítést.

```yaml
alias: DWD Rain Radar – Csapadékértesítés
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Csapadék várható
      message: >-
        Körülbelül {{ trigger.to_state.state | int }} perc múlva csapadék várható.
```

Telefonos értesítéshez a `persistent_notification.create` helyett használd a Companion alkalmazás értesítési műveletét, például a `notify.mobile_app_my_phone` műveletet. [Mobilértesítések](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Ha vannak ablaknyitás-érzékelőid, cseréld a `message` mezőt az alábbi blokkra, és írd be a saját azonosítóidat. A behúzása egyezzen meg a `title` mezőével. Ha minden ablak zárva van, csak az előrejelzés jelenik meg.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Körülbelül {{ trigger.to_state.state | int }} perc múlva csapadék várható.
  {% if windows %}Nyitott ablakok: {{ windows | join(', ') }}.{% endif %}
```

Öntözés előtt ellenőrizd a **Csapadék az elmúlt 24 órában** érzékelő értékét. Ha legalább 24 mm hullott, például lerövidítheted az öntözést. Ha a Home Assistant vezérelni tudja az öntözőrendszert, egy automatizálás a **Jelenleg van csapadék** érzékelő alapján szüneteltetheti az öntözést a csapadék kezdetekor. A **Csapadék a következő 1 órában** érzékelővel a várható mennyiséget is megadhatod az értesítésben, mm-ben.

## Frissítés és hibaelhárítás

Az érzékelők kiértékelése 30 másodpercenként történik. A DWD általában ötpercenként teszi közzé az RV, RS és HymecNG, tízpercenként pedig az RW adatait. Az integráció figyelembe veszi a közzétételi késést. Csak a legalább egy helyhez szükséges termékek töltődnek le. A csapadékfajtához az RV adatai is kellenek. A hiányzó RW-órák pótlására csak akkor kerül sor, ha legalább egy helyen gördülő összegeket használsz.

### Ha hiányoznak az adatok

* **Sikertelen beállítás.** Ellenőrizd a radarlefedettséget és az `opendata.dwd.de` elérhetőségét. Induláskor a Home Assistant felhasználhatja a friss helyi adatokat. Ha egyik kiválasztott csoporthoz sincs használható adat, automatikusan újrapróbálkozik. Nem kell újra hozzáadnod a helyet.
* **Hiányzó vagy elérhetetlen csoport.** Ellenőrizd a beállításokat. Az RW adatai 39 perc, az RS, RV és HymecNG adatai 13 perc után elavulnak. Az érintett érzékelők elérhetetlenné válnak.
* **Ismeretlen 24 vagy 48 órás összeg.** A hiányzó órák adatai a háttérben töltődnek le. Az összeg csak akkor jelenik meg, ha az időszak minden órájáról van adat, száraz időben is. A hiányzó adat nem számít 0 mm-nek. Tapasztalataink szerint főleg a DWD radarjaival lefedett terület szélein fordulhat elő időnként adathiány.

### Ha eltér a csapadékfajta és az intenzitás

* A kijelzett állapot **Nem besorolt** lehet, ha a HymecNG szerint **Nincs csapadék**, de a friss RV-adatok az aktuális ötperces időszakra csapadékot jeleznek, például 0,02 mm/h intenzitással. Az intenzitásból önmagában nem derül ki a csapadék fajtája.
* Ha a jel a HymecNG érzékelési küszöbe alatt van, a kijelzett állapot **Nem határozható meg**. Ha a friss RV-adatok szerint a jelenlegi időszakban nincs csapadék, akkor helyette a **Nincs csapadékfajta** állapot jelenik meg.

### Diagnosztika és helyi archívum

Az integráció letölthető diagnosztikája tartalmazza az adatok korát és a hibákat. A hely neve és koordinátái kimaradnak. Közzététel előtt nézd át a teljes diagnosztikai fájlt. Ütközés esetén először készíts biztonsági másolatot az érintett fájlokról az archívum mappáin kívül.

**Archívumütközés.** A **Beállítások → Rendszer → Javítások** menüpontban találod az érintett elérési utakat és az adatkönyvtár áthelyezésének lépéseit.

A helyet az integráció bejegyzésének menüjében távolíthatod el. Az utolsó hely eltávolítása után törölhető a Home Assistant konfigurációs könyvtárából a `.cache/dwd_rainradar` nevű, radaradatokat tartalmazó könyvtár.

## Forrás és licenc

Az adatokat a Deutscher Wetterdienst (DWD) szolgáltatja. A projekt Hoffmann77 **DWD Precipitation** projektjén alapul. Turavien 2026 óta jelentősen átdolgozta a származtatott fájlokat és ezt a README-t. A projekt Apache 2.0 licenc alatt érhető el, és megőrzi a korábbi wradlib-összetevők MIT licencközleményét. [Eredeti projekt](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [A wradlib licencközleménye](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Hiba bejelentése vagy fejlesztési javaslat küldése](https://github.com/Turavien/dwd_rainradar/issues) · [Biztonsági rés bizalmas bejelentése](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Biztonsági szabályzat](SECURITY.md) · [Tesztadatok és teljesítménymérések](tests/fixtures/dwd/README.md)
