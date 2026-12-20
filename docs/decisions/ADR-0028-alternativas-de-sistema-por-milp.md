# ADR-0028 — Alternativas de sistema por fonte (módulo `geoinfra.netopt`)

Data: 15/12/2026. Situação: **ACCEPTED** (15/12/2026: redução de rede aplicada como padrão; ver "Decisão de
15/12/2026" abaixo).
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

**Reduções propostas (a 1 foi aplicada em 15/12/2026, abaixo):** (1) restringir a rede da configuração `b`/`d` às rotas
R0 (uma por fonte) — ótimo em 0,17 s, ao custo de não considerar as rotas alternativas P1 a P3;
(2) incluir R0 + P1 só com solução inicial (exige `highspy`, que aceita ponto de partida; o
`scipy.milp` não); (3) heurística primal (árvore de caminhos mínimos com classes por fluxo
agregado) como solução de partida e reserva rotulada; (4) K = 4 com folga 5 % quando a oferta
total cabe em uma classe. A oferta total do SP (8.422 kt/ano) excede a maior classe
(5.840 kt/ano); só as 5 arestas de chegada ao REPLAN permitem a meta de igualdade.

## Decisão de 15/12/2026: rede compartilhada como resultado padrão

1. **Opção `network_scope`** (`reference_routes`, padrão; `all_routes`). Em `reference_routes` as
   configurações `b` e `d` usam só os trechos das rotas R0; `c` usa R0 ∪ trechos que correm ao
   longo da faixa OSBRA/GASBOL. Nome exibido: "rede compartilhada (rotas de referência)".
   `all_routes` é a versão completa: lenta, com limite de tempo, status `feasible_not_proven`
   quando há solução sem prova e `no_solution_in_time` sem solução. Não perde nada: só o ótimo
   deixa de considerar as rotas P1 a P3 (o resultado é "ótimo na rede restrita").
2. **`edge.reference`**: o construtor do grafo grava, em cada trecho cujos vértices estão todos
   em células de uma faixa, os identificadores das faixas. É geometria de trajeto, não prova de
   disponibilidade da faixa (ADR-0024). No SP/W1: 93 trechos, 116 km (47 OSBRA, 46 GASBOL); R0
   usa 14 deles. Grafos e manifestos do SP regenerados; o do ES não tem faixa.
3. **Configuração `c`**: tronco sobre a faixa, com a redução de custo da faixa compartilhada do
   ADR-0024 (padrão 0 %, hipótese; exige acordo com o operador). A regra "o ramal não sai do
   tronco" só vale em `all_routes`: em R0 as duas faixas começam no REPLAN e quase todo
   caminho R0 passa por um nó do tronco, e a regra entregava apenas 2.329 de 8.422 kt/ano;
   com R0 ∪ trechos da faixa o MILP completo não achou solução em 60 s. O aviso do resultado
   diz que a regra não foi aplicada.
4. **Padrão ao carregar**: `b` e `c`; `a` (rotas independentes) segue disponível para
   comparação. O ES continua só com `a` (ADR-0030).
5. **Tabela**: tronco (km), ramal (km), custo anualizado do sistema, moeda e ano-base, tipo de
   custo (anualizado, parcial) e custo por t. `level1` ganha `pipeline_km_trunk` e
   `pipeline_km_branch`; o CSV exporta as mesmas colunas.
6. **Verificação de ótimos múltiplos**: é uma segunda resolução, tão longa quanto a primeira ou
   mais; a vista dinâmica a deixa desligada (ligável no controle). O padrão do motor continua
   ligado.

**Medidas (preset W1-ibge, 131 fontes; `b` e `c` em `reference_routes`):** `b` e `c` com status
`optimal`; o MILP leva 0,17 a 0,29 s. No motor em Pyodide (Node), com o motor já carregado e a
verificação desligada, `b` + `c` juntos levam 1,1 a 1,5 s (< 2 s), com paridade com o Python
nativo ≤ 2·10⁻¹⁶ (relativo); a montagem do modelo foi reduzida (balanço de fluxo em uma
passagem pelos arcos). A medida registra-se em `_timings.json` (`fetch_ms`, `solve_ms`) e o
teste `test_shared_networks_solve_in_under_two_seconds_after_the_engine_loads` a impõe.

**Consequência a declarar:** com `reference_routes`, os presets W2-ibge, W3-ibge e P-ana saem
`infeasible` sob a regra de igualdade (a árvore R0 concentra a oferta em poucos trechos de
chegada); a mensagem sugere `network_scope=all_routes` ou penalidade de déficit. W1-ibge e a
sensibilidade r2 saem ótimos. Os quilômetros de ramal não são comparáveis a "coleta" de estudos
externos: o grafo leva cada fonte ao REPLAN por corredores novos e usa só 16 km de trechos de
faixa em `c`.

## Decisão de 15/12/2026 (2): a página nunca quebra; todo status é legível

- **Defeito reproduzido** (Chromium/Playwright, carga padrão, SP, b+c, sem erro de console nem de
  página): o estado ficava em "Calculando" sem fim. O worker de módulo usava `await import(...)`
  no topo e só então definia `onmessage`; a primeira mensagem (`run`) chegava antes e era
  descartada, e a segunda (nova chamada) funcionava. Correção: `onmessage` síncrono e Pyodide
  carregado sob demanda. F5 e Ctrl+F5 conferidos.
- **Esqueleto único**: `level1`, `balance`, `level2`, `geojson`, `solver`, `seal` e `warnings`
  existem em todo status; sem solução, os valores de custo, km e fluxo são `null` (nunca chave
  ausente) e `level1.status_reason` traz o motivo. Testes em Python (`test_netopt_scope`) e em JS
  (`dynamic.test.cjs`) para `optimal`, `feasible_not_proven`, `infeasible`, `no_solution_in_time`
  e um status desconhecido.
- **Interface**: leitura de custo, km e fluxo só passa por `hasSolution`; a linha sem solução
  mostra o status, o motivo do motor e sugestões (penalidade de déficit, todas as rotas, outro
  preset, mais tempo), sem custos; as demais linhas, o mapa e o gráfico seguem. Uma falha ao
  desenhar uma parte vira aviso legível, não página em branco.
- **Padrões**: preset de critérios "all-sp1c-sources" (o do Petrobras segue disponível, não é o
  padrão); entrega por **penalidade de déficit de 1.000.000 por kt (1.000 por t), HIPÓTESE sem
  fonte** (cerca de dez vezes o custo médio por tonelada do preset base), no SP; campo vazio
  volta à igualdade. Com ela, W2-ibge, W3-ibge e P-ana saem `optimal` com déficit declarado
  (≈1.300 a 1.570 kt/ano sem entrega nos três; é resultado, não erro). O motor segue sem
  penalidade por padrão, e o ES não muda (só `a`, igualdade). O selo marca a penalidade padrão
  como HIPÓTESE e a editada como USUÁRIO.
- **CI**: `tests/smoke/test_portal_smoke.py` (Playwright) carrega a página, espera o motor e exige
  linha de resultado ou status legível, sem erro de página, em cada preset do SP, após F5, com
  a igualdade inviável e no ES; o job `portal-smoke` o torna obrigatório.

## Limites

- Custo por aresta no limite superior da classe (superestimativa até 19 % com K = 6, ADR-0027);
  abaixo de 292 kt/ano a vazão fica fora do domínio da fonte (McCollum e Ogden): calculado e
  sinalizado. Quase todo trecho de fonte individual do SP cai nesse caso.
- Compressão, condicionamento, carga e descarga em hub e terminais: "não incluído"; todo total é
  parcial.
- Fontes são nós do grafo e podem servir de passagem; a conexão vem só das arestas do grafo.
- A matriz rodoviária do SP existe. Até 15/12/2026 `modes.road.enabled` era falso no SP; desde o
  ADR-0035 a REPLAN é destino rodoviário (HIPÓTESE) e `d` e `e` são geradas. Rail não tem matriz
  em nenhum piloto e não está habilitada no SP.
- O grafo do ES tem oferta só no nó O3 (394 kt/ano central); O1 e O2 ficam excluídos até haver
  oferta (`supply_override_kt`, origem `USUÁRIO`). Nada é estimado.
- Alternativas de triagem: não são rota aprovada, viabilidade nem validação de engenharia.

## Decisão de 16/12/2026: folga relativa padrão de 1e-7 (pendência do ADR-0038)

Com a penalidade de déficit, o termo de penalidade domina o objetivo, e a folga de 1 % aceitava redes mais
caras que o ótimo. Medidas de `b` e `c` no SciPy/HiGHS nativo (penalidade de 1.000.000 por kt, HIPÓTESE;
sem verificação de ótimos múltiplos; limite de 600 s), comparando a folga de 1 % com 1e-6. A diferença é
`(valor a 1 % − valor a 1e-6) / valor a 1e-6`. "Custo" é o objetivo anual (transporte + penalidade). Todos
os casos saíram `optimal`.

| Piloto | Preset | Alt. | Folga atingida a 1 % | Custo | LCOT | Entregue | Tempo 1 % / 1e-6 (s) |
|---|---|---|---|---|---|---|---|
| SP | W1-ibge | b | 0 | 0,000 % | 0,000 % | 0,000 % | 0,1 / 0,1 |
| SP | W1-ibge | c | 0,0078 % | 0,041 % | 0,041 % | 0,000 % | 5,7 / 9,2 |
| SP | W2-ibge | b | 0,19 % | **0,383 %** | **1,034 %** | −0,035 % | 0,8 / 4,7 |
| SP | W2-ibge | c | 0,0072 % | 0,070 % | 0,070 % | 0,000 % | 4,6 / 7,5 |
| SP | W3-ibge | b | 0,15 % | 0,086 % | **0,288 %** | 0,000 % | 0,8 / 8,1 |
| SP | W3-ibge | c | 0,0024 % | 0,000 % | 0,000 % | 0,000 % | 4,6 / 13,0 |
| SP | P-ana | b | 0,039 % | 0,036 % | **−0,166 %** | −0,028 % | 1,0 / 2,1 |
| SP | P-ana | c | 0,0036 % | 0,028 % | 0,028 % | 0,000 % | 5,8 / 10,1 |
| SP | W2-ibge-sensitivity-r2 | b | 0 | 0,000 % | 0,000 % | 0,000 % | 0,0 / 0,0 |
| SP | W2-ibge-sensitivity-r2 | c | 0,21 % | **1,064 %** | **−4,862 %** | −0,965 % | 2,1 / 2,6 |
| ES | corridors-8E | b | 0 | 0,000 % | 0,000 % | 0,000 % | 0,2 / 0,2 |
| ES | corridors-8E | c | 0 | 0,000 % | 0,000 % | 0,000 % | 0,1 / 0,1 |

A mudança passa de 0,1 % em quatro casos. **O padrão de `mip_rel_gap` passa a ser 1e-7** (motor e painel),
o mesmo valor do teto de `d`. Com 1e-7 os doze casos dão os mesmos custos que com 1e-6, em até 11 s no
nativo. Diferença para `d`: em `b` e `c` é o padrão, não um teto, e quem alterar o campo (origem USUÁRIO)
obtém a folga que pediu; a tabela do portal mostra a folga atingida, o tempo e o motivo da parada.
`docs/results/` foi regenerado.
