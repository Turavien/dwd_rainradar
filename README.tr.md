# Home Assistant için DWD Rain Radar

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Son sürüm](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Son commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Test sonuçları](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![HACS veya Marketplace ile aç](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Home Assistant kurulumunu başlat](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Bulunduğunuz yerde yağış ne zaman başlayacak? Son 24 saatte ne kadar yağış düştü? DWD Rain Radar, Home Assistant içinde her iki soruyu da yanıtlar. Bu bağımsız entegrasyon, Almanya’nın ulusal meteoroloji kurumu Deutscher Wetterdienst (DWD) tarafından yayımlanan açık radar verilerini kullanır. Her konum yaklaşık 1 × 1 km’lik bir hücreye karşılık gelir. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Tipik kullanım alanları

Sensörleri yağış uyarıları ve açık pencere bildirimleri, çatı pencereleri ve tentelerin kontrolü, hava durumuna bağlı bahçe sulama, robot çim biçme makinelerinin çalışma planlaması, mevcut kar yağışı veya donan yağmur bildirimleri, hava durumu panoları ve birden fazla konumun izlenmesi için kullanın.

Radar tahminleri belirsizlikler ve veri boşlukları içerebilir. Yağış türü mevcut durumu açıklar, gelecekteki yağış türünü göstermez. Güvenliğin veya hasar önlemenin önemli olduğu uygulamalarda ek yerel sensörler ve koruma mekanizmaları kullanın.

[Kullanım örnekleri ve YAML yapılandırmaları (İngilizce)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Kurulum ve yapılandırma

Home Assistant **2024.12.0** veya üzeri ve DWD radar kapsama alanında bir konum gerekir. Güncel veriler için DWD’ye internet erişimi gerekir.

1. Home Assistant 2026.11 ve sonrasında **Ayarlar → Marketplace** bölümünde, önceki sürümlerde **HACS** içinde **DWD Rain Radar** entegrasyonunu arayıp indirin.
2. Home Assistant’ı yeniden başlatın. **Ayarlar → Cihazlar ve hizmetler → Entegrasyon ekle** yolunu izleyip **DWD Rain Radar** entegrasyonunu arayın.
3. Konuma ad verin, haritadan seçin veya koordinatları girin. DWD bağlantısı kurulamazsa **Kuruluma çevrimdışı devam et** seçeneğini işaretleyin.
4. İstediğiniz sensör gruplarını seçin. Başlangıçta altı sensör grubunun tümü seçilidir.

Sensör gruplarını değiştirmek için konumun yanındaki **Yapılandır** (⚙) seçeneğini kullanın. Home Assistant seçimi kaldırılan grupların varlıklarını siler. Adı veya koordinatları değiştirmek için menüden **Yeniden Yapılandır** seçeneğini seçin.

<details>
<summary>Sensör gruplarını seçme</summary>

![Sensör gruplarını seçme](images/tr/options.png)

</details>

## Sensörler neyi gösterir?

| DWD ürünü | Konum için anlamı |
| --- | --- |
| RADOLAN RW | Ölçüm verisi bulunan son bir saat ve 48 saate kadar uzanan dönemler için mm cinsinden ölçülen toplam yağış. Tüm dönemler son ölçümde biter. |
| RADVOR RS | Analiz zamanından itibaren ilk bir veya iki saat için mm cinsinden beklenen toplam yağış. Tahmin yayımlandığında ilk saatin bir bölümü geçmiştir. |
| RADVOR RV | İçinde bulunulan beş dakikalık aralık ve 5, 10, 15 dakika sonrası için mm/h cinsinden tahmini yağış şiddeti. En yüksek değer ve genel tahmin, analizden en fazla iki saat sonrasına kadar kalan süreyi kapsar. |
| HymecNG | Yere yakın yağış türünün analizi (örneğin çisenti, kar veya dolu). Gösterilen tür bazen güncel RV tahminine de bağlıdır. |

**Bir sonraki yağışa kalan süre** ilk yağışlı aralığa kalan dakikayı, yağış sürerken de 0 değerini gösterir. **Yağış beklentisi** sensörü, başlangıç zamanı bilinmese bile şu anda yağış olup olmadığını veya daha sonra yağış beklenip beklenmediğini gösterir. **Yağış beklenmiyor** durumu için tahmin sonuna kadar kesintisiz yağışsız veri gerekir.

<details>
<summary>Sensör gruplarına göre 20 varlık</summary>

**Son 1 saatteki yağış**

* Son 1 saatteki yağış [mm]

**Kayan zaman aralıklarındaki toplamlar (son 2–48 saat)**

* Son 2 saatteki yağış [mm]
* Son 3 saatteki yağış [mm]
* Son 6 saatteki yağış [mm]
* Son 9 saatteki yağış [mm]
* Son 12 saatteki yağış [mm]
* Son 24 saatteki yağış [mm]
* Son 36 saatteki yağış [mm]
* Son 48 saatteki yağış [mm]

**Beklenen toplamlar (önümüzdeki 1 ve 2 saat)**

* Önümüzdeki 1 saatte beklenen yağış [mm]
* Önümüzdeki 2 saatte beklenen yağış [mm]

**Yağış şiddeti (şimdi, 5, 10 ve 15 dakika sonra, önümüzdeki 2 saatte en yüksek değer)**

* Güncel yağış şiddeti [mm/h]
* 5 dakika sonraki yağış şiddeti [mm/h]
* 10 dakika sonraki yağış şiddeti [mm/h]
* 15 dakika sonraki yağış şiddeti [mm/h]
* Önümüzdeki 2 saatte en yüksek yağış şiddeti [mm/h]

**Güncel yağış türü (örneğin yağmur, kar veya dolu)**

* Güncel yağış türü

**Yağış olayları (şu anda yağış, bir sonraki yağışa kalan süre ve yağış beklentisi)**

* Bir sonraki yağışa kalan süre [min]
* Şu anda yağış (İkili sensör)
* Yağış beklentisi

![Bir konuma ait sensör değerleri](images/tr/entities.png)

</details>

## Pano ve otomasyonlar

Yağış olayı grubunu etkinleştirin. Örneklerde **Home** konumu kullanılır. Varlık kimlikleriniz farklıysa **Ayarlar → Cihazlar ve hizmetler → Varlıklar** bölümünden kontrol edip YAML kodunu düzenleyin.

### Bir sonraki yağış tek satırda

Panoya kart eklerken **Manuel** seçeneğini seçip YAML kodunun tamamını yapıştırın. Kartta örneğin **Şimdi**, **15 min sonra** veya **Yağış beklenmiyor** görüntülenebilir. Yalnızca başlangıç zamanı bilinmiyorsa kart genel tahmini gösterir.

```yaml
type: markdown
title: Yağış
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Şimdi
  {% elif outlook == 'none_expected' %}
    Yağış beklenmiyor
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    {{ states(timer, with_unit=true) }} sonra
  {% elif outlook == 'expected' %}
    Yağış bekleniyor
  {% elif outlook == 'unavailable' %}
    Kullanım dışı
  {% else %}
    Bilinmeyen
  {% endif %}
```

### Yağış bildirimi

Boş bir otomasyon oluşturun, **YAML'de düzenle** seçeneğini seçin ve örneği yapıştırın. **Bir sonraki yağışa kalan süre** sensörünün birimini dakika olarak bırakın. Kalan süre 1–15 dakika aralığına girdiğinde bildirim gelir. Süre doğrudan 12 dakikaya düşerse bildirim 12 der. Geri sayım bu aralıkta bildirimi tekrarlamaz.

```yaml
alias: DWD Rain Radar – Yağış bildirimi
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Yağış bekleniyor
      message: >-
        Yaklaşık {{ trigger.to_state.state | int }} dakika sonra yağış bekleniyor.
```

Telefona bildirim için `persistent_notification.create` yerine Companion uygulamanızın bildirim eylemini, örneğin `notify.mobile_app_my_phone` kullanın. [Mobil bildirimler](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Pencere kontaklarınız varsa `message` alanını aşağıdaki blokla değiştirin. `message` ile `title` aynı girinti düzeyinde olmalıdır. Kendi sensör kimliklerinizi girin. Tüm pencereler kapalıysa yalnızca tahmin görünür.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Yaklaşık {{ trigger.to_state.state | int }} dakika sonra yağış bekleniyor.
  {% if windows %}Açık pencereler: {{ windows | join(', ') }}.{% endif %}
```

Sulamadan önce **Son 24 saatteki yağış** değerine bakın. Örneğin en az 24 mm yağış düştüyse süreyi kısaltın. Sulama sistemi Home Assistant tarafından kontrol edilebiliyorsa **Şu anda yağış** sensörünü kullanan bir otomasyon, yağış başlayınca sulamayı duraklatabilir. Bildirime **Önümüzdeki 1 saatte beklenen yağış** değerini ekleyerek beklenen miktarı mm cinsinden belirtebilirsiniz.

## Güncelleme ve sorun giderme

Sensörler 30 saniyede bir değerlendirilir. DWD genellikle RV, RS ve HymecNG verilerini beş, RW verilerini on dakikada bir yayımlar. Entegrasyon yayın gecikmesini hesaba katar. Yalnızca en az bir konumun ihtiyaç duyduğu ürünler indirilir. Yağış türü için RV de kullanılır. Eksik RW saatleri yalnızca bir konumda kayan toplamlar kullanılıyorsa tamamlanır.

### Veriler eksikse

* **Kurulum başarısız.** Radar kapsamını ve `opendata.dwd.de` adresine erişimi kontrol edin. Home Assistant başlatılırken güncel yerel verileri kullanabilir. Seçilen grupların hiçbirinde kullanılabilir veri yoksa otomatik olarak yeniden dener. Konumu yeniden eklemeniz gerekmez.
* **Sensör grubu eksik veya kullanılamıyor.** Konum seçeneklerine bakın. RW için 39, RS, RV ve HymecNG için 13 dakikadan eski veriler geçersizdir. İlgili sensörler kullanılamaz duruma geçer.
* **24 veya 48 saatlik toplam bilinmiyor.** Eksik saatler arka planda indirilir. Yağış olmasa bile toplam, ancak dönemin her saati için veri bulunduğunda gösterilir. Eksik veri 0 mm sayılmaz. Deneyimlerimize göre özellikle DWD radar kapsama alanının sınırlarında zaman zaman veri eksiklikleri görülebilir.

### Yağış türü ile şiddeti uyuşmuyorsa

* HymecNG **Yağış yok** bildirirken güncel RV verileri içinde bulunulan beş dakikalık aralık için örneğin 0,02 mm/h yağış öngörüyorsa **Sınıflandırılmamış** görünebilir. Yalnızca şiddete bakarak yağış türü belirlenemez.
* Sinyal HymecNG algılama eşiğinin altındaysa **Belirlenemiyor** ifadesi gösterilir. Güncel RV verilerine göre içinde bulunulan zaman aralığında yağış yoksa bunun yerine **Yağış türü yok** ifadesi gösterilir.

### Tanılama ve yerel arşiv

Veri yaşını ve hataları görmek için entegrasyonun tanılama verilerini indirin. Konum adı ve koordinatları bu verilere eklenmez. Paylaşmadan önce tanılama dosyasının tamamını gözden geçirin. Bir çakışmayı gidermeden önce ilgili dosyaları arşiv dizinlerinin dışında yedekleyin.

**Arşiv çakışması.** Etkilenen yollar ve taşıma talimatları için **Ayarlar → Sistem → Onarımlar** bölümünü açın.

Konumu entegrasyon kaydının menüsünden kaldırın. Son konumu kaldırdıktan sonra Home Assistant yapılandırma dizinindeki `.cache/dwd_rainradar` klasörünü ve içindeki radar verilerini silebilirsiniz.

## Kaynak ve lisans

Veri kaynağı Deutscher Wetterdienst (DWD). Proje Hoffmann77’nin **DWD Precipitation** çalışmasından türetilmiştir. Turavien, türetilen dosyalarda ve bu README’de 2026’dan bu yana kapsamlı değişiklikler yapmıştır. Proje Apache 2.0 lisansıyla dağıtılır. Eski wradlib bileşenlerinin MIT lisans bildirimi korunmuştur. [Özgün proje](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [wradlib lisans bildirimi](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Sorun bildirin veya iyileştirme önerin](https://github.com/Turavien/dwd_rainradar/issues) · [Güvenlik açığını gizli olarak bildirin](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Güvenlik politikası](SECURITY.md) · [Test verileri ve performans ölçümleri](tests/fixtures/dwd/README.md)
