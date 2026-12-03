+++
title = "Infraestrutura dutoviária"
description = "Inventário e avaliação preliminar de gasodutos, carbodutos, instalações e terminais."
kicker = "MÓDULO 02 · FOCO INICIAL"
lead = "Investigar a infraestrutura existente e avaliar, sem presumir compatibilidade, oportunidades de novos dutos ou requalificação."
status = "PRIORIDADE DE PESQUISA · EPE E ANP"
+++

## Por que começar pelos dutos

O transporte dutoviário é o primeiro foco dos cenários de CO₂. A investigação deve distinguir infraestrutura existente, projetos planejados, dutos dedicados a CO₂ e ativos cuja eventual conversão precisaria de avaliação específica.

A existência de um gasoduto ou o conhecimento de seu diâmetro e pressão máxima de operação não demonstram, isoladamente, que ele seja apto ao transporte de CO₂. Materiais, espessura, soldas, integridade, histórico operacional, contaminantes, condições termodinâmicas e requisitos de requalificação precisam ser avaliados.

## Fontes prioritárias

### EPE — WEBMAP

A camada de gasodutos de transporte no serviço ArcGIS REST da EPE é uma candidata prioritária para reprodução dos testes. Entre os atributos identificados na investigação inicial estão diâmetro, extensão, municípios de origem e destino, pressão máxima de operação e transportadora. Cada campo e sua semântica devem ser conferidos no endpoint e nos metadados vigentes.

- [WEBMAP EPE](https://gisepeprd2.epe.gov.br/webmapepe/)
- [Camada ArcGIS REST — Gasodutos de transporte](https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/55)

### ANP — GeoMaps

O GeoMaps da ANP é outra fonte prioritária para identificar campos, dutos, instalações e informações da cadeia de petróleo e gás. O portal deve ser decomposto em serviços e camadas específicas; não deve ser tratado como uma API única.

- [GeoMaps ANP](https://geomaps.anp.gov.br/)

## Ficha técnica de cada ativo ou camada

| Dimensão | Campos a investigar |
|---|---|
| Identificação | ID, nome, operador, situação e fonte |
| Geometria | Linha, ponto, polígono, CRS e qualidade posicional |
| Capacidade | Diâmetro, extensão, pressão e capacidade, quando disponíveis |
| Operação | Produto/fluido, origem, destino, status e datas de referência |
| Integridade | Material, espessura, idade, inspeções e histórico, quando públicos |
| Reutilização | Dados necessários para avaliar conversão e lacunas de informação |
| Governança | Licença, restrições de uso, atualização e citação |

## Entregáveis previstos

1. Inventário de camadas dutoviárias com endpoints reproduzíveis.
2. Amostra GeoJSON documentada, sem substituir a fonte original.
3. Dicionário de atributos e avaliação de completude.
4. Matriz de lacunas para avaliar compatibilidade com CO₂.
5. Lista de informações que exigem consulta a operadores ou fontes não públicas.

**Critério de cautela:** dados geográficos públicos servem para triagem e planejamento preliminar; não substituem dados de engenharia, integridade ou autorização dos operadores.

<!-- GEOINFRA PHASE 3: FIRST EPE INTEGRATION RESULT -->

## Primeira integração exploratória — EPE, camada 55

Em 03/12/2026, a consulta exploratória local e a visualização no portal foram concluídas para a camada de gasodutos de transporte do WEBMAP EPE.

| Evidência | Resultado observado |
|---|---|
| Serviço | ArcGIS REST — MapServer, camada 55 |
| Total informado/retornado na consulta local | 129 feições |
| Amostra independente baixada | 25 feições GeoJSON |
| Geometria declarada pelo serviço | Polyline |
| CRS declarado | EPSG:4674 — SIRGAS 2000 |
| Visualização web | Linhas exibidas no explorador GeoINFRA |
| Interação | Zoom, arraste e consulta visual disponíveis |

Este resultado comprova a integração cartográfica exploratória, não a homologação técnica da base para dimensionamento. A camada descreve gasodutos de transporte de gás natural; não demonstra compatibilidade, integridade, capacidade disponível ou aptidão para CO₂.

### Lacunas para completar a ficha do ativo

- Confirmar a data de referência, periodicidade e histórico de atualização da camada.
- Conferir significado, unidade, nulidade e consistência dos atributos.
- Avaliar completude geométrica, continuidade, duplicidade e topologia.
- Confirmar condições de uso, atribuição e eventual redistribuição de amostras.
- Identificar quais atributos de engenharia não estão disponíveis publicamente e precisarão de outras fontes.
