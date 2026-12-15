# ADR-0011 — VMBE no lugar das três revisões externas obrigatórias

Data: 14/12/2026. Estado: **ACCEPTED** (aprovado pelo responsável do projeto em
14/12/2026, com a matriz de 35 critérios e a substituição das revisões externas
pela fundamentação metodológica própria do GeoINFRA).

## Contexto

O item 5 do ADR-0009 impedia atribuir custos aos corredores enquanto os pesos de
roteamento não passassem por revisão especializada (`REV-ENV`, `REV-SOC`,
`REV-ENG` em `data/assumptions/route-weight-review.csv`). Não há revisores
designados, e o projeto quer uma fundamentação própria e reproduzível para a
fase preliminar.

## Decisão

1. As três revisões externas deixam de ser requisito da **fase preliminar**.
2. No lugar delas vale a [VMBE](../modeling/vmbe.md): fundamentação por
   critério, registro com hash dos parâmetros e testes de sensibilidade.
3. O item 5 do ADR-0009 passa a tratar as condições de uso dos corredores em
   estimativas TTEA exploratórias.
4. A aprovação de resultados não é validação de engenharia nem licenciamento.
5. `route-weight-review.csv` fica como registro histórico, com as três linhas
   `pending`. Nenhum nome é preenchido.
6. O critério **90%/90%** (90% das rodadas mantendo 90% do traçado a até 1 km) é
   **indicador operacional de alta estabilidade** do projeto, não padrão
   científico. Sobreposição, variação geométrica e comprimento continuam
   reportados como métricas contínuas.

## Consequências

- Desenvolvimento preliminar não fica bloqueado pela falta de revisores.
- Resultados continuam `HYPOTHETICAL`; pesos seguem não calibrados.
- Uma revisão externa posterior continua possível e recomendável antes de
  qualquer uso decisório.
- A matriz aprovada tem 35 itens. A versão 8E separa a RPPN e passa a 36
  ([relatório 8E-2](../research/pilot-es-lote8e2.md)).
- Na 8E nenhum par atinge o indicador de estabilidade; os corredores são
  alternativas exploratórias.
- O LP do Lote 10B continua `[BLOCKED]` pela falta de uma segunda fonte emissora,
  não pelas revisões.

## Alternativas consideradas

- Manter o bloqueio: preserva o controle externo, mas sem prazo para terminar.
- Preencher as revisões internamente: rejeitada, simularia revisão que não houve.

## Nota de revisão (14/12/2026)

A [revisão de fontes](../research/legal-review-2026-12-14.md) completou o
fundamento de cavernas, Mata Atlântica e arqueologia. Pesos, exclusões e
resultados da 8E não mudaram; a leitura atual está na
[matriz do ES](../../data/assumptions/pilot-es/criteria-matrix.csv).
