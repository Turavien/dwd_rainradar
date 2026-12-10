<div dir="rtl" lang="ar">

# رادار الهطول DWD Rain Radar لـ Home Assistant

<div dir="ltr">

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz/)
[![آخر إصدار](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![آخر تعديل](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![نتائج الاختبارات](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![فتح المستودع في HACS أو Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![بدء الإعداد في Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

</div>

متى يبدأ الهطول في موقعك، وما كميته خلال الساعات الأربع والعشرين الماضية؟ يجيب DWD Rain Radar عن هذين السؤالين في Home Assistant. يستخدم هذا التكامل المستقل بيانات الرادار المفتوحة التي تنشرها هيئة الأرصاد الجوية الوطنية الألمانية Deutscher Wetterdienst (DWD). يقابل كل موقع خلية في شبكة الرادار تبلغ أبعادها نحو 1 × 1 كم، وتشترك المواقع في البيانات المنزّلة. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## استخدامات شائعة

يمكن استخدام المستشعرات للتنبيه قبل الهطول والإبلاغ عن النوافذ المفتوحة، والتحكم في نوافذ السقف والمظلات، وتكييف ري الحديقة مع الطقس، وجدولة عمل جزازات العشب الآلية، والتنبيه عند تساقط الثلوج أو هطول المطر المتجمد حاليًا، وعرض بيانات الطقس ومراقبة عدة مواقع.

قد تتضمن توقعات الرادار حالات من عدم اليقين وفجوات في البيانات. يصف نوع الهطول الحالة الحالية ولا يتنبأ بنوع الهطول مستقبلًا. استخدم مستشعرات محلية وآليات حماية إضافية في التطبيقات المتعلقة بالسلامة أو منع الأضرار.

[أمثلة تطبيقية وإعدادات YAML (بالإنجليزية)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## التثبيت والإعداد

تحتاج إلى الإصدار **2024.12.0** من Home Assistant أو إصدار أحدث، واتصال بالإنترنت يتيح الوصول إلى DWD، وموقع ضمن نطاق تغطية الرادار.

1. افتح المستودع في HACS أو Marketplace ونزّل **DWD Rain Radar**. يتوفر Marketplace المدمج ابتداءً من Home Assistant 2026.11، بينما تتطلب الإصدارات الأقدم HACS. للإضافة يدويًا، استخدم العنوان `https://github.com/Turavien/dwd_rainradar` واختر نوع التكامل.
2. أعد تشغيل Home Assistant، ثم افتح **إعدادات ← الأجهزة والخدمات ← إضافة التكامل** وابحث عن **DWD Rain Radar**. في الإصدار 2024.12.0 تظهر بعض الخيارات بالإنجليزية، ومنها **Devices & services** و**Reconfigure** و**Repairs**.
3. أدخل اسمًا للموقع وحدّده على الخريطة أو أدخل إحداثياته. مجموعات المستشعرات الست محدّدة مسبقًا.

لتغيير مجموعات المستشعرات، اختر **تهيئة** (⚙) بجانب الموقع. يزيل Home Assistant كيانات المجموعات التي تلغي تحديدها. لتغيير الاسم أو الإحداثيات، اختر **إعادة التكوين** من القائمة.

<details>
<summary>اختيار مجموعات المستشعرات</summary>

![اختيار مجموعات المستشعرات](images/ar/options.png)

</details>

## ما الذي تقيسه المستشعرات؟

| منتج DWD | ما تعنيه القراءة في موقعك |
| --- | --- |
| RADOLAN RW | كمية الهطول المقيسة بالمليمتر في آخر ساعة تتوفر لها بيانات، وفي فترات تصل إلى 48 ساعة. تنتهي جميع الفترات عند آخر قياس. |
| RADVOR RS | كمية الهطول المتوقعة بالمليمتر خلال الساعة الأولى أو الساعتين الأوليين من وقت التحليل. يكون جزء من الساعة الأولى قد انقضى عند نشر التوقع. |
| RADVOR RV | شدة الهطول المتوقعة بالمليمتر في الساعة للفترة الحالية التي مدتها خمس دقائق، وبعد 5 و10 و15 دقيقة. تشمل الشدة القصوى وتوقع الهطول ما تبقى من فترة التنبؤ، حتى ساعتين من وقت التحليل. |
| HymecNG | تحليل نوع الهطول قرب سطح الأرض، مثل الرذاذ أو الثلج أو البَرَد. وهذا التحليل مستقل عن توقعات RV. |

يعرض مستشعر **الوقت المتبقي حتى الهطول التالي** عدد الدقائق حتى أول فترة يُتوقع فيها هطول، ويعرض صفرًا أثناء الهطول. يبيّن مستشعر **توقع الهطول** ما إذا كان هناك هطول الآن أو كان متوقعًا لاحقًا، حتى لو لم يُعرف وقت بدايته بدقة. تتطلب حالة **لا يُتوقع هطول** تغطية متصلة ببيانات لا تشير إلى هطول حتى نهاية فترة التوقع.

<details>
<summary>الكيانات العشرون بحسب مجموعة المستشعرات</summary>

**كمية الهطول خلال الساعة الماضية**

* كمية الهطول خلال الساعة الماضية [mm]

**المجاميع المتحركة (فترات سابقة تتراوح بين ساعتين و48 ساعة)**

* كمية الهطول خلال الساعتين الماضيتين [mm]
* كمية الهطول خلال آخر 3 ساعات [mm]
* كمية الهطول خلال آخر 6 ساعات [mm]
* كمية الهطول خلال آخر 9 ساعات [mm]
* كمية الهطول خلال آخر 12 ساعة [mm]
* كمية الهطول خلال آخر 24 ساعة [mm]
* كمية الهطول خلال آخر 36 ساعة [mm]
* كمية الهطول خلال آخر 48 ساعة [mm]

**الكميات المتوقعة (خلال الساعة المقبلة وخلال الساعتين المقبلتين)**

* كمية الهطول خلال الساعة المقبلة [mm]
* كمية الهطول خلال الساعتين المقبلتين [mm]

**شدة الهطول (الآن وبعد 5 و10 و15 دقيقة، وأقصى شدة خلال الساعتين المقبلتين)**

* شدة الهطول الحالية [mm/h]
* شدة الهطول بعد 5 دقائق [mm/h]
* شدة الهطول بعد 10 دقائق [mm/h]
* شدة الهطول بعد 15 دقيقة [mm/h]
* أقصى شدة هطول خلال الساعتين المقبلتين [mm/h]

**نوع الهطول الحالي (مثل المطر أو الثلج أو البَرَد)**

* نوع الهطول الحالي

**أحداث الهطول (الهطول الآن، والوقت حتى الهطول التالي، وتوقع الهطول)**

* الوقت المتبقي حتى الهطول التالي [min]
* هطول الآن (مستشعر ثنائي)
* توقع الهطول

![قراءات المستشعرات في أحد المواقع](images/ar/entities.png)

</details>

## لوحة المعلومات والأتمتة

فعّل مجموعة أحداث الهطول. انسخ معرّفات كيانات موقعك من **إعدادات ← الأجهزة والخدمات ← الكيانات** واستبدل بها المعرّفات في أمثلة YAML.

### الهطول التالي في سطر واحد

اختر نوع البطاقة **يدوي** في لوحة المعلومات والصق مثال YAML كاملًا. من أمثلة ما تعرضه البطاقة **الآن** أو **بعد <bdi dir="ltr">15 min</bdi>** أو **لا يُتوقع هطول**. إذا كان وقت البداية وحده مجهولًا، فستعرض البطاقة توقع الهطول.

<div dir="ltr">

```yaml
type: markdown
title: الهطول
content: |-
  {% set outlook = states('sensor.example_outlook') %}
  {% set timer = 'sensor.example_next_precipitation_in' %}
  {% if outlook == 'active' %}
    الآن
  {% elif outlook == 'none_expected' %}
    لا يُتوقع هطول
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    بعد {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    هطول متوقع
  {% elif outlook == 'unavailable' %}
    غير متوفر
  {% else %}
    غير معروف
  {% endif %}
```

</div>

### تنبيه بالهطول

أنشئ أتمتة فارغة واختر **تحرير باستخدام YAML** للصق المثال. أبقِ الدقائق وحدةً للمستشعر **الوقت المتبقي حتى الهطول التالي**. يصلك تنبيه عندما يدخل الوقت المتوقع في النطاق من دقيقة إلى 15 دقيقة. فإذا انتقل مباشرة إلى 12 دقيقة فستذكر الرسالة 12 دقيقة. لا يتكرر التنبيه أثناء العد التنازلي ضمن هذا النطاق.

<div dir="ltr">

```yaml
alias: DWD Rain Radar – تنبيه بالهطول
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.example_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: هطول متوقع
      message: >-
        يُتوقع هطول بعد نحو {{ trigger.to_state.state | int }} د.
```

</div>

لإرسال التنبيه إلى الهاتف، استبدل الإجراء `persistent_notification.create` بإجراء الإشعارات الخاص بتطبيق Companion، مثل `notify.mobile_app_my_phone`. [إشعارات الهاتف](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

إذا كانت لديك مستشعرات لفتح النوافذ، فاستبدل حقل `message` بالكتلة التالية وأدخل معرّفات المستشعرات. استخدم المسافة البادئة نفسها للحقلين `message` و`title`. إذا كانت جميع النوافذ مغلقة فستعرض الرسالة التوقع وحده.

<div dir="ltr">

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  يُتوقع هطول بعد نحو {{ trigger.to_state.state | int }} د.
  {% if windows %}النوافذ المفتوحة: {{ windows | join(', ') }}.{% endif %}
```

</div>

قبل ري الحديقة تحقّق من **كمية الهطول خلال آخر 24 ساعة**. يمكنك مثلًا تقصير دورة الري إذا بلغت الكمية 24 مم على الأقل. إذا كان بإمكان Home Assistant التحكّم في نظام الري، فيمكن لأتمتة تستخدم **هطول الآن** تعليق الري عند بدء الهطول. أدرج **كمية الهطول خلال الساعة المقبلة** في التنبيه لعرض الكمية المتوقعة بالمليمتر.

## تحديث البيانات وحل المشكلات

تُقيَّم قراءات المستشعرات كل 30 ثانية. تنشر DWD عادةً منتجات RV وRS وHymecNG كل خمس دقائق، وRW كل عشر دقائق. يراعي التكامل التأخر في نشر البيانات. عند كل تحديث، تشترك المواقع في البيانات المنزّلة لكل منتج راداري.

* **تعذّر الإعداد.** تحقّق من تغطية الرادار وإمكان الوصول إلى `opendata.dwd.de`.
* **مجموعة مفقودة أو غير متاحة.** راجع خيارات الموقع. تصبح البيانات قديمة إذا تجاوز عمرها 39 دقيقة لمنتج RW أو 13 دقيقة لمنتجات RS وRV وHymecNG. تصبح المستشعرات المعنية غير متاحة. نزّل بيانات التشخيص من مدخل التكامل للاطلاع على عمر البيانات والأخطاء. يُحذف منها اسم الموقع وإحداثياته.
* **مجموع الهطول خلال 24 أو 48 ساعة غير معروف.** تُنزّل الساعات الناقصة في الخلفية. لا يظهر المجموع حتى تتوفر بيانات جميع ساعات الفترة، حتى في الطقس الجاف.
* **يبدو أن نوع الهطول وشدته لا يتطابقان.** يستخدم HymecNG وRV بيانات مختلفة. إذا كانت قراءة HymecNG دون عتبة الكشف وكانت فترة RV الحالية حديثة وخالية من الهطول، تظهر حالة **لم يُرصد نوع للهطول**. في سائر الحالات التي تكون فيها القراءة دون العتبة تظهر حالة **دون عتبة الكشف**. أما حالة **لا يوجد هطول** فهي تصنيف صريح من HymecNG.
* **تعارض في الأرشيف.** افتح **إعدادات ← النظام ← الإصلاحات** للاطلاع على المسارات المعنية وإرشادات نقل مجلد البيانات.

احذف الموقع من قائمة مدخل التكامل. بعد حذف آخر موقع يمكنك حذف مجلد بيانات الرادار <bdi dir="ltr"><code>.cache/dwd_rainradar</code></bdi> من مجلد إعدادات Home Assistant.

## مصدر البيانات والترخيص

البيانات من Deutscher Wetterdienst (DWD). يستند المشروع إلى **DWD Precipitation** من تطوير Hoffmann77. ومنذ عام 2026 أدخل Turavien تعديلات جوهرية على الملفات المشتقة وملف README هذا. يُوزَّع المشروع بموجب ترخيص Apache 2.0 ويحتفظ بإشعار ترخيص MIT الخاص بمكوّنات wradlib السابقة. [المشروع الأصلي](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [إشعار wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[الإبلاغ عن مشكلة أو اقتراح تحسين](https://github.com/Turavien/dwd_rainradar/issues) · [بيانات الاختبار وقياسات الأداء](tests/fixtures/dwd/README.md)

</div>
