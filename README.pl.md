# DWD Rain Radar dla Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Najnowsze wydanie](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Ostatni commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Wyniki testów](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Otwórz w HACS lub Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Rozpocznij konfigurację](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Kiedy wystąpi opad i ile spadło przez ostatnie 24 godziny? DWD Rain Radar odpowiada na oba pytania w Home Assistant. Ta niezależna integracja korzysta z otwartych danych radarowych niemieckiej służby meteorologicznej Deutscher Wetterdienst (DWD). Każdej lokalizacji odpowiada komórka siatki o wymiarach około 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Typowe zastosowania

Czujniki można wykorzystać do ostrzeżeń o opadach i powiadomień o otwartych oknach, sterowania oknami dachowymi i markizami, nawadniania ogrodu zależnie od pogody, planowania pracy kosiarek automatycznych, powiadomień o aktualnych opadach śniegu lub marznącym deszczu, pulpitów pogodowych i monitorowania wielu lokalizacji.

Prognozy radarowe mogą zawierać niepewności i luki w danych. Rodzaj opadu opisuje aktualną sytuację, a nie przyszły rodzaj opadu. W zastosowaniach związanych z bezpieczeństwem lub zapobieganiem szkodom korzystaj także z lokalnych czujników i mechanizmów ochronnych.

