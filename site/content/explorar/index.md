+++
title = "Explorar infraestrutura"
description = "Mapa interativo de infraestrutura logística com EPE, ANP e fontes multimodais DNIT/ANTAQ."
kicker = "AMBIENTE CARTOGRÁFICO"
lead = "Explore fontes geoespaciais de infraestrutura logística e acompanhe a incorporação gradual de dados multimodais."
status = "MAPA INTERATIVO · DUTOVIÁRIO E MULTIMODAL"
mapPage = true
+++

{{< mapa >}}

## Primeira camada integrada: gasodutos de transporte da EPE

O explorador consulta a camada 55 do serviço WEBMAP EPE. A camada representa gasodutos de transporte de gás natural e disponibiliza atributos como categoria, diâmetro, extensão, municípios de origem e destino, pressão máxima de operação e transportadora.

A navegação permite mover o mapa arrastando, aproximar e afastar com o scroll do mouse, filtrar as categorias publicadas e abrir a ficha de atributos de cada feição.

> **Limite de interpretação:** a presença de um gasoduto no mapa não demonstra aptidão para transportar CO₂. A geometria e os atributos públicos servem para triagem geoespacial; avaliação de conversão exige dados de engenharia, integridade, materiais, operação e autorização.

A camada é mantida pela EPE. O explorador consulta o serviço de origem; disponibilidade, atualidade e condições de reutilização dependem do mantenedor. Consulte a [ficha técnica da camada]({{< relref "../dados-geoespaciais/index.md" >}}) e o [endpoint ArcGIS REST](https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/55).
