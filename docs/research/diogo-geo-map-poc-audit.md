# Auditoria preliminar — Geo Lab (Diogo Leite)

**Consulta:** 2026-12-03  
**Protótipo:** https://diogoleite87.github.io/geo-map-poc/#/overview  
**Repositório consultado:** https://github.com/diogoleite87/geo-map-poc  
**Catálogo consultado:** `public/data/catalog.json` (gerado em 2026-11-30)

## Objetivo desta auditoria

Identificar camadas e padrões técnicos que possam orientar o GeoINFRA. Esta
inspeção não equivale à validação independente das bases originais, nem autoriza
a cópia do código ou dos arquivos preparados no protótipo.

## Arquitetura e padrões úteis

O README descreve uma aplicação estática, publicada no GitHub Pages e sem
backend. Os dados preparados são organizados em um `catalog.json`, com campos
como categoria, quantidade de feições, vértices, extensão, geometria, CRS,
atributos e tamanho dos arquivos. Os vetores são distribuídos em GeoJSON
comprimido por gzip, com cópias simplificadas (`lite`) para algumas camadas
maiores. O navegador descomprime os arquivos com `DecompressionStream`.

O protótipo também permite comparar Leaflet, MapLibre GL JS, OpenLayers e
deck.gl. Para o GeoINFRA, os padrões mais úteis são:

- catálogo de camadas separado dos dados;
- metadados e estatísticas por camada;
- carregamento sob demanda;
- versões simplificadas para visualização, mantendo a fonte completa separada;
- registro de geometria, CRS, atributos, extensão e tamanho antes de exibir uma camada.

O GeoINFRA já utiliza Leaflet. Não há motivo imediato para trocar a biblioteca;
a escolha deve ser reavaliada somente se volume, desempenho ou recursos GIS
exigirem outra tecnologia.

## Camadas relevantes observadas no catálogo público

Os números abaixo são os valores publicados no `catalog.json` consultado em
30/11/2026. São estatísticas do protótipo, não uma nova contagem independente
feita pelo GeoINFRA.

| Camada | Feições | Geometria | Possível utilidade |
|---|---:|---|---|
| Gasodutos de transporte | 108 | Linha | Corredores dutoviários e conexões |
| Gasodutos de escoamento | 33 | Linha | Conexões entre poços, campos e processamento |
| Campos de produção | 427 | Polígono | Contexto espacial de ativos de E&P |
| Centrais petroquímicas | 4 | Ponto | Instalações industriais candidatas à triagem |
| Polos de processamento de gás natural | 36 | Ponto | Instalações de processamento |
| Refinarias | 17 | Ponto | Instalações industriais candidatas à triagem |
| Terminais de GNL | 7 | Ponto | Infraestrutura de gás e terminais |
| Usinas de biodiesel | 59 | Ponto | Ativos de biocombustíveis |
| Usinas de biometano | 21 | Ponto | Ativos de biocombustíveis/gás renovável |
| Usinas de etanol | 374 | Ponto | Ativos industriais potencialmente relevantes |

O catálogo informa EPSG:4674 para as camadas acima. A referência deve ser
confirmada nos arquivos originais antes de qualquer transformação ou análise.

## Lacunas observadas

Na busca textual do `catalog.json` consultado, não encontrei camadas identificadas
como poços, rodovias, ferrovias ou portos. Isso não prova que o protótipo ou
outras fontes do pesquisador não tenham esses dados; significa apenas que não
aparecem com esses nomes no catálogo público inspecionado.

Para poços, o GeoINFRA deve partir da fonte oficial da ANP. Para rodovias,
ferrovias, hidrovias e portos, devemos continuar a descoberta nas instituições
responsáveis e validar os serviços diretamente.

## Procedência, licenças e colaboração

Antes de copiar dados preparados, scripts ou componentes do Geo Lab, solicitar
a Diogo:

1. instituição e URL de origem de cada shapefile;
2. data de obtenção e data de referência de cada camada;
3. processo de reprojeção, limpeza, simplificação e derivação;
4. licença/condições de uso das bases e autorização para redistribuição;
5. disponibilidade de um inventário de serviços originais e campos;
6. existência de camadas de poços, rodovias, ferrovias, portos ou terminais que
   não estejam no catálogo público consultado.

Até essa confirmação, o GeoINFRA usa o Geo Lab como referência metodológica e
inventário preliminar, não como fonte primária validada.

## Decisão recomendada

Manter um catálogo independente no GeoINFRA, com uma ficha por camada e
rastreabilidade até a instituição mantenedora. Reutilizar a estrutura de
metadados e as ideias de carregamento sob demanda; preferir baixar/consultar os
arquivos oficiais originais para manter reprodutibilidade e clareza de licença.
