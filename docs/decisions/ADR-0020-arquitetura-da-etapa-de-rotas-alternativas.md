# ADR-0020 — Arquitetura da etapa de rotas alternativas

Data: 15/12/2026. Situação: proposto; não implementado. Não inicia a etapa multimodal e
não aprova rota, capacidade, custo nem viabilidade.

## Contexto

A matriz do SP-2.5 mostra que três parâmetros bloqueiam a etapa 2: coordenadas dos 11
produtores, situação fundiária e situação ambiental e legal dos corredores. O objetivo
do estudo não é uma rota única, e sim alternativas sob parâmetros e cenários diferentes,
com troncos e ramais compartilhados.

## Decisão

1. Descrever a etapa 2 em `docs/architecture/alternative-routes-stage.md`: componentes
   genéricos no motor comum (cenário, grafo de corredores por cenário, métodos de
   geração nomeados, catálogo de rotas, comparador, relatório), com configuração por
   piloto.
2. Manter as regras do SP-2: não unir as árvores registradas, não inferir conectividade
   por proximidade, ciclos só dentro de um cenário, um snapshot de parâmetros por grafo,
   execuções imutáveis com hash.
3. Permitir geração e comparação exploratórias antes dos parâmetros P1, com rótulo
   "exploratório, não é rota". Proibir ranking ou status de preferida enquanto 008, 018 e
   019 estiverem ausentes.
4. O catálogo traz o campo `mode` fixado em `pipeline`, para a etapa multimodal poder
   acrescentar modos sem refazer o registro. Nenhuma rede multimodal é implementada.

## Consequências

- Passos 2.0 a 2.4 têm critérios de saída e portões de parâmetros explícitos.
- Decisões abertas ficam com o responsável: código genérico ou scripts do piloto,
  conjuntos de cenários e início antes dos parâmetros P1.
