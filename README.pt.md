# DWD Rain Radar para Home Assistant

[🇬🇧](README.md "English") [🇩🇪](README.de.md "Deutsch") [🇸🇦](README.ar.md "العربية") [🇧🇬](README.bg.md "Български") [🇨🇿](README.cs.md "Čeština") [🇩🇰](README.da.md "Dansk") [🇬🇷](README.el.md "Ελληνικά") [<img src="images/esperanto.svg" width="21" height="14" alt="Esperanto">](README.eo.md "Esperanto") [🇪🇸](README.es.md "Español") [🇫🇷](README.fr.md "Français") [🇭🇷](README.hr.md "Hrvatski") [🇭🇺](README.hu.md "Magyar") [🇮🇹](README.it.md "Italiano") [🇳🇴](README.nb.md "Norsk bokmål") [🇳🇱](README.nl.md "Nederlands") [🇵🇱](README.pl.md "Polski") [🇵🇹](README.pt.md "Português (Portugal)") [🇷🇴](README.ro.md "Română") [🇷🇺](README.ru.md "Русский") [🇸🇪](README.sv.md "Svenska") [🇹🇷](README.tr.md "Türkçe") [🇺🇦](README.uk.md "Українська")

[![HACS](https://img.shields.io/badge/HACS-Default-41BDF5.svg)](https://github.com/hacs/default)
[![Versão mais recente](https://img.shields.io/github/v/release/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/releases/latest)
[![Último commit](https://img.shields.io/github/last-commit/Turavien/dwd_rainradar)](https://github.com/Turavien/dwd_rainradar/commits/main/)
[![Home Assistant ≥ 2024.12.0](https://img.shields.io/badge/Home%20Assistant-2024.12.0%2B-18BCF2?logo=homeassistant&logoColor=white)](hacs.json)
[![Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)
[![Testes](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Turavien/dwd_rainradar/actions/workflows/tests.yml)

<!-- ha-marketplace:exclude-start -->
[![Abrir no HACS ou Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Turavien&repository=dwd_rainradar&category=integration)
<!-- ha-marketplace:exclude-end -->
[![Configurar no Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=dwd_rainradar)

Quando chegará a precipitação à sua localização e qual foi a quantidade de precipitação nas últimas 24 horas? O DWD Rain Radar responde a ambas as perguntas no Home Assistant. Esta integração independente usa dados abertos do radar do Deutscher Wetterdienst (DWD), o serviço meteorológico nacional alemão. Cada localização corresponde a uma célula de cerca de 1 × 1 km. [DWD Open Data](https://opendata.dwd.de/weather/radar/)

## Aplicações habituais

Utilize os sensores para avisos de precipitação e notificações sobre janelas abertas, controlo de janelas de telhado e toldos, rega do jardim em função do tempo, planeamento de corta-relvas robóticos, notificações de queda de neve ou chuva congelante em curso, painéis meteorológicos e monitorização de várias localizações.

As previsões por radar podem conter incertezas e lacunas nos dados. O tipo de precipitação descreve a situação atual, não o tipo de precipitação futuro. Utilize também sensores locais e mecanismos de proteção quando a segurança ou a prevenção de danos forem importantes.

[Exemplos de utilização e configurações YAML (em inglês)](https://github.com/Turavien/dwd_rainradar/blob/main/docs/examples/README.md)

## Instalação e configuração

É necessário o Home Assistant **2024.12.0** ou posterior e uma localização abrangida pelos radares do DWD. Para obter dados atualizados, é preciso aceder ao DWD pela Internet.

1. Procure **DWD Rain Radar** em **Configuração → Marketplace** a partir do Home Assistant 2026.11 ou no **HACS** nas versões anteriores. Transfira a integração.
2. Reinicie o Home Assistant. Abra **Configuração → Dispositivos & serviços → Adicionar integração** e procure **DWD Rain Radar**.
3. Dê um nome à localização e selecione-a no mapa ou introduza as coordenadas. Se a ligação ao DWD falhar, selecione **Continuar a configuração sem ligação**.
4. Escolha os grupos de sensores pretendidos. Os seis grupos de sensores estão selecionados por predefinição.

Para alterar os grupos de sensores, selecione **Configurar** (⚙) junto da localização. O Home Assistant remove as entidades dos grupos desmarcados. Para alterar o nome ou as coordenadas, escolha **Reconfigurar** no menu.

<details>
<summary>Seleção de grupos de sensores</summary>

![Seleção de grupos de sensores](images/pt/options.png)

</details>

## O que indicam os sensores?

| Produto DWD | Leitura para a localização |
| --- | --- |
| RADOLAN RW | Precipitação acumulada medida em mm na última hora disponível e em períodos até 48 h. Todos terminam no instante da medição mais recente. |
| RADVOR RS | Precipitação acumulada prevista em mm na primeira hora ou nas primeiras duas horas a partir da análise. Parte da primeira hora já decorreu quando a previsão é publicada. |
| RADVOR RV | Intensidade prevista em mm/h no intervalo atual de cinco minutos e daqui a 5, 10 e 15 min. O máximo e a previsão abrangem o período restante, até duas horas após a análise. |
| HymecNG | Análise do tipo de precipitação junto ao solo, por exemplo chuvisco, neve ou granizo. O tipo apresentado pode também depender da previsão RV atual. |

**Tempo até à próxima precipitação** indica os minutos até ao primeiro intervalo com precipitação e apresenta 0 durante a precipitação. **Previsão de precipitação** indica se há precipitação em curso ou prevista para mais tarde, mesmo que a hora exata de início seja desconhecida. O estado **Não se prevê precipitação** exige dados contínuos sem precipitação até ao fim da previsão.

<details>
<summary>As 20 entidades por grupo de sensores</summary>

**Precipitação acumulada na última hora**

* Precipitação acumulada na última hora [mm]

**Acumulados em períodos móveis (últimas 2–48 h)**

* Precipitação acumulada nas últimas 2 h [mm]
* Precipitação acumulada nas últimas 3 h [mm]
* Precipitação acumulada nas últimas 6 h [mm]
* Precipitação acumulada nas últimas 9 h [mm]
* Precipitação acumulada nas últimas 12 h [mm]
* Precipitação acumulada nas últimas 24 h [mm]
* Precipitação acumulada nas últimas 36 h [mm]
* Precipitação acumulada nas últimas 48 h [mm]

**Acumulados previstos (próxima hora e próximas 2 h)**

* Precipitação prevista na próxima hora [mm]
* Precipitação prevista nas próximas 2 h [mm]

**Intensidade (atual, daqui a 5, 10 e 15 min, máxima nas próximas 2 h)**

* Intensidade atual [mm/h]
* Intensidade daqui a 5 min [mm/h]
* Intensidade daqui a 10 min [mm/h]
* Intensidade daqui a 15 min [mm/h]
* Intensidade máxima nas próximas 2 h [mm/h]

**Tipo de precipitação atual (por exemplo, chuva, neve ou granizo)**

* Tipo de precipitação atual

**Episódios de precipitação (em curso, tempo até à próxima precipitação e previsão)**

* Tempo até à próxima precipitação [min]
* Precipitação em curso (Sensor binário)
* Previsão de precipitação

![Valores dos sensores de uma localização](images/pt/entities.png)

</details>

## Painel e automatizações

Ative o grupo de episódios de precipitação. Os exemplos usam a localização **Home**. Se os identificadores forem diferentes, consulte-os em **Configuração → Dispositivos & serviços → Entidades** e ajuste o YAML.

### Próxima precipitação numa linha

No painel, adicione um cartão do tipo **Manual** e cole o YAML completo. O cartão pode apresentar **Agora**, **Daqui a 15 min** ou **Não se prevê precipitação**. Se apenas a hora de início for desconhecida, o cartão apresenta a previsão.

```yaml
type: markdown
title: Precipitação
content: |-
  {% set outlook = states('sensor.home_outlook') %}
  {% set timer = 'sensor.home_next_precipitation_in' %}
  {% if outlook == 'active' %}
    Agora
  {% elif outlook == 'none_expected' %}
    Não se prevê precipitação
  {% elif outlook == 'expected' and is_number(states(timer)) %}
    Daqui a {{ states(timer, with_unit=true) }}
  {% elif outlook == 'expected' %}
    Prevê-se precipitação
  {% elif outlook == 'unavailable' %}
    Indisponível
  {% else %}
    Desconhecido
  {% endif %}
```

### Aviso de precipitação

Crie uma automatização vazia e cole o exemplo através de **Editar em YAML**. Mantenha os minutos como unidade do sensor **Tempo até à próxima precipitação**. O aviso surge quando a previsão entra no intervalo de 1 a 15 minutos. Se passar diretamente para 12 minutos, o aviso indica 12. A contagem decrescente não repete o aviso dentro do intervalo.

```yaml
alias: DWD Rain Radar – Aviso de precipitação
triggers:
  - trigger: template
    value_template: >-
      {% set minutes = states('sensor.home_next_precipitation_in') | float(0) %}
      {{ 0 < minutes <= 15 }}
actions:
  - action: persistent_notification.create
    data:
      title: Prevê-se precipitação
      message: >-
        Prevê-se precipitação dentro de cerca de {{ trigger.to_state.state | int }} min.
```

Para receber uma notificação no telemóvel, substitua `persistent_notification.create` pela ação da sua aplicação Companion, por exemplo `notify.mobile_app_my_phone`. [Notificações móveis](https://companion.home-assistant.io/docs/notifications/notifications-basic/)

Se tiver sensores de abertura nas janelas, substitua `message` pelo bloco seguinte, alinhado com `title`, e introduza os identificadores dos sensores. Com todas as janelas fechadas, o aviso contém apenas a previsão.

```yaml
message: >-
  {% set windows = expand('binary_sensor.kitchen_window', 'binary_sensor.office_window')
     | selectattr('state', 'eq', 'on') | map(attribute='name') | sort %}
  Prevê-se precipitação dentro de cerca de {{ trigger.to_state.state | int }} min.
  {% if windows %}Janelas abertas: {{ windows | join(', ') }}.{% endif %}
```

Antes de regar, consulte **Precipitação acumulada nas últimas 24 h**. Por exemplo, reduza a duração do ciclo se tiverem caído pelo menos 24 mm. Se o Home Assistant puder comandar o sistema de rega, uma automatização acionada por **Precipitação em curso** pode suspender a rega quando começar a precipitação. Inclua **Precipitação prevista na próxima hora** no aviso para indicar a quantidade prevista em mm.

## Atualização e resolução de problemas

Os sensores são avaliados a cada 30 segundos. O DWD publica normalmente RV, RS e HymecNG a cada cinco minutos e RW a cada dez. A integração tem em conta o atraso da publicação. Só são transferidos os produtos necessários para pelo menos uma localização. O tipo de precipitação também usa RV. Só se recuperam as horas em falta de RW se alguma localização usar acumulados móveis.

### Quando faltam dados

* **Falha na configuração.** Verifique a cobertura do radar e o acesso a `opendata.dwd.de`. Ao iniciar, o Home Assistant pode usar dados locais recentes. Se nenhum dos grupos selecionados tiver dados utilizáveis, volta a tentar automaticamente. Não precisa de recriar a localização.
* **Grupo ausente ou indisponível.** Verifique as opções. Os dados com mais de 39 min para RW ou 13 min para RS, RV e HymecNG perdem a validade e os sensores afetados ficam indisponíveis.
* **Acumulado de 24 ou 48 h desconhecido.** As horas em falta são transferidas em segundo plano. O total só é apresentado quando há dados para todas as horas, mesmo com tempo seco. Uma lacuna não equivale a 0 mm. Por experiência, podem ocorrer falhas ocasionais sobretudo nos limites da cobertura do radar do DWD.

### Quando o tipo e a intensidade divergem

* Pode aparecer **Não classificado** se o HymecNG indicar **Sem precipitação** mas os dados recentes de RV previrem precipitação no intervalo atual de cinco minutos, por exemplo 0,02 mm/h. A intensidade por si só não permite determinar o tipo.
* Quando o sinal está abaixo do limiar de deteção do HymecNG, o sensor apresenta **Não é possível determinar**. Se os dados recentes de RV indicarem que não há precipitação no intervalo atual, o sensor apresenta **Nenhum tipo de precipitação** em alternativa.

### Diagnóstico e arquivo local

Transfira o diagnóstico da integração para consultar a idade dos dados e os erros. O nome e as coordenadas são omitidos. Reveja todo o ficheiro de diagnóstico antes de o publicar. Antes de resolver um conflito, guarde uma cópia dos ficheiros afetados fora das pastas do arquivo.

**Conflito entre diretórios de dados de radar.** Abra **Configuração → Sistema → Correções** para consultar os caminhos afetados e as instruções de migração.

Remova a localização no menu da entrada da integração. Após remover a última, pode apagar o diretório de dados de radar `.cache/dwd_rainradar` do diretório de configuração do Home Assistant.

## Créditos e licença

Dados do Deutscher Wetterdienst (DWD). O projeto deriva de **DWD Precipitation**, de Hoffmann77. Desde 2026, Turavien alterou substancialmente os ficheiros derivados e este README. O projeto é distribuído sob a licença Apache 2.0 e mantém o aviso MIT dos antigos componentes wradlib. [Projeto original](https://github.com/Hoffmann77/ha-dwd-precipitation) · [Apache 2.0](LICENSE) · [Aviso wradlib](custom_components/dwd_rainradar/radar/LICENSE.txt)

[Comunicar um problema ou sugerir uma melhoria](https://github.com/Turavien/dwd_rainradar/issues) · [Comunicar uma vulnerabilidade em privado](https://github.com/Turavien/dwd_rainradar/security/advisories/new) · [Política de segurança](SECURITY.md) · [Dados de teste e desempenho](tests/fixtures/dwd/README.md)
