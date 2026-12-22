# DWD Rain Radar por Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Plej nova eldono](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Lasta enmeto](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Minimuma versio de Home Assistant 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Permesilo Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Testrezultoj](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Malfermi en HACS aŭ Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Agordi en Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Kiam komencos fali precipitaĵoj ĉe vi? Kiom falis dum la pasintaj 24 horoj? DWD Rain Radar respondas al ambaŭ demandoj en Home Assistant. Ĉi tiu sendependa integraĵo uzas malfermajn radarajn datumojn de Deutscher Wetterdienst (DWD), la germana nacia meteologia servo. Ĉiu loko respondas al krada ĉelo de proksimume 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Tipaj uzoj

Uzu la sensilojn por antaŭavertoj pri precipitaĵoj kaj sciigoj pri malfermitaj fenestroj, regado de tegmentaj fenestroj kaj markizoj, veterdependa ĝardenakvumado, planado de robotaj gazontondiloj, sciigoj pri aktuala neĝado aŭ glaciiĝanta pluvo, veteraj regpaneloj kaj observado de pluraj lokoj.

Radaraj prognozoj povas enhavi necertecojn kaj datumajn mankojn. La precipitaĵtipo priskribas la aktualan situacion, ne la estontan precipitaĵtipon. Uzu ankaŭ lokajn sensilojn kaj protektajn mekanismojn kiam sekureco aŭ prevento de damaĝoj gravas.

