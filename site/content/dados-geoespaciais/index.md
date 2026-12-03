+++
title = "Catálogo de dados geoespaciais"
description = "Inventário de fontes públicas, serviços geográficos, atributos, formatos, cobertura e condições de uso."
kicker = "MÓDULO 04 · CATÁLOGO"
lead = "Um registro rastreável das fontes que podem alimentar a análise de infraestrutura e a modelagem logística."
status = "3 FONTES CANDIDATAS REGISTRADAS"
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