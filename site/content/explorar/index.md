+++
title = "Mapa e dados"
description = "Mapa interativo de infraestrutura logística com EPE, ANP e fontes multimodais DNIT/ANTAQ."
kicker = "AMBIENTE CARTOGRÁFICO"
lead = "Explore fontes geoespaciais de infraestrutura logística e acompanhe a incorporação gradual de dados multimodais."
status = "MAPA INTERATIVO · DUTOVIÁRIO E MULTIMODAL"
mapPage = true
aliases = ["/dados-geoespaciais/"]
+++

{{< mapa >}}

## Primeira camada integrada: gasodutos de transporte da EPE

O explorador consulta a camada 55 do serviço WEBMAP EPE. A camada representa gasodutos de transporte de gás natural e disponibiliza atributos como categoria, diâmetro, extensão, municípios de origem e destino, pressão máxima de operação e transportadora.

A navegação permite mover o mapa arrastando, aproximar e afastar com o scroll do mouse, filtrar as categorias publicadas e abrir a ficha de atributos de cada feição.

> **Limite de interpretação:** a presença de um gasoduto no mapa não demonstra aptidão para transportar CO₂. A geometria e os atributos públicos servem para triagem geoespacial; avaliação de conversão exige dados de engenharia, integridade, materiais, operação e autorização.

A camada é mantida pela EPE. O explorador consulta o serviço de origem; disponibilidade, atualidade e condições de reutilização dependem do mantenedor. Consulte a [ficha técnica da camada](#fontes-e-camadas-registradas) e o [endpoint ArcGIS REST](https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/55).

## Fontes e camadas registradas

O catálogo YAML do projeto é a referência para os registros abaixo. Cada ficha apresenta publicador, produtor quando conhecido, endpoint, formato e metadados documentados. Campos ausentes permanecem explicitamente como não informados; um portal ou serviço acessível não equivale a uma fonte validada.

{{< catalog >}}

## Plataforma GIS CCUS Brasil (IPR/PUCRS)

As fichas com a sigla **IPR** descrevem camadas publicadas pela Plataforma GIS CCUS Brasil. Os registros das camadas prioritárias foram lidos para verificar estrutura e apoiar a triagem da região-piloto; nenhuma foi integrada ao mapa ou validada quanto ao conteúdo, e os dados não são produção do GeoINFRA. Os termos do portal admitem reprodução para fins não comerciais com a citação abaixo.

PUCRS. Instituto do Petróleo e dos Recursos Naturais. Plataforma GIS CCUS Brasil. Porto Alegre: IPR, 2024.

No piloto do Espírito Santo, essas camadas alimentam um [inventário e uma rede de dutos declarada](https://github.com/DougzSO/GeoINFRA/blob/main/docs/research/pilot-es-network.md). A rede liga apenas instalações cujas extremidades a própria fonte declara; nenhum emissor nem campo candidato tem conexão documentada, e nada indica aptidão para CO₂.

Há também uma [investigação de conectividade e corredores hipotéticos](https://github.com/DougzSO/GeoINFRA/blob/main/docs/research/pilot-es-lote8b.md). Os corredores são alternativas espaciais de triagem, rotuladas como `HYPOTHETICAL`: não estão construídos, autorizados nem em operação, não têm custo e não aparecem no mapa do Explorador. Eles são apresentados na página [Rotas]({{< relref "/_index.md" >}}), com a classificação de triagem e as limitações de cada alternativa.

## Entidades e escopo das contagens

Uma **fonte** identifica uma instituição ou origem; uma **camada/conjunto** identifica um serviço ou dataset; um **ativo** identifica uma feição individual. Os registros desta página não são uma contagem de feições nem de ativos validados. O arquivo `sources.yaml` preserva o catálogo legado e classifica registros de portal/descoberta e registros de camada; o modelo canônico adapta essas entradas sem descartar seus metadados. A amostra de ativo acima usa uma resposta limitada da EPE, não contém geometria e não representa a totalidade da camada.

As pendências de investigação ainda abertas têm um único registro operacional em [pending-source-investigations.md](https://github.com/DougzSO/GeoINFRA/blob/main/docs/data/pending-source-investigations.md).

## Como interpretar os estados

- **Descoberto:** portal, arquivo ou serviço identificado.
- **Inspecionado:** metadados foram examinados; o campo `metadata_status` detalha se isso foi parcial ou completo.
- **Testado:** o estado geral `status` ou `query_status` indica um teste reproduzido, com escopo descrito em `test_evidence`.
- **Acesso:** `access_status` registra a resposta observada (incluindo HTTP 200 ou 403), sem generalizar para operações não testadas.
- **Integração:** `integration_status: visual` significa uso visual no portal, não validação da camada.
- **Conteúdo e operação:** `content_validation_status` e `operational_validation_status` são dimensões independentes; uma amostra inspecionada não valida todos os registros e resposta HTTP não comprova qualidade.
- **Validado:** qualidade, semântica, atualização, proveniência e condições de reutilização foram avaliadas para um uso declarado.
- **Pendente:** faltam evidências relevantes para classificar a fonte ou camada.

Uma fonte pode estar integrada ao mapa sem estar validada para roteamento, dimensionamento ou transporte de CO₂. Da mesma forma, presença geográfica não comprova situação operacional, capacidade disponível ou autorização de uso.

## Leitura técnica e lacunas

As fichas registram instituição, tipo de serviço, formato, geometria, CRS, data da última verificação e notas quando essas informações estão disponíveis. Cobertura detalhada, data de referência, licença, atualização e atributos ainda precisam ser completados ou confirmados em várias camadas. Consulte o endpoint e a página de origem antes de reutilizar ou redistribuir dados.

Serviços oficiais de EPE e ANP são distinguidos de portais que podem agregar ou espelhar dados. Quando a origem original de uma camada não foi identificada, isso está indicado na ficha; o nome do portal, por si só, não prova autoria dos dados.

As seis camadas DNIT/ANTAQ já exibidas no Explorador estão registradas individualmente. As fichas distinguem produtor e publicador quando conhecidos, e deixam explícitos os campos ainda pendentes, como cobertura detalhada, licença e atualização. Sua integração visual não representa validação operacional nem compatibilidade com CO₂.
