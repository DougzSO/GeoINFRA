# ADR-0003 — Contratos de domínio e rascunhos de cenários

- **Status:** Aceito para a fundação do MVP
- **Data:** 2026-12-03

## Contexto

O projeto precisa organizar entradas técnicas, redes, cenários e parâmetros com proveniência antes de implementar simulação física e econômica. Os valores e critérios científicos ainda dependem de pesquisa e alinhamento com a equipe.

## Decisão

1. Criar contratos estruturais para cenários, nós, arestas e parâmetros.
2. Permitir cenários incompletos em estado `draft`.
3. Exigir dados mínimos e evidências para `ready_for_evaluation`.
4. Implementar Dijkstra genérico apenas como utilitário sobre pesos homogêneos e arestas explicitamente conectadas.
5. Não inferir conexões a partir de proximidade geométrica.
6. Criar construtor estático que exporta JSON de rascunho; ele não calcula resultados.
7. Não adicionar framework backend, banco espacial ou dependências extras nesta etapa.

## Consequências

A equipe pode estruturar cenários e registrar lacunas sem antecipar valores. A futura simulação deverá adicionar módulos especializados, validações técnicas e testes de domínio com base em métodos aprovados.
