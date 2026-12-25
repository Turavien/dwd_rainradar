# DWD Rain Radar pour Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Dernière version](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Dernier commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Tests](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Ouvrir dans HACS ou Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Configurer dans Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Quand les précipitations atteindront-elles votre emplacement et quelle quantité est tombée en 24 heures ? DWD Rain Radar répond à ces deux questions dans Home Assistant. Cette intégration indépendante exploite les données radar ouvertes de Deutscher Wetterdienst (DWD), le service météorologique national allemand. Chaque emplacement correspond à une maille d’environ 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Applications courantes

Utilisez les capteurs pour les alertes de précipitations et les notifications de fenêtres ouvertes, la commande des fenêtres de toit et des stores extérieurs, l’arrosage du jardin selon la météo, la planification des robots tondeuses, les notifications de chutes de neige ou de pluie verglaçante en cours, les tableaux de bord météo et la surveillance de plusieurs emplacements.

Les prévisions radar peuvent comporter des incertitudes et des lacunes de données. Le type de précipitations décrit la situation actuelle, et non le type de précipitations à venir. Utilisez aussi des capteurs locaux et des dispositifs de protection lorsque la sécurité ou la prévention des dommages est importante.

[Exemples d’utilisation et configurations YAML (en anglais)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Installation et configuration

Il faut Home Assistant **2024.12.0** ou une version ultérieure et un emplacement couvert par les radars du DWD. L’accès au DWD par Internet est nécessaire pour obtenir des données à jour.

1. Recherchez **DWD Rain Radar** dans **Paramètres → Marketplace** à partir de Home Assistant 2026.11 ou dans **HACS** pour les versions antérieures. Téléchargez l’intégration.
2. Redémarrez Home Assistant. Ouvrez **Paramètres → Appareils et services → Ajouter une intégration** et recherchez **DWD Rain Radar**.
3. Nommez l’emplacement, choisissez-le sur la carte ou saisissez ses coordonnées. Si la connexion au DWD échoue, cochez **Poursuivre la configuration hors ligne**.
4. Choisissez les groupes de capteurs souhaités. Les six groupes de capteurs sont présélectionnés.

Pour choisir les groupes de capteurs, sélectionnez **Configurer** (⚙) pour l’emplacement. Home Assistant supprime les entités des groupes désélectionnés. Pour modifier le nom ou les coordonnées, choisissez **Reconfigurer** dans le menu.

<details>
<summary>Choix des groupes de capteurs</summary>

![Choix des groupes de capteurs](images/fr/options.png)

</details>

## Que mesurent les capteurs ?

| Produit DWD | Valeur pour l’emplacement |
| --- | --- |
| RADOLAN RW | Cumul mesuré en mm pour la dernière heure disponible et sur des périodes allant jusqu’à 48 h. Toutes se terminent à la dernière mesure. |
| RADVOR RS | Cumul prévu en mm sur la première heure ou les deux premières heures suivant l’heure d’analyse. À la publication, la première heure est déjà entamée. |
| RADVOR RV | Intensité prévue en mm/h pour l’intervalle actuel de cinq minutes et à +5, +10 et +15 min. Le maximum et la tendance couvrent le reste de la prévision, jusqu’à deux heures après l’analyse. |
| HymecNG | Type de précipitations près du sol (bruine, neige, grêle…). Le type affiché tient parfois compte de la prévision RV en cours. |

Le capteur **Délai avant les prochaines précipitations** compte les minutes jusqu’au premier intervalle avec précipitations et indique 0 pendant les précipitations. **Tendance** indique si des précipitations sont en cours ou à prévoir, même lorsque l’heure de début est inconnue. L’état **Aucune précipitation prévue** exige des données continues sans précipitations jusqu’à la fin de la prévision.

<details>
<summary>Les 20 entités par groupe de capteurs</summary>

**Cumul de la dernière heure**

* Cumul de la dernière heure [mm]

**Cumuls glissants (2 à 48 dernières heures)**

* Cumul des 2 dernières heures [mm]
* Cumul des 3 dernières heures [mm]
* Cumul des 6 dernières heures [mm]
* Cumul des 9 dernières heures [mm]
* Cumul des 12 dernières heures [mm]
* Cumul des 24 dernières heures [mm]
* Cumul des 36 dernières heures [mm]
* Cumul des 48 dernières heures [mm]

**Cumuls prévus (prochaine heure et 2 prochaines heures)**

* Cumul prévu pour la prochaine heure [mm]
* Cumul prévu sur 2 h [mm]

**Intensité (actuelle, à +5, +10 et +15 min, maximum dans les 2 prochaines heures)**

* Intensité actuelle [mm/h]
* Intensité dans 5 min [mm/h]
* Intensité dans 10 min [mm/h]
* Intensité dans 15 min [mm/h]
* Intensité maximale dans les 2 prochaines heures [mm/h]

**Type de précipitations actuel (pluie, neige ou grêle, par exemple)**

* Type de précipitations actuel

**Épisodes de précipitations (en cours, délai avant les prochaines précipitations, tendance)**

* Délai avant les prochaines précipitations [min]
* Précipitations en cours (Capteur binaire)
* Tendance

![Valeurs des capteurs pour un emplacement](images/fr/entities.png)

</details>

## Tableau de bord et automatisations

Activez le groupe des épisodes de précipitations. Les exemples utilisent le lieu **Home**. Si vos identifiants diffèrent, retrouvez-les dans **Paramètres → Appareils et services → Entités** et adaptez le YAML.

### Les prochaines précipitations en une ligne

Dans le tableau de bord, choisissez le type de carte **Manuel** et collez tout le YAML. La carte peut afficher **Maintenant**, **Dans 15 min** ou **Aucune précipitation prévue**. Si seul le délai est inconnu, la carte affiche la tendance.

```yaml
type: markdown
title: Précipitations
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Maintenant
  {% elif outlook == 'none_expected' %}
    Aucune précipitation prévue
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Dans {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Précipitations prévues
  {% elif outlook == 'unavailable' %}
    Indisponible
  {% else %}
    Inconnu
  {% endif %}
```

### Alerte de précipitations

Créez une automatisation vide et collez l’exemple via **Modifier en YAML**. Conservez les minutes comme unité du capteur **Délai avant les prochaines précipitations**. L’alerte se déclenche à l’entrée dans la plage de 1 à 15 minutes. Un passage direct à 12 minutes annonce 12 minutes. Le décompte ne répète pas l’alerte.

```yaml
alias: DWD Rain Radar – Alerte de précipitations
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Précipitations prévues
      message: >-
        Précipitations prévues dans environ {{ trigger.to_state.state | int }} min.
```

Pour une notification sur téléphone, remplacez `persistent_notification.create` par l’action de votre application Companion, par exemple `notify.mobile_app_my_phone`. [Notifications mobiles](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Avec des contacts de fenêtre, remplacez `message` par le bloc suivant. Alignez `message` sur `title` et adaptez les identifiants. Si toutes les fenêtres sont fermées, le message contient uniquement la prévision.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Précipitations prévues dans environ {{ trigger.to_state.state | int }} min.
  {% if windows %}Fenêtres ouvertes : {{ windows | join(', ') }}.{% endif %}
```

Avant d’arroser, consultez **Cumul des 24 dernières heures**. Vous pouvez par exemple raccourcir le cycle à partir de 24 mm. Si Home Assistant peut piloter votre système d’arrosage, une automatisation déclenchée par **Précipitations en cours** peut suspendre l’arrosage dès le début des précipitations. Ajoutez **Cumul prévu pour la prochaine heure** à la notification pour indiquer le cumul prévu en mm.

## Actualisation et dépannage

Les capteurs sont évalués toutes les 30 secondes. Le DWD publie généralement RV, RS et HymecNG toutes les cinq minutes et RW toutes les dix minutes. L’intégration tient compte du délai de publication. Seuls les produits nécessaires à au moins un emplacement sont téléchargés. Le type de précipitations utilise aussi RV. Les heures RW manquantes ne sont récupérées que si un emplacement utilise les cumuls glissants.

### En cas de données manquantes

* **Échec de la configuration.** Vérifiez la couverture radar et l’accès à `opendata.dwd.de`. Au démarrage, Home Assistant peut utiliser les données locales récentes. Si aucun groupe sélectionné ne dispose de données exploitables, il réessaie automatiquement. Inutile de recréer l’emplacement.
* **Groupe absent ou indisponible.** Vérifiez les options. Les données de plus de 39 min pour RW ou 13 min pour RS, RV et HymecNG sont périmées. Les capteurs concernés deviennent indisponibles.
* **Cumul sur 24 ou 48 h inconnu.** Les heures manquantes sont téléchargées en arrière-plan. Le cumul ne s’affiche qu’une fois toutes les heures disponibles, même par temps sec. Une lacune ne vaut pas 0 mm. D’après notre expérience, des lacunes surviennent occasionnellement, surtout en bordure de la couverture radar du DWD.

### Quand le type et l’intensité divergent

* **Non classé** peut apparaître si HymecNG indique **Aucune précipitation** mais que les données RV récentes prévoient des précipitations pour les cinq minutes en cours, par exemple 0,02 mm/h. L’intensité seule ne permet pas de déterminer le type.
* Le capteur affiche **Impossible à déterminer** lorsque le signal est inférieur au seuil de détection de HymecNG. Si les données RV récentes indiquent une absence de précipitations pendant l’intervalle en cours, il affiche alors **Aucun type de précipitations**.

### Diagnostic et archives locales

Téléchargez le diagnostic depuis l’intégration pour consulter l’âge des données et les erreurs. Le nom et les coordonnées de l’emplacement y sont omis. Vérifiez tout le fichier de diagnostic avant de le publier. Avant de résoudre un conflit, sauvegardez les fichiers concernés en dehors des dossiers d’archives.

**Conflit d’archives.** Ouvrez **Paramètres → Système → Corrections** pour trouver les chemins concernés et les consignes de migration.

Supprimez l’emplacement depuis le menu de l’intégration. Après la suppression du dernier emplacement, vous pouvez effacer le dossier de données radar `.cache/dwd_rainradar` du répertoire de configuration de Home Assistant.

## Crédits et licence

Données de Deutscher Wetterdienst (DWD). Ce projet est issu de **DWD Precipitation** de Hoffmann77. Depuis 2026, Turavien a profondément remanié les fichiers dérivés et ce README. Le projet est distribué sous licence Apache 2.0. Le dépôt conserve la notice MIT des anciens composants de wradlib. [Projet d’origine](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Notice wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Signaler un problème ou proposer une amélioration](https://github.com/Turavien/dwd_rainradar/issues) · [Signaler une faille en privé](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Politique de sécurité](SECURITY.md) · [Données de test et mesures de performance](tests/fixtures/dwd/README.md)
