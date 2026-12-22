# DWD Rain Radar per Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Ultima versione](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Ultimo commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Test](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Apri in HACS o Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Configura in Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Quando arriveranno le precipitazioni e quante ne sono cadute nelle ultime 24 ore? DWD Rain Radar risponde a entrambe le domande in Home Assistant. Questa integrazione indipendente usa i dati radar aperti di Deutscher Wetterdienst (DWD), il servizio meteorologico nazionale tedesco. A ogni località corrisponde una cella di circa 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Applicazioni tipiche

Usa i sensori per avvisi di precipitazioni e notifiche sulle finestre aperte, controllo di lucernari e tende da sole, irrigazione del giardino in base al meteo, programmazione dei robot rasaerba, notifiche di nevicate o pioggia congelantesi in corso, plance meteorologiche e monitoraggio di più località.

Le previsioni radar possono contenere incertezze e lacune nei dati. Il tipo di precipitazione descrive la situazione attuale, non il tipo di precipitazione futuro. Usa anche sensori locali e meccanismi di protezione quando sono importanti la sicurezza o la prevenzione dei danni.

[Esempi di utilizzo e configurazioni YAML (in inglese)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Installazione e configurazione

Servono Home Assistant **2024.12.0** o successivo e una località nell’area di copertura dei radar del DWD. Per i dati aggiornati occorre accedere al DWD via Internet.

1. Cerca **DWD Rain Radar** in **Impostazioni → Marketplace** da Home Assistant 2026.11 in poi o in **HACS** nelle versioni precedenti. Scarica l’integrazione.
2. Riavvia Home Assistant. Apri **Impostazioni → Dispositivi e servizi → Aggiungi integrazione** e cerca **DWD Rain Radar**.
3. Dai un nome alla località, selezionala sulla mappa o inserisci le coordinate. Se la connessione al DWD non riesce, seleziona **Continua la configurazione offline**.
4. Scegli i gruppi di sensori desiderati. Tutti e sei i gruppi di sensori sono preselezionati.

Per cambiare i gruppi di sensori, seleziona **Configura** (⚙) per la località. Home Assistant rimuove le entità dei gruppi deselezionati. Per cambiare il nome o le coordinate, scegli **Riconfigura** dal menu.

<details>
<summary>Selezione dei gruppi di sensori</summary>

![Selezione dei gruppi di sensori](images/it/options.png)

</details>

## Cosa indicano i sensori

| Prodotto DWD | Misura per la località |
| --- | --- |
| RADOLAN RW | Precipitazione cumulata misurata in mm nell’ultima ora disponibile e su periodi fino a 48 ore. Tutti i periodi terminano con l’ultima misura. |
| RADVOR RS | Accumulo previsto in mm nella prima ora o nelle prime due ore a partire dall’analisi. Alla pubblicazione è già trascorsa parte della prima ora. |
| RADVOR RV | Intensità prevista in mm/h nell’intervallo attuale di cinque minuti e tra 5, 10 e 15 min. Il massimo e la tendenza si riferiscono alla previsione residua, fino a due ore dopo l’analisi. |
| HymecNG | Analisi del tipo di precipitazione vicino al suolo, per esempio pioviggine, neve o grandine. Il tipo visualizzato può dipendere anche dalla previsione RV corrente. |

**Tempo alla prossima precipitazione** indica i minuti fino al primo intervallo con precipitazioni e vale 0 mentre sono in corso. **Tendenza** indica se ci sono precipitazioni in corso o se sono previste più avanti, anche quando non se ne conosce l’ora esatta di inizio. Per lo stato **Nessuna precipitazione prevista** servono dati continui senza precipitazioni fino alla fine della previsione.

<details>
<summary>Le 20 entità per gruppo di sensori</summary>

**Accumulo nell’ultima ora**

* Accumulo nell’ultima ora [mm]

**Accumuli su periodi mobili (ultime 2–48 h)**

* Accumulo nelle ultime 2 h [mm]
* Accumulo nelle ultime 3 h [mm]
* Accumulo nelle ultime 6 h [mm]
* Accumulo nelle ultime 9 h [mm]
* Accumulo nelle ultime 12 h [mm]
* Accumulo nelle ultime 24 h [mm]
* Accumulo nelle ultime 36 h [mm]
* Accumulo nelle ultime 48 h [mm]

**Accumuli previsti (prossima ora e prossime 2 h)**

* Accumulo nella prossima ora [mm]
* Accumulo nelle prossime 2 h [mm]

**Intensità (attuale, tra 5, 10 e 15 min, massima nelle prossime 2 h)**

* Intensità attuale [mm/h]
* Intensità tra 5 min [mm/h]
* Intensità tra 10 min [mm/h]
* Intensità tra 15 min [mm/h]
* Intensità massima nelle prossime 2 h [mm/h]

**Tipo di precipitazione attuale (ad esempio pioggia, neve o grandine)**

* Tipo di precipitazione attuale

**Eventi di precipitazione (in corso, tempo alla prossima precipitazione e tendenza)**

* Tempo alla prossima precipitazione [min]
* Precipitazioni in corso (Sensore binario)
* Tendenza

![Valori dei sensori di una località](images/it/entities.png)

</details>

## Plancia e automazioni

Attiva il gruppo degli eventi di precipitazione. Gli esempi usano la località **Home**. Se i tuoi ID sono diversi, cercali in **Impostazioni → Dispositivi e servizi → Entità** e modifica lo YAML.

### La prossima precipitazione su una riga

Nella plancia scegli il tipo di scheda **Manuale** e incolla tutto lo YAML. La scheda può mostrare **Adesso**, **Tra 15 min** o **Nessuna precipitazione prevista**. Se manca solo l’ora di inizio, la scheda mostra la tendenza.

```yaml
type: markdown
title: Precipitazioni
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Adesso
  {% elif outlook == 'none_expected' %}
    Nessuna precipitazione prevista
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Tra {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Precipitazioni previste
  {% elif outlook == 'unavailable' %}
    Non disponibile
  {% else %}
    Sconosciuto
  {% endif %}
```

### Avviso di precipitazioni

Crea un’automazione vuota e incolla l’esempio scegliendo **Modifica in YAML**. Mantieni i minuti come unità del sensore **Tempo alla prossima precipitazione**. L’avviso scatta quando la previsione entra nell’intervallo da 1 a 15 minuti. Se passa direttamente a 12 minuti, il messaggio indica 12. Il conto alla rovescia non ripete l’avviso.

```yaml
alias: DWD Rain Radar – Avviso di precipitazioni
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Precipitazioni previste
      message: >-
        Precipitazioni previste tra circa {{ trigger.to_state.state | int }} min.
```

Per una notifica sul telefono sostituisci `persistent_notification.create` con l’azione della tua Companion App, ad esempio `notify.mobile_app_my_phone`. [Notifiche mobili](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Se hai sensori di apertura alle finestre, sostituisci `message` con il blocco seguente. Allinea `message` a `title` e inserisci i tuoi ID. A finestre chiuse il messaggio contiene solo la previsione.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Precipitazioni previste tra circa {{ trigger.to_state.state | int }} min.
  {% if windows %}Finestre aperte: {{ windows | join(', ') }}.{% endif %}
```

Prima di irrigare consulta **Accumulo nelle ultime 24 h**. Puoi ad esempio ridurre la durata del ciclo se sono caduti almeno 24 mm. Se Home Assistant può comandare la centralina, un’automazione attivata da **Precipitazioni in corso** può sospendere l’irrigazione all’inizio delle precipitazioni. Con **Accumulo nella prossima ora** puoi indicare nel messaggio la quantità prevista in mm.

## Aggiornamenti e risoluzione dei problemi

I sensori vengono valutati ogni 30 secondi. Il DWD pubblica normalmente RV, RS e HymecNG ogni cinque minuti e RW ogni dieci. L’integrazione tiene conto del ritardo di pubblicazione. Vengono scaricati solo i prodotti necessari ad almeno una località. Per il tipo di precipitazione si usa anche RV. Le ore mancanti di RW vengono recuperate solo se almeno una località usa gli accumuli mobili.

### Quando mancano dati

* **Configurazione non riuscita.** Controlla la copertura radar e l’accesso a `opendata.dwd.de`. All’avvio Home Assistant può usare i dati locali recenti. Se nessun gruppo selezionato ha dati utilizzabili, riprova automaticamente. Non occorre ricreare la località.
* **Gruppo assente o non disponibile.** Verifica le opzioni. Dopo 39 min per RW o 13 min per RS, RV e HymecNG, i dati scadono e i sensori interessati diventano indisponibili.
* **Accumulo su 24 o 48 h sconosciuto.** Le ore mancanti vengono scaricate in background. L’accumulo viene mostrato solo quando sono disponibili i dati di tutte le ore, anche con tempo asciutto. Un dato mancante non equivale a 0 mm. Per esperienza, si verificano lacune occasionali soprattutto ai margini della copertura radar del DWD.

### Quando tipo e intensità non coincidono

* Può comparire **Non classificato** se HymecNG indica **Nessuna precipitazione** ma i dati recenti di RV prevedono precipitazioni nell’intervallo corrente di cinque minuti, ad esempio 0,02 mm/h. La sola intensità non permette di stabilire il tipo.
* Quando il segnale è sotto la soglia di rilevamento di HymecNG, il sensore mostra **Non determinabile**. Se i dati recenti di RV indicano che nell’intervallo in corso non ci sono precipitazioni, il sensore mostra invece **Nessun tipo di precipitazione**.

### Diagnostica e archivio locale

Scarica la diagnostica dell’integrazione per consultare età dei dati ed errori. Nome e coordinate della località sono omessi. Controlla tutto il file di diagnostica prima di pubblicarlo. Prima di risolvere un conflitto, salva una copia dei file interessati fuori dalle cartelle dell’archivio.

**Conflitto nell’archivio.** Apri **Impostazioni → Sistema → Riparazioni** per i percorsi interessati e le istruzioni di migrazione.

Elimina la località dal menu della voce di integrazione. Dopo aver eliminato l’ultima puoi rimuovere la cartella dei dati radar `.cache/dwd_rainradar` dalla directory di configurazione di Home Assistant.

## Riconoscimenti e licenza

Dati di Deutscher Wetterdienst (DWD). Il progetto deriva da **DWD Precipitation** di Hoffmann77. Dal 2026 Turavien ha modificato sostanzialmente i file derivati e questo README. Il progetto è distribuito con licenza Apache 2.0 e conserva l’avviso MIT dei precedenti componenti wradlib. [Progetto originale](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Avviso wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Segnala un problema o proponi un miglioramento](https://github.com/Turavien/dwd_rainradar/issues) · [Segnala una vulnerabilità in privato](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Politica di sicurezza](SECURITY.md) · [Dati di test e prestazioni](tests/fixtures/dwd/README.md)
