# DWD Rain Radar za Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Najnovije izdanje](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Posljednji commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Rezultati testova](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Otvori u HACS-u ili Marketplaceu](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Pokreni postavljanje](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Kada se očekuje oborina i koliko je oborine palo u posljednja 24 sata? DWD Rain Radar odgovara na oba pitanja u sustavu Home Assistant. Ova neovisna integracija koristi otvorene radarske podatke njemačke nacionalne meteorološke službe Deutscher Wetterdienst (DWD). Svakoj lokaciji odgovara ćelija mreže veličine oko 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Uobičajene primjene

Koristite senzore za upozorenja na oborine i otvorene prozore, upravljanje krovnim prozorima i tendama, zalijevanje vrta prema vremenskim uvjetima, planiranje rada robotskih kosilica, obavijesti o trenutačnom snijegu ili kiši koja se smrzava, meteorološke nadzorne ploče i praćenje više lokacija.

Radarske prognoze mogu sadržavati nesigurnosti i praznine u podacima. Vrsta oborine opisuje trenutačno stanje, a ne buduću vrstu oborine. Koristite i lokalne senzore i zaštitne mehanizme kada su važni sigurnost ili sprječavanje štete.

[Primjeri primjene i YAML konfiguracije (na engleskom)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Instalacija i postavljanje

Potreban je Home Assistant **2024.12.0** ili noviji i lokacija u području pokrivenosti radara DWD-a. Za aktualne podatke potreban je pristup DWD-u putem interneta.

1. Od verzije Home Assistant 2026.11 potražite **DWD Rain Radar** u izborniku **Postavke → Marketplace**, a u starijim verzijama u **HACS**-u. Preuzmite integraciju.
2. Ponovno pokrenite Home Assistant. Otvorite **Postavke → Uređaji i usluge → Dodajte integraciju** i potražite **DWD Rain Radar**. U verziji 2024.12.0 stavka **Postavke** prikazana je kao **Settings**.
3. Imenujte lokaciju i odaberite je na karti ili unesite koordinate. Ako povezivanje s DWD-om ne uspije, odaberite **Nastavi postavljanje izvan mreže**.
4. Odaberite željene skupine senzora. Unaprijed je odabrano svih šest skupina senzora.

Za promjenu skupina senzora odaberite **Konfiguriraj** (⚙) uz lokaciju. Home Assistant uklanja entitete skupina čiji odabir poništite. Za promjenu naziva ili koordinata u izborniku odaberite **Ponovno konfiguriraj**.

<details>
<summary>Odabir skupina senzora</summary>

![Odabir skupina senzora](images/hr/options.png)

</details>

## Što pokazuju senzori?

| Proizvod DWD-a | Značenje za lokaciju |
| --- | --- |
| RADOLAN RW | Izmjerena količina oborine u mm tijekom posljednjeg sata za koji postoje podaci te za razdoblja do 48 sati. Sva razdoblja završavaju u trenutku posljednjeg mjerenja. |
| RADVOR RS | Očekivana količina u mm tijekom prvog sata ili prva dva sata od trenutka analize. U trenutku objave dio prvog sata već je prošao. |
| RADVOR RV | Očekivani intenzitet u mm/h za tekući petominutni interval te za 5, 10 i 15 minuta unaprijed. Maksimum i izgledi obuhvaćaju ostatak prognoze, najviše dva sata od analize. |
| HymecNG | Analiza vrste oborine pri tlu, primjerice rosulje, snijega ili tuče. Prikazana vrsta oborine ponekad ovisi i o trenutačnoj prognozi RV. |

**Vrijeme do sljedeće oborine** odbrojava minute do prvog intervala s oborinom, a tijekom oborine pokazuje 0. Senzor **Izgledi za oborinu** pokazuje pada li oborina sada ili se očekuje poslije, čak i kad točno vrijeme početka nije poznato. Za stanje **Ne očekuje se oborina** potrebni su neprekinuti podaci bez oborine do kraja prognoze.

<details>
<summary>Svih 20 entiteta po skupinama senzora</summary>

**Količina oborine u proteklom satu**

* Količina oborine u proteklom satu [mm]

**Količine u pomičnim razdobljima (posljednjih 2–48 h)**

* Količina oborine u protekla 2 sata [mm]
* Količina oborine u protekla 3 sata [mm]
* Količina oborine u proteklih 6 h [mm]
* Količina oborine u proteklih 9 h [mm]
* Količina oborine u proteklih 12 h [mm]
* Količina oborine u proteklih 24 h [mm]
* Količina oborine u proteklih 36 h [mm]
* Količina oborine u proteklih 48 h [mm]

**Prognozirane količine (za sljedeći sat i za sljedeća 2 h)**

* Količina oborine u sljedećem satu [mm]
* Količina oborine u sljedeća 2 sata [mm]

**Intenzitet (sada, za 5, 10 i 15 min, najveći u sljedeća 2 h)**

* Trenutačni intenzitet [mm/h]
* Intenzitet za 5 min [mm/h]
* Intenzitet za 10 min [mm/h]
* Intenzitet za 15 min [mm/h]
* Najveći intenzitet u sljedeća 2 h [mm/h]

**Trenutačna vrsta oborine (npr. kiša, snijeg ili tuča)**

* Trenutačna vrsta oborine

**Događaji oborine (oborina sada, vrijeme do sljedeće oborine i izgledi)**

* Vrijeme do sljedeće oborine [min]
* Oborina sada (Binarni senzor)
* Izgledi za oborinu

![Očitanja senzora za jednu lokaciju](images/hr/entities.png)

</details>

## Nadzorna ploča i automatizacije

Uključite skupinu događaja oborine. Primjeri koriste lokaciju **Home**. Ako su vaši identifikatori drukčiji, pronađite ih u odjeljku **Postavke → Uređaji i usluge → Entiteti** i prilagodite YAML.

### Sljedeća oborina u jednom retku

Na nadzornoj ploči odaberite vrstu kartice **Ručno** i zalijepite cijeli YAML. Kartica može prikazati **Sada**, **Za 15 min** ili **Ne očekuje se oborina**. Ako je nepoznato samo vrijeme početka, kartica prikazuje izglede.

```yaml
type: markdown
title: Oborina
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Sada
  {% elif outlook == 'none_expected' %}
    Ne očekuje se oborina
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Za {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Očekuje se oborina
  {% elif outlook == 'unavailable' %}
    Nedostupan
  {% else %}
    Nepoznato
  {% endif %}
```

### Obavijest o oborini

Izradite praznu automatizaciju i zalijepite primjer putem opcije **Uredi u YAML-u**. Za senzor **Vrijeme do sljedeće oborine** ostavite minute kao jedinicu. Obavijest se pojavljuje pri ulasku u raspon od 1 do 15 minuta. Ako prognoza prijeđe izravno na 12 minuta, poruka navodi 12. Odbrojavanje u tom rasponu ne ponavlja obavijest.

```yaml
alias: DWD Rain Radar – Obavijest o oborini
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Očekuje se oborina
      message: >-
        Oborina se očekuje za otprilike {{ trigger.to_state.state | int }} min.
```

Za obavijest na telefonu zamijenite `persistent_notification.create` radnjom aplikacije Companion, primjerice `notify.mobile_app_my_phone`. [Mobilne obavijesti](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Ako imate senzore otvorenosti prozora, zamijenite `message` sljedećim blokom i unesite njihove identifikatore. Uvucite `message` jednako kao `title`. Kada su svi prozori zatvoreni, prikazuje se samo prognoza.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Oborina se očekuje za otprilike {{ trigger.to_state.state | int }} min.
  {% if windows %}Otvoreni prozori: {{ windows | join(', ') }}.{% endif %}
```

Prije navodnjavanja provjerite **Količina oborine u proteklih 24 h**. Primjerice, skratite ciklus ako je palo barem 24 mm. Ako Home Assistant može upravljati sustavom navodnjavanja, automatizacijom sa senzorom **Oborina sada** možete privremeno prekinuti navodnjavanje kad počne oborina. U obavijest uključite **Količina oborine u sljedećem satu** za očekivanu količinu u mm.

## Ažuriranje i rješavanje problema

Senzori se obrađuju svakih 30 sekundi. DWD obično objavljuje RV, RS i HymecNG svakih pet minuta, a RW svakih deset. Integracija uzima u obzir kašnjenje objave. Preuzimaju se samo proizvodi potrebni barem jednoj lokaciji. Za vrstu oborine koristi se i RV. Sati koji nedostaju u podacima RW dopunjuju se samo ako neka lokacija koristi pomične zbrojeve.

### Kada nedostaju podaci

* **Postavljanje ne uspijeva.** Provjerite pokrivenost radarom i pristup adresi `opendata.dwd.de`. Pri pokretanju Home Assistant može upotrijebiti svježe lokalne podatke. Ako nijedna odabrana skupina nema upotrebljive podatke, automatski će pokušati ponovno. Ne morate ponovno dodavati lokaciju.
* **Skupina nedostaje ili je nedostupna.** Provjerite opcije. Podaci stariji od 39 min za RW ili 13 min za RS, RV i HymecNG smatraju se zastarjelima. Pogođeni senzori postaju nedostupni.
* **Nepoznata količina za 24 ili 48 h.** Podaci za sate koji nedostaju preuzimaju se u pozadini. Ukupna količina prikazuje se tek kad su dostupni podaci za svaki sat razdoblja, čak i po suhom vremenu. Podatak koji nedostaje ne računa se kao 0 mm. Prema iskustvu, povremene praznine u podacima javljaju se osobito na rubovima područja pokrivenog radarima DWD-a.

### Kada se vrsta i intenzitet oborine ne slažu

* **Nerazvrstano** se može prikazati ako HymecNG javlja **Bez oborine**, a svježi podaci RV predviđaju oborinu u trenutačnom petominutnom intervalu, primjerice 0,02 mm/h. Sam intenzitet ne određuje vrstu oborine.
* Kada je signal ispod praga detekcije sustava HymecNG, prikazuje se **Nije moguće odrediti**. Ako svježi podaci RV pokazuju da u trenutačnom intervalu nema oborine, umjesto toga prikazuje se **Nema vrste oborine**.

### Dijagnostika i lokalna arhiva

Preuzmite dijagnostičke podatke integracije za starost podataka i pogreške. Naziv i koordinate lokacije su izostavljeni. Prije objave pregledajte cijelu dijagnostičku datoteku. Prije rješavanja sukoba spremite sigurnosne kopije zahvaćenih datoteka izvan mapa arhive.

**Sukob u arhivi.** Otvorite **Postavke → Sustav → Popravci** za popis zahvaćenih putanja i upute za premještanje mape s podacima.

Uklonite lokaciju iz izbornika stavke integracije. Nakon uklanjanja posljednje lokacije možete izbrisati mapu s radarskim podacima `.cache/dwd_rainradar` iz konfiguracijskog direktorija sustava Home Assistant.

## Izvori i licencija

Podaci potječu od službe Deutscher Wetterdienst (DWD). Projekt se temelji na projektu **DWD Precipitation** autora Hoffmann77. Turavien je od 2026. znatno izmijenio izvedene datoteke i ovaj README. Projekt se distribuira pod licencijom Apache 2.0. Zadržana je obavijest o licenciji MIT za ranije komponente wradlib. [Izvorni projekt](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Obavijest za wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Prijavite problem ili predložite poboljšanje](https://github.com/Turavien/dwd_rainradar/issues) · [Privatno prijavite ranjivost](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Sigurnosna pravila](SECURITY.md) · [Testni podaci i mjerenja performansi](tests/fixtures/dwd/README.md)
