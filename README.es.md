# DWD Rain Radar para Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Última versión](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Último commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Pruebas](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Abrir en HACS o Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Configurar en Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

¿Cuándo llegarán las precipitaciones a tu ubicación y cuánto ha caído en las últimas 24 horas? DWD Rain Radar responde a ambas preguntas en Home Assistant. Esta integración independiente utiliza datos abiertos del radar de Deutscher Wetterdienst (DWD), el servicio meteorológico nacional de Alemania. Cada ubicación corresponde a una celda de aproximadamente 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Aplicaciones habituales

Utiliza los sensores para avisos de precipitación y notificaciones sobre ventanas abiertas, control de ventanas de tejado y toldos, riego del jardín según el tiempo, planificación de robots cortacésped, avisos de nevadas o lluvia engelante actuales, paneles meteorológicos y seguimiento de varias ubicaciones.

Las previsiones por radar pueden contener incertidumbres y lagunas de datos. El tipo de precipitación describe la situación actual, no el tipo de precipitación futuro. Utiliza también sensores locales y mecanismos de protección cuando la seguridad o la prevención de daños sean importantes.

[Ejemplos de uso y configuraciones YAML (en inglés)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Instalación y configuración

Necesitas Home Assistant **2024.12.0** o posterior y una ubicación dentro de la cobertura del radar del DWD. Para obtener datos actualizados se necesita acceso al DWD por Internet.

1. Busca **DWD Rain Radar** en **Configuración → Marketplace** a partir de Home Assistant 2026.11 o en **HACS** en versiones anteriores. Descarga la integración.
2. Reinicia Home Assistant. Ve a **Configuración → Dispositivos y servicios → Añadir integración** y busca **DWD Rain Radar**. En la versión 2024.12.0, **Configuración** se llama **Ajustes**.
3. Asigna un nombre, elige la ubicación en el mapa o introduce sus coordenadas. Si falla la conexión con el DWD, marca **Continuar la configuración sin conexión**.
4. Elige los grupos de sensores que quieras usar. Los seis grupos de sensores están seleccionados de forma predeterminada.

Para cambiar los grupos de sensores, selecciona **Configurar** (⚙) en la ubicación. Home Assistant elimina las entidades de los grupos que desmarques. Para cambiar el nombre o las coordenadas, elige **Reconfigurar** en el menú.

<details>
<summary>Selección de grupos de sensores</summary>

![Selección de grupos de sensores](images/es/options.png)

</details>

## Qué indican los sensores

| Producto de DWD | Lectura para la ubicación |
| --- | --- |
| RADOLAN RW | Precipitación acumulada medida en mm en la última hora disponible y en periodos de hasta 48 h. Todos terminan en la medición más reciente. |
| RADVOR RS | Acumulación prevista en mm durante la primera hora o las dos primeras horas a partir del análisis. Cuando se publica la previsión ya ha transcurrido parte de la primera hora. |
| RADVOR RV | Intensidad prevista en mm/h para el intervalo actual de cinco minutos y a 5, 10 y 15 min. El máximo y la previsión de precipitación abarcan el periodo restante, hasta dos horas después del análisis. |
| HymecNG | Análisis del tipo de precipitación cerca del suelo, por ejemplo llovizna, nieve o granizo. El tipo mostrado también puede depender de la previsión RV actual. |

**Tiempo hasta la próxima precipitación** indica los minutos hasta el primer intervalo con precipitación y marca 0 mientras precipita. **Previsión de precipitación** indica si hay precipitaciones o si se esperan más adelante, incluso cuando se desconoce la hora exacta de inicio. Para mostrar **No se esperan precipitaciones** se necesitan datos continuos sin precipitación hasta el final de la previsión.

<details>
<summary>Las 20 entidades por grupo de sensores</summary>

**Acumulación en la última hora**

* Acumulación en la última hora [mm]

**Acumulaciones en periodos móviles (últimas 2–48 h)**

* Acumulación en las últimas 2 h [mm]
* Acumulación en las últimas 3 h [mm]
* Acumulación en las últimas 6 h [mm]
* Acumulación en las últimas 9 h [mm]
* Acumulación en las últimas 12 h [mm]
* Acumulación en las últimas 24 h [mm]
* Acumulación en las últimas 36 h [mm]
* Acumulación en las últimas 48 h [mm]

**Acumulaciones previstas (próxima hora y próximas 2 h)**

* Acumulación en la próxima hora [mm]
* Acumulación en las próximas 2 h [mm]

**Intensidad (actual, a 5, 10 y 15 min, máxima en las próximas 2 h)**

* Intensidad actual [mm/h]
* Intensidad dentro de 5 min [mm/h]
* Intensidad dentro de 10 min [mm/h]
* Intensidad dentro de 15 min [mm/h]
* Intensidad máxima en las próximas 2 h [mm/h]

**Tipo de precipitación actual (por ejemplo, lluvia, nieve o granizo)**

* Tipo de precipitación actual

**Episodios de precipitación (en curso, tiempo hasta la próxima precipitación y previsión)**

* Tiempo hasta la próxima precipitación [min]
* Precipitación en curso (Sensor binario)
* Previsión de precipitación

![Lecturas de los sensores de una ubicación](images/es/entities.png)

</details>

## Paneles y automatizaciones

Activa el grupo de episodios de precipitación. Los ejemplos usan la ubicación **Home**. Si tus identificadores son distintos, consúltalos en **Configuración → Dispositivos y servicios → Entidades** y adapta el YAML.

### Próxima precipitación en una línea

Añade al panel una tarjeta de tipo **Manual** y pega el YAML completo. La tarjeta puede mostrar **Ahora**, **Dentro de 15 min** o **No se esperan precipitaciones**. Si solo se desconoce la hora de inicio, verás la previsión.

```yaml
type: markdown
title: Precipitación
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Ahora
  {% elif outlook == 'none_expected' %}
    No se esperan precipitaciones
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Dentro de {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Se esperan precipitaciones
  {% elif outlook == 'unavailable' %}
    No disponible
  {% else %}
    Desconocido
  {% endif %}
```

### Aviso de precipitación

Crea una automatización vacía y pega el ejemplo mediante **Editar en YAML**. Mantén los minutos como unidad del sensor **Tiempo hasta la próxima precipitación**. Se envía un aviso cuando el tiempo previsto entra en el intervalo de 1 a 15 minutos. Si salta directamente a 12, el aviso indica 12. La cuenta atrás no repite el aviso dentro de ese intervalo.

```yaml
alias: DWD Rain Radar – Aviso de precipitación
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Se esperan precipitaciones
      message: >-
        Se esperan precipitaciones en unos {{ trigger.to_state.state | int }} min.
```

Para recibir el aviso en el móvil, sustituye `persistent_notification.create` por la acción de la aplicación Companion, por ejemplo `notify.mobile_app_my_phone`. [Avisos en el móvil](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Si tienes sensores de apertura en las ventanas, sustituye `message` por este bloque, alinéalo con `title` e introduce los identificadores de tus sensores. Con todas las ventanas cerradas solo se muestra la previsión.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Se esperan precipitaciones en unos {{ trigger.to_state.state | int }} min.
  {% if windows %}Ventanas abiertas: {{ windows | join(', ') }}.{% endif %}
```

Antes de regar, consulta **Acumulación en las últimas 24 h**. Por ejemplo, puedes acortar el ciclo a partir de 24 mm. Si Home Assistant puede controlar el riego, una automatización activada por **Precipitación en curso** puede pausarlo al empezar las precipitaciones. Incluye **Acumulación en la próxima hora** en el aviso para indicar la cantidad prevista en mm.

## Actualización y resolución de problemas

Los sensores se evalúan cada 30 segundos. DWD suele publicar RV, RS y HymecNG cada cinco minutos y RW cada diez. La integración tiene en cuenta el retraso de publicación. Solo se descargan los productos que necesita al menos una ubicación. Para el tipo de precipitación también se usa RV. Solo se recuperan las horas de RW que faltan si alguna ubicación usa acumulados móviles.

### Cuando faltan datos

* **Falla la configuración.** Comprueba la cobertura y el acceso a `opendata.dwd.de`. Al arrancar, Home Assistant puede usar datos locales recientes. Si ningún grupo seleccionado tiene datos válidos, vuelve a intentarlo automáticamente. No hace falta crear de nuevo la ubicación.
* **Falta un grupo o no está disponible.** Comprueba las opciones. Los datos caducan pasados 39 min para RW o 13 min para RS, RV y HymecNG. Los sensores afectados dejan de estar disponibles.
* **Acumulación de 24 o 48 h desconocida.** Las horas que faltan se descargan en segundo plano. El total solo se muestra cuando hay datos de todas las horas, incluso en condiciones secas. Un dato ausente no equivale a 0 mm. Por experiencia, puede haber lagunas ocasionales sobre todo en los límites de la cobertura del radar del DWD.

### Cuando el tipo y la intensidad no coinciden

* Puede aparecer **Sin clasificar** si HymecNG indica **Sin precipitación** pero los datos recientes de RV prevén precipitación para el intervalo actual de cinco minutos, por ejemplo 0,02 mm/h. La intensidad por sí sola no determina el tipo.
* Si la señal está por debajo del umbral de detección de HymecNG, se muestra **No se puede determinar**. Si los datos recientes de RV indican que no hay precipitaciones en el intervalo actual, se muestra **Ningún tipo de precipitación** en su lugar.

### Diagnóstico y archivo local

Descarga el diagnóstico de la integración para consultar la antigüedad y los errores. Se omiten el nombre y las coordenadas. Revisa todo el archivo de diagnóstico antes de publicarlo. Antes de resolver un conflicto, guarda una copia de los archivos afectados fuera de las carpetas del archivo de radar.

**Conflicto entre carpetas de datos radar.** En **Configuración → Sistema → Reparaciones** encontrarás las rutas afectadas y las instrucciones de migración.

Elimina la ubicación desde el menú de la integración. Tras eliminar la última, puedes borrar la carpeta de datos radar `.cache/dwd_rainradar` del directorio de configuración de Home Assistant.

## Créditos y licencia

Datos de Deutscher Wetterdienst (DWD). El proyecto deriva de **DWD Precipitation**, de Hoffmann77. Desde 2026 Turavien ha modificado sustancialmente los archivos derivados y este README. Se distribuye bajo la licencia Apache 2.0 y conserva el aviso MIT de los componentes anteriores de wradlib. [Proyecto original](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Aviso de wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Informar de un problema o sugerir una mejora](https://github.com/Turavien/dwd_rainradar/issues) · [Informar de una vulnerabilidad en privado](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Política de seguridad](SECURITY.md) · [Datos de prueba y rendimiento](tests/fixtures/dwd/README.md)