[Przykłady zastosowań i konfiguracje YAML (po angielsku)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Instalacja i konfiguracja

Potrzebujesz Home Assistant **2024.12.0** lub nowszego i lokalizacji w zasięgu radarów DWD. Pobieranie aktualnych danych wymaga dostępu do DWD przez internet.

1. Od wersji Home Assistant 2026.11 wyszukaj **DWD Rain Radar** w **Ustawienia → Marketplace**, a w starszych wersjach w **HACS**. Pobierz integrację.
2. Uruchom ponownie Home Assistant. Otwórz **Ustawienia → Urządzenia oraz usługi → Dodaj integrację** i wyszukaj **DWD Rain Radar**.
3. Nazwij lokalizację, wskaż punkt na mapie lub wpisz współrzędne. Jeśli połączenie z DWD się nie powiedzie, wybierz **Kontynuuj konfigurację offline**.
4. Wybierz potrzebne grupy czujników. Domyślnie zaznaczone są wszystkie grupy czujników (sześć).

Aby zmienić grupy czujników, wybierz **Konfiguruj** (⚙) przy lokalizacji. Home Assistant usuwa encje należące do odznaczonych grup. Aby zmienić nazwę lub współrzędne, wybierz w menu **Rekonfiguracja**.

<details>
<summary>Wybór grup czujników</summary>

![Wybór grup czujników](images/pl/options.png)

</details>

## Co pokazują czujniki?

| Produkt DWD | Znaczenie dla lokalizacji |
| --- | --- |
| RADOLAN RW | Zmierzona suma opadu w mm za ostatnią dostępną godzinę i za okresy do 48 godzin. Wszystkie okresy kończą się w chwili ostatniego pomiaru. |
| RADVOR RS | Prognozowana suma opadu w mm w pierwszej godzinie lub pierwszych dwóch godzinach od chwili analizy. W momencie publikacji część pierwszej godziny już minęła. |
| RADVOR RV | Prognozowane natężenie w mm/h w bieżącym przedziale pięciominutowym oraz za 5, 10 i 15 min. Maksimum i prognoza wystąpienia opadu obejmują pozostałą część okresu, do dwóch godzin od analizy. |
| HymecNG | Analiza rodzaju opadu przy powierzchni ziemi, np. mżawki, śniegu lub gradu. Wyświetlany rodzaj opadu może też zależeć od aktualnej prognozy RV. |

**Czas do następnego opadu** podaje liczbę minut do pierwszego przedziału z opadem, a podczas opadu wskazuje 0. Czujnik **Prognoza wystąpienia opadu** wskazuje, czy opad trwa, czy jest spodziewany później, nawet gdy dokładny czas rozpoczęcia jest nieznany. Stan **Opad nie jest spodziewany** wymaga ciągłych danych bez opadu aż do końca prognozy.

<details>
<summary>Wszystkie 20 encji według grupy czujników</summary>

**Suma opadu za ostatnią godzinę**

* Suma opadu za ostatnią godzinę [mm]

**Sumy za okresy ruchome (ostatnie 2–48 godz.)**

* Suma opadu za ostatnie 2 godz. [mm]
* Suma opadu za ostatnie 3 godz. [mm]
* Suma opadu za ostatnich 6 godz. [mm]
* Suma opadu za ostatnich 9 godz. [mm]
* Suma opadu za ostatnich 12 godz. [mm]
* Suma opadu za ostatnie 24 godz. [mm]
* Suma opadu za ostatnich 36 godz. [mm]
* Suma opadu za ostatnich 48 godz. [mm]

**Prognozowane sumy (na najbliższą godzinę i na najbliższe 2 godz.)**

* Suma opadu na najbliższą godzinę [mm]
* Suma opadu na najbliższe 2 godz. [mm]

**Natężenie (teraz, za 5, 10 i 15 min, maksimum w najbliższych 2 godz.)**

* Bieżące natężenie [mm/h]
* Natężenie za 5 min [mm/h]
* Natężenie za 10 min [mm/h]
* Natężenie za 15 min [mm/h]
* Maksymalne natężenie w najbliższych 2 godz. [mm/h]

**Bieżący rodzaj opadu (np. deszcz, śnieg lub grad)**

* Bieżący rodzaj opadu

**Zdarzenia opadowe (opad teraz, czas do następnego opadu i prognoza)**

* Czas do następnego opadu [min]
* Opad teraz (Czujnik binarny)
* Prognoza wystąpienia opadu

![Wskazania czujników dla jednej lokalizacji](images/pl/entities.png)

</details>

## Pulpit i automatyzacje

Włącz grupę zdarzeń opadowych. Przykłady dotyczą lokalizacji **Home**. Jeśli identyfikatory są inne, sprawdź je w **Ustawienia → Urządzenia oraz usługi → Rejestr encji** i dostosuj kod YAML.

### Następny opad w jednym wierszu

Na pulpicie wybierz typ karty **Edytor konfiguracji YAML** i wklej cały kod YAML. Przykładowe wskazania to **Teraz**, **Za 15 min** lub **Opad nie jest spodziewany**. Jeśli nieznany jest tylko czas rozpoczęcia, karta nadal pokazuje prognozę.

```yaml
type: markdown
title: Opady
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Teraz
  {% elif outlook == 'none_expected' %}
    Opad nie jest spodziewany
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Za {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Spodziewany opad
  {% elif outlook == 'unavailable' %}
    niedostępny
  {% else %}
    nieznany
  {% endif %}
```

### Powiadomienie o opadzie

Utwórz pustą automatyzację i wklej przykład za pomocą opcji **Edytuj w YAML**. Jako jednostkę czujnika **Czas do następnego opadu** pozostaw minuty. Powiadomienie pojawia się przy wejściu w zakres od 1 do 15 minut. Jeśli prognoza przeskoczy od razu do 12 minut, komunikat poda 12. Odliczanie w tym zakresie nie powtarza powiadomienia.

```yaml
alias: DWD Rain Radar – Powiadomienie o opadzie
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Spodziewany opad
      message: >-
        Opad spodziewany za około {{ trigger.to_state.state | int }} min.
```

Aby otrzymać powiadomienie na telefonie, zastąp `persistent_notification.create` akcją aplikacji Companion, np. `notify.mobile_app_my_phone`. [Powiadomienia mobilne](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Jeśli masz kontaktrony okienne, zastąp `message` poniższym blokiem i wpisz ich identyfikatory. Zachowaj takie samo wcięcie jak dla `title`. Gdy wszystkie okna są zamknięte, komunikat zawiera tylko prognozę.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Opad spodziewany za około {{ trigger.to_state.state | int }} min.
  {% if windows %}Otwarte okna: {{ windows | join(', ') }}.{% endif %}
```

Przed podlewaniem sprawdź wskazanie **Suma opadu za ostatnie 24 godz.**. Możesz na przykład skrócić cykl, jeśli spadły co najmniej 24 mm opadu. Jeśli Home Assistant może sterować nawadnianiem, automatyzacja wykorzystująca czujnik **Opad teraz** może wstrzymać podlewanie, gdy zacznie padać. W wiadomości możesz podać prognozowaną sumę w mm z czujnika **Suma opadu na najbliższą godzinę**.

## Aktualizacja i rozwiązywanie problemów

Czujniki są przeliczane co 30 sekund. DWD zwykle publikuje RV, RS i HymecNG co pięć minut, a RW co dziesięć. Integracja uwzględnia opóźnienie publikacji. Pobierane są tylko produkty potrzebne w co najmniej jednej lokalizacji. Do określenia rodzaju opadu służy też RV. Brakujące godziny RW są uzupełniane tylko wtedy, gdy któraś lokalizacja korzysta z sum kroczących.

### Gdy brakuje danych

* **Konfiguracja się nie powiodła.** Sprawdź zasięg radaru i dostęp do `opendata.dwd.de`. Przy uruchamianiu Home Assistant może użyć aktualnych danych lokalnych. Jeśli żadna wybrana grupa nie ma użytecznych danych, automatycznie ponowi próbę. Nie trzeba ponownie dodawać lokalizacji.
* **Brak grupy lub grupa niedostępna.** Sprawdź opcje. Dane starsze niż 39 min dla RW lub 13 min dla RS, RV i HymecNG są nieaktualne. Powiązane czujniki stają się niedostępne.
* **Nieznana suma za 24 lub 48 godz.** Brakujące godziny są pobierane w tle. Suma pojawia się dopiero po zebraniu danych ze wszystkich godzin danego okresu, nawet przy pogodzie bez opadów. Brak danych nie oznacza 0 mm. Z doświadczenia wiemy, że sporadyczne luki występują zwłaszcza na obrzeżach zasięgu radarów DWD.

### Gdy rodzaj i intensywność opadu się różnią

* **Niesklasyfikowany** może się pojawić, gdy HymecNG podaje **Brak opadu**, a aktualne dane RV przewidują opad w bieżącym przedziale pięciominutowym, np. 0,02 mm/h. Sama intensywność nie określa rodzaju opadu.
* Gdy sygnał jest poniżej progu wykrywalności HymecNG, czujnik wyświetla **Nie można określić**. Jeśli aktualne dane RV wskazują na brak opadów w bieżącym przedziale czasu, zamiast tego pojawia się **Brak rodzaju opadu**.

### Diagnostyka i archiwum lokalne

Pobierz diagnostykę integracji, aby sprawdzić wiek danych i błędy. Nazwa i współrzędne lokalizacji są pominięte. Przed publikacją przejrzyj cały plik diagnostyczny. Przed rozwiązaniem konfliktu wykonaj kopię zapasową odpowiednich plików poza katalogami archiwum.

**Konflikt archiwum.** W sekcji **Ustawienia → System → Problemy** znajdziesz ścieżki i instrukcje przeniesienia katalogu z danymi. W wersji 2024.12.0 ta sekcja nosi nazwę **Naprawy**.

Usuń lokalizację z menu wpisu integracji. Po usunięciu ostatniej możesz usunąć katalog z danymi radarowymi `.cache/dwd_rainradar` z katalogu konfiguracji Home Assistant.

## Źródła i licencja

Dane pochodzą z Deutscher Wetterdienst (DWD). Projekt wywodzi się z **DWD Precipitation** autorstwa Hoffmann77. Od 2026 roku Turavien wprowadził istotne zmiany w plikach pochodnych i tym README. Projekt jest udostępniany na licencji Apache 2.0. Zachowano notę licencyjną MIT wcześniejszych komponentów wradlib. [Projekt źródłowy](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Nota wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Zgłoś problem lub zaproponuj ulepszenie](https://github.com/Turavien/dwd_rainradar/issues) · [Zgłoś lukę prywatnie](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Zasady bezpieczeństwa](SECURITY.md) · [Dane testowe i pomiary wydajności](tests/fixtures/dwd/README.md)
