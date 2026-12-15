# ADR-0028 — Alternativas de sistema por fonte (módulo `geoinfra.netopt`)

Data: 15/12/2026. Situação: **PROPOSED** (implementação e testes prontos; formato dos níveis 1 e 2
e redução de tempo aguardam confirmação do responsável).
Usa o [ADR-0024](ADR-0024-faixas-osbra-gasbol-corredores-alternativos.md) (faixa de referência),
o [ADR-0026](ADR-0026-grafo-compacto-de-corredores.md) (grafo) e o
[ADR-0027](ADR-0027-motor-de-custos-por-modal.md) (custos e classes).

## Entradas ausentes

O roadmap v3 (seção 9 e item 2.4) e as saídas dos comandos 5 e 6 não estavam no repositório nem
anexados. Os níveis 1 e 2 abaixo são **a interpretação deste ADR** e precisam ser conferidos
contra o item 2.4 antes de o portal consumi-los.

## Decisão

1. `src/geoinfra/netopt.py` recebe grafo (`corridor-graph/1`), matriz rodoviária (e ferroviária,
   se existir), `NetoptParams` e o `pilot.yaml` já lido. Não cita nenhum piloto: destinos,
   modais habilitados, hubs, capacidades e unidade da oferta vêm dessas entradas.
2. **Configurações** (as de modal não habilitado no piloto não aparecem; o motivo fica em
   `omitted_configurations`):
   `a` rotas independentes (caminho mais curto por fonte, sem compartilhar); `b` rede
   compartilhada; `c` tronco pela infraestrutura de referência com ramais; `d` misto
   (rede + caminhão/ferrovia até destino ou hub); `e` só caminhão.
3. **MILP** (`scipy.optimize.milp`; fallback `highspy`, não exercitado por não estar instalado):
   `y[a,k]` (no máximo uma classe por trecho), vazão ≤ Σ cap_k·y, balanço de massa por nó,
   decisão única por fonte (duto, `z[i,h]` caminhão/ferrovia, ou exclusão). Meta de entrega:
   **igualdade** (padrão: toda fonte atendível; fontes binárias, então meta parcial exige
   subconjunto exato) ou **penalidade** por kt não atendido (parâmetro `shortfall_penalty_per_kt`,
   sem valor padrão). Capacidade de destino só se o `pilot.yaml` tiver número (`ausente` = sem
   restrição). A capacidade das classes usa `min(cap_k, oferta total)` para reforçar o MILP.
4. **Configuração `c`** (ADR-0024): o tronco são as arestas com campo `reference` no grafo;
   um ramal nunca sai de um nó que toca o tronco. A redução por faixa compartilhada tem padrão
   **0 %** (`HIPÓTESE`; qualquer outro valor vira `USUÁRIO`) e todo resultado que use o tronco
   leva o aviso "exige acordo com o operador; não é direito de passagem".
   **O grafo atual não marca arestas de referência** (só nós `reference_entry`): `c` não é gerada
   e o motivo fica registrado. Reconstruir o trecho-tronco pela posição dos nós de entrada foi
   testado e descartado (rotas que começam ou terminam sobre a faixa tornam a paridade
   ambígua). Proposta: o construtor passar a gravar `edge.reference`; isso exige regenerar os
   grafos e não foi feito aqui.
5. **Alocação do custo compartilhado**: `flow_km` (padrão; t·km com mistura perfeita nos nós) ou
   `flow`. Trechos de caminhão e ferrovia são atribuídos direto à fonte. A regra usada vai em
   `level1.allocation` e em `allocation` do resultado. Com ciclo no fluxo, `flow_km` não é
   definido e o resultado cai para `flow`, com aviso.
6. **Saída** (`netopt/1`): `level1` (custo total e por parte, entregue, meta, decisões,
   km por classe, alerta territorial, ótimos múltiplos), `level2` (fontes, trechos, trajetos
   caminhão/ferrovia), GeoJSON dos trechos usados (geometria simplificada do grafo, ou reta
   esquemática rotulada), `seal` (`run_id`, SHA-256 dos parâmetros e do grafo, origens por
   parâmetro e selos `LITERATURA`/`HIPÓTESE` pela regra do ADR-0023), `warnings` (fora do
   domínio, "não incluído", faixa de referência, alertas territoriais, ótimo não provado).
   O custo usa **km físico** do grafo; `km_eq` não entra.
