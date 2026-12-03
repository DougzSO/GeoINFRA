+++
title = "Catálogo de dados geoespaciais"
description = "Inventário de fontes públicas, serviços geográficos, atributos, formatos, cobertura e condições de uso."
kicker = "MÓDULO 04 · CATÁLOGO"
lead = "Um registro rastreável das fontes que podem alimentar a análise de infraestrutura e a modelagem logística."
status = "4 FONTES/CAMADAS CANDIDATAS REGISTRADAS"
+++

## Inventário inicial

Os registros abaixo indicam fontes descobertas, não necessariamente validadas. A ficha técnica de cada camada deve ser completada depois da inspeção do endpoint, da consulta de metadados e da verificação das condições de uso.

{{< catalog >}}

## Critérios de validação

| Dimensão | Perguntas de auditoria |
|---|---|
| Acesso | Endpoint ativo? Exige autenticação? Há limites de requisição? |
| Formato | WMS, WFS, ArcGIS REST, GeoJSON, GPKG, SHP ou outro? |
| Geometria | Ponto, linha, polígono? Há geometrias inválidas ou vazias? |
| Referência espacial | Qual CRS? Há transformação necessária? |
| Atributos | Campos, tipos, unidades, nulos e significado documentado? |
| Cobertura | Nacional, regional ou local? Existem lacunas? |
| Atualidade | Data de publicação, referência e frequência de atualização? |
| Licença | Reuso, redistribuição, atribuição e restrições? |
| Reprodutibilidade | Consulta paginada e parâmetros podem ser repetidos? |

## Padrão de registro

Cada fonte deve ter identificador estável, instituição responsável, título da camada, URL do serviço, URL do portal, formato, operações suportadas, geometria, CRS, cobertura, atributos relevantes, data de verificação, licença, limitações e status de validação.

## Status de maturidade

- **Descoberta:** portal ou serviço identificado.
- **Acessível:** endpoint consultado com sucesso.
- **Inspecionada:** metadados, campos, geometria e CRS examinados.
- **Validada para uso:** adequação ao caso de uso e condições de reutilização avaliadas.
- **Integrada:** ingestão reproduzível e documentada no projeto.

A mudança de status deve ter evidência registrada. O catálogo e a página pública não devem afirmar que uma fonte foi validada apenas porque o portal abre no navegador.

<!-- GEOINFRA PHASE 3: SOURCE AUDIT STATUS -->

## Estado da auditoria das fontes

| Fonte | Evidência existente | Estado atual | Próxima ação |
|---|---|---|---|
| EPE — gasodutos de transporte | Metadados consultados; 129 feições observadas na consulta/visualização exploratória; amostra local de 25 feições | Integrada ao mapa para exploração | Completar auditoria de qualidade, atualização, semântica e reutilização |
| ANP — GeoMapsANP | Portal identificado; testes iniciais da equipe mencionados no escopo | Candidata, não homologada | Obter endpoint/camada exata usada por Diogo e reproduzir o teste |
| INFRA S.A. — Geoportal | Diretório ArcGIS REST identificado com serviços multimodais | Candidata, não homologada | Auditar serviço e camada individual, produtor original e data de referência |
| DNIT, ANTT e ANTAQ | Instituições e conjuntos de dados prioritários identificados | Pesquisa pendente por camada | Registrar endpoint/download, cobertura, CRS, atributos e termos de uso |

## Critério de classificação

- **Identificada:** portal, arquivo ou serviço foi localizado.
- **Metadados consultados:** propriedades declaradas pelo publicador foram examinadas.
- **Acesso testado:** uma requisição reproduzível retornou resposta válida.
- **Integrada ao mapa:** geometrias foram representadas na aplicação.
- **Auditada:** qualidade, semântica, atualização, proveniência e condições de uso foram avaliadas.
- **Apta ao modelo:** atributos e qualidade atendem aos requisitos de um uso específico, após aprovação técnica.

Esses estados não são equivalentes. Uma camada pode estar integrada ao mapa e ainda não estar apta ao cálculo de rotas ou ao dimensionamento de infraestrutura.

<!-- GEOINFRA-POC-INVENTORY -->
## Ativos energéticos identificados em inventário complementar

Uma inspeção preliminar do catálogo público do [Geo Lab de Diogo Leite](https://diogoleite87.github.io/geo-map-poc/#/overview), gerado em 30/11/2026, identificou camadas de campos de produção, gasodutos de transporte e escoamento, refinarias, polos de processamento de gás, centrais petroquímicas e plantas de biocombustíveis.

Essas camadas são **candidatas para investigação**, não fontes primárias já validadas pelo GeoINFRA. Procedência, atualização, atributos, CRS e condições de reutilização precisam ser confirmados com o mantenedor e com a instituição de origem antes de copiar ou publicar os dados.

A ANP também publica o [Shapefile de Poços](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/dados-georreferenciados-das-bacias-sedimentares-brasileiras), com acesso WFS documentado. A camada foi registrada no catálogo; a inspeção do arquivo e a validação dos campos estão pendentes.
