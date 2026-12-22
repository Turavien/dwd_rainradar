# DWD Rain Radar pentru Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Ultima versiune](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Ultimul commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Rezultatele testelor](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Deschide în HACS sau Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Începe configurarea](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Când vor ajunge precipitațiile în locul ales și ce cantitate a căzut în ultimele 24 de ore? DWD Rain Radar răspunde la ambele întrebări în Home Assistant. Această integrare independentă folosește date radar deschise de la Deutscher Wetterdienst (DWD), serviciul meteorologic național al Germaniei. Fiecare loc corespunde unei celule de aproximativ 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Utilizări obișnuite

Folosește senzorii pentru avertizări de precipitații și notificări despre ferestre deschise, controlul ferestrelor de mansardă și al copertinelor, irigarea grădinii în funcție de vreme, planificarea lucrului roboților de tuns iarba, notificări despre ninsori sau ploaie înghețată în curs, tablouri de bord meteorologice și monitorizarea mai multor locații.

Prognozele radar pot conține incertitudini și lacune în date. Tipul precipitațiilor descrie situația actuală, nu tipul precipitațiilor viitoare. Folosește și senzori locali și mecanisme de protecție atunci când siguranța sau prevenirea pagubelor sunt importante.

[Exemple de utilizare și configurări YAML (în engleză)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Instalare și configurare

Ai nevoie de Home Assistant **2024.12.0** sau mai recent și de o locație acoperită de radarele DWD. Pentru date actualizate ai nevoie de acces la DWD prin internet.

1. Începând cu Home Assistant 2026.11, caută **DWD Rain Radar** în **Configurare → Marketplace**. În versiunile anterioare folosește **HACS**. Descarcă integrarea.
2. Repornește Home Assistant. Deschide **Configurare → Dispozitive și servicii → Adaugă integrare** și caută **DWD Rain Radar**.
3. Denumește locația și alege-o pe hartă sau introdu coordonatele. Dacă nu te poți conecta la DWD, selectează **Continuă configurarea offline**.
4. Alege grupurile de senzori dorite. Inițial sunt selectate toate cele șase grupuri de senzori.

Pentru a modifica grupurile de senzori, alege **Configurare** (⚙) în dreptul locației. Home Assistant elimină entitățile grupurilor deselectate. Pentru a schimba numele sau coordonatele, alege **Reconfigurare** (**Reconfigure** în 2024.12.0) din meniu.

<details>
<summary>Alegerea grupurilor de senzori</summary>

![Alegerea grupurilor de senzori](images/ro/options.png)

</details>

## Ce arată senzorii?

| Produs DWD | Valoare pentru locație |
| --- | --- |
| RADOLAN RW | Cantitatea de precipitații măsurată în mm pentru ultima oră disponibilă și pentru perioade de până la 48 de ore. Toate se încheie la momentul ultimei măsurători. |
| RADVOR RS | Cantitatea prognozată în mm pentru prima oră sau primele două ore de la momentul analizei. La publicare, o parte din prima oră a trecut deja. |
| RADVOR RV | Intensitatea prognozată în mm/h pentru intervalul curent de cinci minute și pentru momentele de peste 5, 10 și 15 min. Maximul și estimarea apariției precipitațiilor acoperă restul perioadei, până la două ore de la analiză. |
| HymecNG | Analiza tipului de precipitații lângă sol, de exemplu burniță, ninsoare sau grindină. Tipul afișat poate depinde și de prognoza RV curentă. |

**Timp până la următoarele precipitații** indică numărul de minute până la primul interval cu precipitații și arată 0 în timpul precipitațiilor. Senzorul **Estimarea apariției precipitațiilor** arată dacă sunt precipitații în prezent sau dacă sunt așteptate mai târziu, chiar și atunci când ora exactă de începere nu este cunoscută. Starea **Nu se așteaptă precipitații** necesită acoperire continuă fără precipitații până la sfârșitul prognozei.

<details>
<summary>Cele 20 de entități, pe grupuri de senzori</summary>

**Cantitate în ultima oră**

* Cantitate în ultima oră [mm]

**Cantități pe intervale mobile (ultimele 2–48 h)**

* Cantitate în ultimele 2 h [mm]
* Cantitate în ultimele 3 h [mm]
* Cantitate în ultimele 6 h [mm]
* Cantitate în ultimele 9 h [mm]
* Cantitate în ultimele 12 h [mm]
* Cantitate în ultimele 24 h [mm]
* Cantitate în ultimele 36 h [mm]
* Cantitate în ultimele 48 h [mm]

**Cantități prognozate (pentru următoarea oră și pentru următoarele 2 h)**

* Cantitate în următoarea oră [mm]
* Cantitate în următoarele 2 h [mm]

**Intensitate (acum, peste 5, 10 și 15 min, maximă în următoarele 2 h)**

* Intensitate actuală [mm/h]
* Intensitate peste 5 min [mm/h]
* Intensitate peste 10 min [mm/h]
* Intensitate peste 15 min [mm/h]
* Intensitate maximă în următoarele 2 h [mm/h]

**Tipul actual de precipitații (de exemplu ploaie, ninsoare sau grindină)**

* Tipul actual de precipitații

**Evenimente de precipitații (precipitații în curs, timpul până la următoarele precipitații și estimarea apariției lor)**

* Timp până la următoarele precipitații [min]
* Precipitații în curs (Senzor binar)
* Estimarea apariției precipitațiilor

![Valorile senzorilor pentru o locație](images/ro/entities.png)

</details>

## Tablou de bord și automatizări

Activează grupul de evenimente de precipitații. Exemplele folosesc locația **Home**. Dacă identificatorii diferă, caută-i în **Configurare → Dispozitive și servicii → Entități** și adaptează codul YAML.

### Următoarele precipitații pe un singur rând

În tabloul de bord, alege tipul de card **Manual** și lipește întregul exemplu YAML. Cardul poate afișa **Acum**, **Peste 15 min** sau **Nu se așteaptă precipitații**. Dacă numai ora începerii este necunoscută, cardul arată dacă se așteaptă precipitații.

```yaml
type: markdown
title: Precipitații
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Acum
  {% elif outlook == 'none_expected' %}
    Nu se așteaptă precipitații
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Peste {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Se așteaptă precipitații
  {% elif outlook == 'unavailable' %}
    Indisponibil
  {% else %}
    Necunoscut
  {% endif %}
```

### Notificare de precipitații

Creează o automatizare goală și lipește exemplul folosind **Editare ca YAML**. Păstrează minutele ca unitate pentru senzorul **Timp până la următoarele precipitații**. Notificarea apare la intrarea în intervalul de 1–15 minute. Dacă prognoza sare direct la 12 minute, mesajul indică 12. Numărătoarea inversă nu repetă notificarea în acest interval.

```yaml
alias: DWD Rain Radar – Notificare de precipitații
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Se așteaptă precipitații
      message: >-
        Se așteaptă precipitații peste aproximativ {{ trigger.to_state.state | int }} min.
```

Pentru notificări pe telefon, înlocuiește `persistent_notification.create` cu acțiunea aplicației Companion, de exemplu `notify.mobile_app_my_phone`. [Notificări mobile](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Dacă ai senzori de deschidere a ferestrelor, înlocuiește `message` cu blocul următor. Aliniază-l cu `title` și introdu identificatorii senzorilor. Când toate ferestrele sunt închise, mesajul conține doar prognoza.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Se așteaptă precipitații peste aproximativ {{ trigger.to_state.state | int }} min.
  {% if windows %}Ferestre deschise: {{ windows | join(', ') }}.{% endif %}
```

Înainte de irigare, verifică **Cantitate în ultimele 24 h**. De exemplu, poți scurta ciclul dacă au căzut cel puțin 24 mm. Dacă Home Assistant poate comanda sistemul de irigare, o automatizare care folosește **Precipitații în curs** poate întrerupe temporar udarea când încep precipitațiile. Include **Cantitate în următoarea oră** în notificare pentru a indica în mm cantitatea prognozată.

## Actualizare și depanare

Senzorii sunt evaluați la fiecare 30 de secunde. DWD publică în mod normal RV, RS și HymecNG la fiecare cinci minute, iar RW la fiecare zece minute. Integrarea ține cont de întârzierea publicării. Se descarcă doar produsele necesare cel puțin unei locații. Pentru tipul precipitațiilor se folosește și RV. Orele lipsă din RW se recuperează doar dacă o locație folosește totaluri mobile.

### Când lipsesc date

* **Configurarea eșuează.** Verifică acoperirea radar și accesul la `opendata.dwd.de`. La pornire, Home Assistant poate folosi date locale recente. Dacă niciun grup selectat nu are date utilizabile, încearcă din nou automat. Nu trebuie să adaugi din nou locația.
* **Un grup lipsește sau este indisponibil.** Verifică opțiunile. Datele mai vechi de 39 min pentru RW sau 13 min pentru RS, RV și HymecNG sunt expirate. Senzorii afectați devin indisponibili.
* **Cantitate necunoscută pe 24 sau 48 h.** Orele lipsă sunt descărcate în fundal. Totalul apare numai după ce există date pentru fiecare oră din interval, chiar și pe vreme uscată. O valoare lipsă nu se consideră 0 mm. Din experiență, pot apărea ocazional lacune mai ales la marginea zonei acoperite de radarele DWD.

### Când tipul și intensitatea nu corespund

* Poate apărea **Neclasificat** dacă HymecNG indică **Fără precipitații**, dar datele RV recente prevăd precipitații pentru intervalul curent de cinci minute, de exemplu 0,02 mm/h. Intensitatea singură nu indică tipul precipitațiilor.
* Când semnalul este sub pragul de detecție al HymecNG, senzorul afișează **Nu se poate determina**. Dacă datele RV recente indică lipsa precipitațiilor în intervalul curent, senzorul afișează în schimb **Niciun tip de precipitații**.

### Diagnostic și arhivă locală

Descarcă diagnosticul integrării pentru a vedea vechimea datelor și erorile. Numele și coordonatele sunt omise. Verifică întregul fișier de diagnostic înainte de a-l publica. Înainte de a rezolva un conflict, salvează copii ale fișierelor afectate în afara directoarelor arhivei.

**Conflict în arhivă.** Deschide **Configurare → Sistem → Remedieri** pentru căile afectate și instrucțiunile de migrare. În versiunea 2024.12.0, această secțiune se numește **Reparații**.

Șterge locația din meniul intrării integrării. După eliminarea ultimei locații, poți șterge directorul cu date radar `.cache/dwd_rainradar` din directorul de configurare Home Assistant.

## Surse și licență

Date furnizate de Deutscher Wetterdienst (DWD). Proiectul derivă din **DWD Precipitation** de Hoffmann77. Începând din 2026, Turavien a modificat substanțial fișierele derivate și acest README. Proiectul este distribuit sub licența Apache 2.0 și păstrează notificarea MIT pentru componentele wradlib mai vechi. [Proiectul inițial](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Notificarea wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Raportează o problemă sau propune o îmbunătățire](https://github.com/Turavien/dwd_rainradar/issues) · [Raportează confidențial o vulnerabilitate](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Politica de securitate](SECURITY.md) · [Date de test și măsurători de performanță](tests/fixtures/dwd/README.md)