7. **Conferências independentes do solver**: `balance` reconstrói o balanço de massa, as
   capacidades de classe e de destino e a meta a partir das decisões e recalcula o custo;
   `closed` é falso se qualquer uma falhar. Ótimos múltiplos: segunda resolução com corte
   "nenhuma atribuição igual" e custo ≤ ótimo; sinalizada em `level1.multiple_optima`.
8. **P1**: `execution.execute_alternatives` grava pasta imutável (entradas congeladas,
   `snapshot.json` com impressão digital, `results/alternatives.json`, um GeoJSON por
   alternativa, `seal.json`); `verify()` funciona sem alteração. O `run_id` do selo é o nome da
   pasta. Falha vira registro `failed`, não exceção.

## Tempo no preset base do SP (W1-ibge, 131 fontes, 4.608 trechos; scipy 1.17.0 / HiGHS)

| Caso | Binárias | Resultado |
|---|---|---|
| (a) rotas independentes | 131 | ótimo em 0,005 s (chamada completa 0,11 s) |
| (b) K = 6, folga 1 %, limite 60 s | 27.779 | **sem solução viável em 60 s** (>> 2 s) |
| (b) K = 1, folga 5 %, 45 s | 4.739 | viável, folga 66 % |
| (b) K = 3, folga 5 %, 45 s | 13.955 | sem solução em 45 s |
| (b) só rotas R0 (1.330 trechos), K = 6 | 8.111 | **ótimo em 0,17 s** |
| (b) rotas R0 + P1 (2.508 trechos), K = 6 | 15.179 | viável, folga 74 % em 40 s |
| (b) rotas R0 + P1 + P2 (3.539 trechos) | 21.365 | sem solução em 40 s |

Acima de 2 s: registrado. O limite padrão de 60 s e a folga de 1 % ficam como parâmetros; um
resultado sem prova de ótimo sai como `feasible_not_proven` (com a folga) e sem solução como
`no_solution_in_time`, nunca como inviável.

**Reduções propostas (não aplicadas):** (1) restringir a rede da configuração `b`/`d` às rotas
R0 (uma por fonte) — ótimo em 0,17 s, ao custo de não considerar as rotas alternativas P1 a P3;
(2) incluir R0 + P1 só com solução inicial (exige `highspy`, que aceita ponto de partida; o
`scipy.milp` não); (3) heurística primal (árvore de caminhos mínimos com classes por fluxo
agregado) como solução de partida e reserva rotulada; (4) K = 4 com folga 5 % quando a oferta
total cabe em uma classe. A oferta total do SP (8.422 kt/ano) excede a maior classe
(5.840 kt/ano); só as 5 arestas de chegada ao REPLAN permitem a meta de igualdade.

## Limites

- Custo por aresta no limite superior da classe (superestimativa até 19 % com K = 6, ADR-0027);
  abaixo de 292 kt/ano a vazão fica fora do domínio da fonte (McCollum e Ogden): calculado e
  sinalizado. Quase todo trecho de fonte individual do SP cai nesse caso.
- Compressão, condicionamento, carga e descarga em hub e terminais: "não incluído"; todo total é
  parcial.
- Fontes são nós do grafo e podem servir de passagem; a conexão vem só das arestas do grafo.
- A matriz rodoviária do SP existe, mas `modes.road.enabled` é falso: `d` e `e` não são geradas
  para o SP. Rail não tem matriz em nenhum piloto.
- O grafo do ES tem oferta só no nó O3 (394 kt/ano central); O1 e O2 ficam excluídos até haver
  oferta (`supply_override_kt`, origem `USUÁRIO`). Nada é estimado.
- Alternativas de triagem: não são rota aprovada, viabilidade nem validação de engenharia.
