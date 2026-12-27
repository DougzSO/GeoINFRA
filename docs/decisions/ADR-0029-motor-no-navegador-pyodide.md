# ADR-0029 — Motor de custos e alternativas no navegador (Pyodide)

Data: 15/12/2026. Situação: **ACCEPTED** (paridade e medição prontas; falta checagem em
navegador real e no CI do GitHub, que o responsável fará após push e publicação).
Usa o [ADR-0027](ADR-0027-motor-de-custos-por-modal.md) (custos) e o
[ADR-0028](ADR-0028-alternativas-de-sistema-por-milp.md) (alternativas por MILP).

Aceito pelo responsável em 27/12/2026; a conferência visual será feita ao final.

## Decisão

1. **Motor:** o mesmo Python (`geoinfra.costs`, `netopt`, `parameters`, `engine`) roda no
   navegador sob Pyodide 314.0.8 (Python 3.14.2), em Web Worker. Entrada única:
   `geoinfra.engine.run_json`. API da página: `ModelarEngine.run(pilot_id, preset, params)`.
2. **Wheel mínimo** (`scripts/build_modelar_engine.py`): 49.339 bytes, determinístico, sem
   dados geoespaciais. Os JSON de parâmetros de custo seguem dentro de `geoinfra/_data/`.
3. **Solver:** `scipy.optimize.milp` (HiGHS) funciona no Pyodide. O fallback `highspy` **não foi
   necessário** e não é carregado. O `networkx` funciona, mas o motor não o usa (caminhos
   mínimos por `heapq`); ele fica fora do worker porque arrasta matplotlib, pillow e outros.
4. **Contrato do piloto:** o `pilot.yaml` é compilado em JSON no build, **só** para
   `run_in_portal: true`. Na data desta ADR só o SP; o ES passou a ser compilado pelo
   [ADR-0030](ADR-0030-es-no-portal-como-demonstracao.md) (somente configuração `a`, com aviso).
5. **ES no teste de paridade:** autorizado pelo responsável. O harness usa
   `require_portal=False` (também para a configuração `b` do ES, fora do ADR-0030); a página e o
   worker nunca o definem.
6. **Opções recusadas:** `engine` aceita só as opções listadas em `COST_OPTIONS` e
   `MODEL_OPTIONS`; qualquer outra gera erro (nada é ignorado em silêncio).

## Paridade (CI: job `engine-parity`; teste `tests/test_engine_parity.py`)

Pyodide (Node) contra Python nativo, 7 casos, todos os números com diferença relativa ≤ 1e-9
(piso absoluto 1e-12); só os campos `timing` e `seconds` ficam de fora. Diferença relativa
máxima observada: **5,4e-15**.

| Caso | Configurações |
|---|---|
| SP W1-ibge, W2-ibge, W3-ibge, P-ana, W2-ibge-sensitivity-r2 | a |
| SP W1-ibge, `variant: high`, `target_currency: BRL` | a |
| ES corridors-8E (só no teste) | a, b |

## Medição (15/12/2026)

**Tamanho baixado na primeira visita** (bytes transferidos pela jsDelivr, com br/gzip; versão
fixa v314.0.8):

| Arquivo | Transferido | Sem compressão |
|---|---|---|
| `pyodide.asm.wasm` | 3.439.687 | 9.597.892 |
| `python_stdlib.zip` | 2.505.155 | 2.545.550 |
| `pyodide.asm.mjs` | 262.080 | 1.250.259 |
| `pyodide.js` | 7.541 | 18.726 |
| `pyodide-lock.json` | 24.708 | 119.077 |
| `numpy` (wheel) | 2.929.885 | 2.960.568 |
| `scipy` (wheel) | 13.870.724 | 14.029.750 |
| **Subtotal CDN** | **23.039.780 (≈ 23,0 MB)** | |
| `geoinfra_engine` (wheel) | 49.339 | |
| `pilots/sp.json` | 2.857 (gzip) | 12.803 |
| grafo W1-ibge + matriz | 167.544 (gzip) | 2.113.298 |

Fecho de dependências de numpy e scipy no `pyodide-lock.json`: só os dois pacotes. Fora da
medição: `pyodide.asm.mjs` é o arquivo que o `pyodide.js` carrega na v314 (não verificado em
navegador); as compressões do GitHub Pages podem diferir das medidas.
Visitas seguintes reutilizam o cache do navegador (não medido aqui).

**Tempos** (Node 24.15.0, Pyodide 314.0.8, esta máquina; os pacotes saíram do cache local, logo
os tempos de carga **não** incluem rede):

| Fase | Tempo |
|---|---|
| `loadPyodide` | 3,1 s |
| `numpy` + `scipy` (do cache) | 3,2 s |
| desempacotar wheel + importar o motor | 4,0 s |
| **Carga total (sem rede)** | **≈ 10,3 s** |

Execução **depois de carregado**, 7 repetições, configuração `a` (rotas independentes):

| Preset | Mediana | Mín. – máx. |
|---|---|---|
| W1-ibge (base do SP, 131 fontes) | **0,35 s** | 0,29 – 0,44 s |
| W2-ibge | 0,29 s | 0,27 – 0,41 s |
| W3-ibge | 0,26 s | 0,24 – 0,40 s |
| P-ana | 0,33 s | 0,29 – 0,48 s |
| W2-ibge-sensitivity-r2 | 0,06 s | 0,05 – 0,06 s |

A execução com o grafo já lido do disco (fetch local) leva ≈ 0,36 s no W1 (mediana); numa
rede real somam-se os 167 kB do grafo e da matriz.

## Critério de conclusão

- Paridade: **7 de 7** (6 de 6 do SP mais o ES).
- Tempo após carregar < 2 s no preset base do SP: **atendido para a configuração `a`**
  (mediana 0,35 s; máximo 0,44 s).
- **Não atendido para a configuração `b`** (rede compartilhada), igual ao ADR-0028: no W1 com
  limite de 10 s, o motor devolveu `no_solution_in_time` e levou **17,6 s** (o limite é do
  solver; a montagem do modelo soma-se a ele). Chamar `run` sem `configs` inclui `b` e, no
  limite padrão de 60 s, não cabe em 2 s. A página deve pedir `configs: ["a"]` até que o
  responsável decida a redução proposta no ADR-0028.
- Tamanho baixado: **≈ 23,0 MB na primeira visita** (97 % é o Pyodide e o scipy).

## Limites

- Os tempos são de Node, não de navegador; carga de rede e cache dependem do usuário.
- O worker (`importScripts`, `fetch`, `crypto.subtle`) não foi executado em navegador aqui;
  seu núcleo (`modelar-engine-core.js`) é o mesmo código exercitado em Node.
- O `importScripts` do Pyodide na jsDelivr não usa SRI; a versão é fixa na URL.
- Alternativas de triagem: não são rota aprovada, viabilidade nem validação de engenharia.