[Uzaj ekzemploj kaj YAML-agordoj (angle)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Instalado kaj agordado

Vi bezonas Home Assistant **2024.12.0** aŭ pli novan version kaj lokon en la radara kovra areo de DWD. Por aktualaj datumoj necesas retaliro al DWD. Kelkaj menueroj aperas en la angla eĉ kiam vi elektis Esperanton.

1. Serĉu **DWD Rain Radar** ĉe **Agordoj → Marketplace** ekde Home Assistant 2026.11 aŭ en **HACS** ĉe pli malnovaj versioj. Elŝutu la integraĵon.
2. Restartigu Home Assistant. Iru al **Agordoj → Devices & services → Add integration** kaj serĉu **DWD Rain Radar**. En versio 2024.12.0 la menuo **Agordoj** nomiĝas **Settings**.
3. Donu nomon al la loko kaj elektu ĝin sur la mapo aŭ enigu ĝiajn koordinatojn. Se la konekto al DWD malsukcesas, elektu **Daŭrigi agordon senrete**.
4. Poste elektu la deziratajn grupojn de sensiloj. Komence ĉiuj ses estas elektitaj.

Por ŝanĝi la grupojn, elektu **Configure** (⚙) ĉe la loko. Home Assistant forigas la entojn de la grupoj, kies elekton vi nuligas. Por ŝanĝi la nomon aŭ la koordinatojn, elektu **Reconfigure**.

<details>
<summary>Elekto de sensilgrupoj</summary>

![Elekto de sensilgrupoj](images/eo/options.png)

</details>

## Kion montras la sensiloj?

| Produkto de DWD | Signifo por via loko |
| --- | --- |
| RADOLAN RW | Mezurita kvanto de precipitaĵoj en mm dum la plej freŝa horo kun datumoj kaj dum periodoj ĝis 48 horoj. Ĉiuj periodoj finiĝas je la plej freŝa mezuro. |
| RADVOR RS | Prognozita kvanto en mm dum la unua horo aŭ la unuaj du horoj post la analiza tempo de DWD. Kiam DWD publikigas la prognozon, parto de la unua horo jam pasis. |
| RADVOR RV | Prognozita intenseco en mm/h por la nuna kvinminuta intervalo kaj por la intervaloj post 5, 10 kaj 15 minutoj. La maksimumo kaj la prognozo pri la apero de precipitaĵoj rilatas al la cetera prognozperiodo, ĝis du horoj post la analiza tempo. |
| HymecNG | Analizo de la speco de precipitaĵo apud la tersurfaco, ekzemple nebulpluvo, neĝo aŭ hajlo. La montrata tipo foje dependas ankaŭ de la aktuala prognozo de RV. |

**Tempo ĝis la sekvaj precipitaĵoj** montras la minutojn ĝis la unua intervalo kun precipitaĵoj. Dum jam falas precipitaĵoj, ĝi montras `0`. La sensilo **Precipitaĵoj nun kaj poste** povas indiki venontajn precipitaĵojn eĉ kiam mankas datumoj por determini la precizan komencon. **Neniuj precipitaĵoj atendataj** aperas nur se la datumoj indikas sekan veteron por ĉiu intervalo ĝis la fino de la prognozo.

<details>
<summary>Ĉiuj 20 entoj laŭ sensilgrupo, kun ekzempla vido</summary>

**Kvanto dum la pasinta horo**

* Kvanto dum la pasinta horo [mm]

**Sumoj por glitantaj periodoj (pasintaj 2–48 h)**

* Kvanto dum la pasintaj 2 h [mm]
* Kvanto dum la pasintaj 3 h [mm]
* Kvanto dum la pasintaj 6 h [mm]
* Kvanto dum la pasintaj 9 h [mm]
* Kvanto dum la pasintaj 12 h [mm]
* Kvanto dum la pasintaj 24 h [mm]
* Kvanto dum la pasintaj 36 h [mm]
* Kvanto dum la pasintaj 48 h [mm]

**Prognozitaj kvantoj (por la venonta horo kaj la venontaj 2 h)**

* Kvanto dum la venonta horo [mm]
* Kvanto dum la venontaj 2 h [mm]

**Intenseco (nun, post 5, 10 kaj 15 min, maksimumo dum la venontaj 2 h)**

* Nuna intenseco [mm/h]
* Intenseco post 5 min [mm/h]
* Intenseco post 10 min [mm/h]
* Intenseco post 15 min [mm/h]
* Maksimuma intenseco dum la venontaj 2 h [mm/h]

**Nuna speco de precipitaĵo (ekzemple pluvo, neĝo aŭ hajlo)**

* Nuna speco de precipitaĵo

**Precipitaĵaj eventoj (nun, tempo ĝis la sekvaj precipitaĵoj kaj perspektivo)**

* Tempo ĝis la sekvaj precipitaĵoj [min]
* Precipitaĵoj nun (duuma sensilo)
* Precipitaĵoj nun kaj poste

![Sensiloj por unu loko](images/eo/entities.png)

</details>

## Regpanelo kaj aŭtomatigoj

Por ambaŭ ekzemploj, ŝaltu la grupon de precipitaĵaj eventoj. La ekzemploj uzas la lokon **Home**. Se viaj identigiloj malsamas, trovu ilin ĉe **Agordoj → Devices & services → Entities** kaj adaptu la YAML-kodon.

### La sekvaj precipitaĵoj en unu linio

Aldonu karton de tipo **Manual** al via regpanelo kaj algluu la tutan YAML-kodon. La karto povas montri **Nun**, **Post 15 min** aŭ **Neniuj precipitaĵoj atendataj**. Se nur la komenca tempo estas nekonata, la karto tamen montras, ke oni atendas precipitaĵojn.

```yaml
type: markdown
title: Precipitaĵoj
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Nun
  {% elif outlook == 'none_expected' %}
    Neniuj precipitaĵoj atendataj
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Post {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Precipitaĵoj atendataj
  {% elif outlook == 'unavailable' %}
    Nedisponebla
  {% else %}
    Nekonata
  {% endif %}
```

### Antaŭaverto ĝis 15 minutojn antaŭ la komenco

Kreu malplenan aŭtomatigon, elektu **Edit in YAML** kaj algluu la ekzemplon. Konservu minutojn kiel mezurunuon de **Tempo ĝis la sekvaj precipitaĵoj**. Sciigo aperas en Home Assistant kiam la restanta tempo eniras la intervalon de 1 ĝis 15 minutoj. Se la prognozo saltas rekte al 12 minutoj, la mesaĝo indikas 12. Dum la retronombrado en tiu intervalo la sciigo ne ripetiĝas.

```yaml
alias: DWD Rain Radar – Antaŭaverto pri precipitaĵoj
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Precipitaĵoj atendataj
      message: >-
        Precipitaĵoj estas atendataj post ĉirkaŭ {{ trigger.to_state.state | int }} min.
```

Por ricevi la sciigon per telefono, anstataŭigu `persistent_notification.create` per la sciiga ago de via Companion App, ekzemple `notify.mobile_app_my_phone`. [Agordi poŝtelefonajn sciigojn](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Se vi havas fenestrosensilojn, anstataŭigu la kampon `message` per la jena bloko kaj enigu la identigilojn de viaj sensiloj. Uzu la saman krommarĝenon por `message` kiel por `title`. Kiam ĉiuj fenestroj estas fermitaj, la mesaĝo enhavas nur la prognozon.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Precipitaĵoj estas atendataj post ĉirkaŭ {{ trigger.to_state.state | int }} min.
  {% if windows %}Malfermitaj fenestroj: {{ windows | join(', ') }}.{% endif %}
```

Antaŭ ol akvumi la ĝardenon, kontrolu **Kvanto dum la pasintaj 24 h**. Ekzemple, vi povas mallongigi la akvumadon se falis almenaŭ 24 mm. Se Home Assistant povas regi la akvuman sistemon, aŭtomatigo povas uzi **Precipitaĵoj nun** por provizore ĉesigi la akvumadon kiam ekfalas precipitaĵoj. Per **Kvanto dum la venonta horo** vi povas aldoni al la sciigo la atendatan kvanton en mm.

## Ĝisdatigoj kaj solvado de problemoj

La sensilvaloroj estas rekalkulataj ĉiujn 30 sekundojn. DWD kutime publikigas RV, RS kaj HymecNG ĉiujn kvin minutojn kaj RW ĉiujn dek minutojn. La integraĵo konsideras la publikigan prokraston. La integraĵo elŝutas nur produktojn bezonatajn de almenaŭ unu loko. Por la tipo de precipitaĵo ĝi uzas ankaŭ RV. Ĝi retrovas mankantajn horojn de RW nur se iu loko uzas glitantajn sumojn.

### Kiam datumoj mankas

* **La agordado malsukcesas.** Kontrolu la radarkovradon kaj la retaliron al `opendata.dwd.de`. Ĉe ekfunkciigo Home Assistant povas uzi freŝajn lokajn datumojn. Se neniu elektita grupo havas uzeblajn datumojn, ĝi aŭtomate reprovas. Ne necesas rekrei la lokon.
* **Sensilgrupo mankas aŭ estas nedisponebla.** Kontrolu la agordojn de la loko. Se datumoj aĝas pli ol 39 minutojn por RW aŭ pli ol 13 minutojn por RS, RV aŭ HymecNG, la koncernaj sensiloj fariĝas nedisponeblaj.
* **La kvanto dum 24 aŭ 48 horoj estas nekonata.** La integraĵo fone elŝutas la mankantajn horajn datumojn. La sumo aperas nur kiam estas datumoj por ĉiu horo de la periodo, ankaŭ dum seka vetero. Mankanta valoro ne kalkuliĝas kiel 0 mm. Laŭ nia sperto datumoj foje mankas precipe ĉe la rando de la radara kovro de DWD.

### Kiam tipo kaj intenseco ne kongruas

* **Neklasifikita** povas aperi se HymecNG indikas **Neniuj precipitaĵoj** sed freŝaj datumoj de RV prognozas precipitaĵon dum la nuna kvinminuta intervalo, ekzemple 0,02 mm/h. La intenseco sola ne sufiĉas por determini la tipon.
* Kiam la signalo estas sub la detekta sojlo de HymecNG, aperas **Nedeterminebla**. Se freŝaj datumoj de RV montras, ke ne estas precipitaĵo en la nuna intervalo, aperas **Neniu speco detektita** anstataŭe.

### Diagnozo kaj loka arkivo

Elŝutu la diagnozajn datumojn ĉe la integraĵo por vidi la aĝon de la produktoj kaj eventualajn erarojn. La loknomo kaj koordinatoj estas ellasitaj. Kontrolu la tutan diagnozan dosieron antaŭ publika diskonigo. Antaŭ ol solvi konflikton, konservu sekurkopiojn de la koncernaj dosieroj ekster la arkivaj dosierujoj.

**Konflikto inter dosierujoj de radaraj datumoj.** Sub **Agordoj → System → Repairs** vi trovos la koncernajn dosiervojojn kaj instrukciojn por migrigi la datumojn.

Forigu lokon per la menuo de ĝia integraĵa ero. Kiam vi forigis la lastan lokon, vi povas forigi la dosierujon de lokaj radaraj datumoj `.cache/dwd_rainradar` el la agorda dosierujo de Home Assistant.

## Fontoj kaj permesilo

La datumojn disponigas Deutscher Wetterdienst (DWD). La projekto devenas de **DWD Precipitation** de Hoffmann77. Ekde 2026 Turavien amplekse modifis la derivitajn dosierojn kaj ĉi tiun README. La projekto estas distribuata laŭ la permesilo Apache 2.0. La deponejo konservas la MIT-avizon por pli fruaj komponantoj de wradlib. [Origina projekto](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Permesilo Apache 2.0](LICENSE) · [Avizo pri wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Raporti problemon aŭ proponi plibonigon](https://github.com/Turavien/dwd_rainradar/issues) · [Raporti sekurecan breĉon private](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Sekureca politiko](SECURITY.md) · [Testdatumoj de DWD kaj mezurado de rendimento](tests/fixtures/dwd/README.md)
