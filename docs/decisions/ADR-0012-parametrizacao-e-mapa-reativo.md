# ADR-0012 — Parametrização e mapa reativo

Data: 14/12/2026. Estado: **ACCEPTED** (decisão arquitetural aprovada pelo
responsável do projeto em 14/12/2026).

## Contexto

Foi reportada a necessidade de o GeoINFRA ser o mais parametrizável possível: o
usuário altera parâmetros na interface e o mapa e os resultados são
regenerados. Hoje a aba Modelar só filtra resultados pré-calculados. O projeto
pede portal estático "a menos que um requisito documentado justifique um
backend".

## Decisão

1. A parametrização é requisito funcional e metodológico
   ([especificação](../architecture/parametrizacao.md)).
2. O motor continua único, em Python.
3. A arquitetura prevista para executar os modelos é um serviço **local**: a
   interface envia parâmetros e recebe uma execução imutável, identificada.
4. O portal público continua estático, só com execuções autorizadas para
   publicação.
5. Parâmetros têm cinco categorias: editável, avançado, fixo ou protegido, dado
   externo e derivado.
6. Implementação incremental (P0 a P7), começando pelo esquema único de
   parâmetros, sem mudar a interface.

## Escopo autorizado em 14/12/2026

Somente o **P0**. P1 a P7 continuam futuros e **não implementados**. Aceitar este
ADR não autoriza serviço local, APIs, backend remoto, autenticação nem interface
dinâmica.

Em 14/12/2026, depois de revisar o P0, o responsável autorizou **somente o P1**
(execução imutável). P2 a P7 seguem não autorizados. O portal não mudou com o P1.

## Alternativas

- **Catálogo pré-calculado maior:** simples e estático, mas cobre poucas
  combinações e não atende ao requisito.
- **Cálculo no navegador:** responde rápido (cerca de 186 mil células terrestres
  a 500 m), mas duplica o motor e exige enviar máscaras com posições protegidas e
  camadas de licença não verificada.
- **Servidor remoto já:** depende de infraestrutura, autenticação e governança
  ainda indefinidas.

## Consequências

- O primeiro backend do projeto, restrito à máquina do usuário, só surge no P2 e
  depende de autorização própria.
- Sem o serviço, o portal não recalcula.
