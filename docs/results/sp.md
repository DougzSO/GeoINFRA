# Resultados do piloto São Paulo

> Gerado por `scripts/build_results_summary.py`. Não editar à mão: rode o script de novo.
> Alternativas de triagem exploratória; não são rotas aprovadas, viabilidade nem engenharia.

Data de geração: 2026-12-16
Commit do código: a26c99b (com alterações locais)
Hash do contrato do piloto (`pilot.yaml`, JSON canônico): `d5a558e0bdf2ccdc`
Configurações executadas: b, c · opções: `{"multiple_optima_check": false, "shortfall_penalty_per_kt": 1000000}`
Parâmetros de custo: PIPE-CRF 0,1500 · PIPE-OM 0,0250 (a divisão CAPEX/OPEX deriva do custo da rede com estes dois valores; não é saída separada do motor)

## Dados de entrada por preset

| Preset | Fontes (com oferta) | Destino | Oferta baixa (kt/ano) | Oferta central (kt/ano) | Oferta alta (kt/ano) | Nós | Arestas | Hash dos parâmetros | Hash do grafo |
|---|---|---|---|---|---|---|---|---|---|
| W1-ibge | 131 de 131 | REPLAN | 7.081,6 | 8.422,4 | 9.599,7 | 4.870 | 7.879 | `97b19f06816e` | `dbb3b799ba16` |
| W2-ibge | 131 de 131 | REPLAN | 7.081,6 | 8.422,4 | 9.599,7 | 4.845 | 7.782 | `97b19f06816e` | `719efff84349` |
| W3-ibge | 131 de 131 | REPLAN | 7.081,6 | 8.422,4 | 9.599,7 | 4.337 | 6.739 | `97b19f06816e` | `782c1ffb25c8` |
| P-ana | 131 de 131 | REPLAN | 7.081,6 | 8.422,4 | 9.599,7 | 5.273 | 8.657 | `97b19f06816e` | `0783757b1420` |
| W2-ibge-sensitivity-r2 | 24 de 24 | REPLAN | 1.198,3 | 1.425,2 | 1.624,4 | 1.611 | 2.070 | `97b19f06816e` | `5d70146cf681` |

## Base de oferta e grade (lidas do contrato do piloto)

- Tabela de oferta: 172 registros (classe C: 143, classe D: 29); com coordenadas: 161.
- Maior oferta individual (cenário central): 194,2 kt por unidade e período declarado.
- Preset de critérios `petrobras-criteria`: oferta acima de 200 kt/ano, a menos de 100 km do tronco (linha reta) (estrito); unidades da tabela acima do limiar de oferta: 0.
- Unidade da oferta no contrato: kt CO2 per year. SP-1c ethanol plants (IPR CCUS layers 4 and 7 allocated by ANP capacity). Peak factor is a state profile, not plant specific.
- Grade: células de 500 m.
- Rede de referência (ADR-0034): um nó de tronco a cada 10 km.

## Resultados por alternativa

Valores anuais em USD de 2024 (moeda e ano-base na tabela). LCOT = custo anualizado de transporte do sistema dividido pelo CO₂ entregue; é parcial (itens não incluídos abaixo) e não inclui captura. O LCOT não inclui a penalidade de déficit: uma alternativa que entrega menos (coluna "Não atendido") não é comparável com outra que entrega tudo.

| Preset | Alt. | Status | Entregue (kt/ano) | Não atendido (kt/ano) | Tronco (km) | Ramal (km) | CAPEX anualizado | OPEX | Penalidade de déficit | Custo anual (com penalidade) | LCOT | Moeda · ano | Selos |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W1-ibge | b | optimal | 8.422,4 | 0,0 | 15,9 | 9.491,5 | 748.011.090 | 124.668.515 | 0 | 872.679.605 | 103,61 | USD · 2024 | LITERATURA+HIPÓTESE |
| W1-ibge | c | optimal | 8.422,4 | 0,0 | 937,5 | 6.096,9 | 582.634.013 | 97.105.669 | 0 | 679.739.682 | 80,71 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge | b | optimal | 6.853,2 | 1.569,2 | 6,4 | 6.310,9 | 503.447.359 | 83.907.893 | 1.569.156.000 | 2.156.511.252 | 85,70 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge | c | optimal | 8.422,4 | 0,0 | 942,1 | 6.152,6 | 587.477.485 | 97.912.914 | 0 | 685.390.399 | 81,38 | USD · 2024 | LITERATURA+HIPÓTESE |
| W3-ibge | b | optimal | 7.077,4 | 1.345,0 | 22,5 | 6.057,4 | 491.136.223 | 81.856.037 | 1.344.981.000 | 1.917.973.260 | 80,96 | USD · 2024 | LITERATURA+HIPÓTESE |
| W3-ibge | c | optimal | 8.422,4 | 0,0 | 943,7 | 5.969,0 | 573.542.770 | 95.590.462 | 0 | 669.133.232 | 79,45 | USD · 2024 | LITERATURA+HIPÓTESE |
| P-ana | b | optimal | 7.113,4 | 1.309,0 | 46,8 | 7.323,0 | 576.541.100 | 96.090.183 | 1.308.965.000 | 1.981.596.283 | 94,56 | USD · 2024 | LITERATURA+HIPÓTESE |
| P-ana | c | optimal | 8.422,4 | 0,0 | 944,7 | 6.205,5 | 591.963.987 | 98.660.665 | 0 | 690.624.652 | 82,00 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge-sensitivity-r2 | b | optimal | 1.425,2 | 0,0 | 3,4 | 2.975,2 | 222.520.835 | 37.086.806 | 0 | 259.607.640 | 182,16 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge-sensitivity-r2 | c | optimal | 1.411,4 | 13,8 | 836,7 | 1.212,2 | 162.328.852 | 27.054.809 | 13.758.000 | 203.141.661 | 134,18 | USD · 2024 | LITERATURA+HIPÓTESE |

## Dispersão do LCOT entre as fontes

| Preset | Alt. | Fontes atendidas | LCOT mínimo | LCOT mediano | LCOT máximo |
|---|---|---|---|---|---|
| W1-ibge | b | 131 | 3,65 | 97,20 | 191,00 |
| W1-ibge | c | 131 | 3,48 | 75,39 | 164,94 |
| W2-ibge | b | 95 | 3,42 | 73,52 | 169,32 |
| W2-ibge | c | 131 | 3,50 | 75,99 | 166,08 |
| W3-ibge | b | 98 | 3,35 | 75,59 | 157,13 |
| W3-ibge | c | 131 | 2,97 | 74,08 | 162,54 |
| P-ana | b | 104 | 3,66 | 81,52 | 186,14 |
| P-ana | c | 131 | 3,53 | 73,00 | 168,93 |
| W2-ibge-sensitivity-r2 | b | 24 | 37,92 | 162,68 | 304,42 |
| W2-ibge-sensitivity-r2 | c | 23 | 28,94 | 122,27 | 202,93 |

## O que o custo não inclui

- compressão não incluída; condicionamento não incluído; liquefação não incluída; carga e descarga em hub não incluídas; terminais não incluídos; descarga, recondicionamento e ramal no destino não incluídos

## Figuras

![LCOT por alternativa](figures/sp-lcot.svg)

![Trechos usados no preset W1-ibge](figures/sp-mapa.svg)

![LCOT por fonte](figures/sp-lcot-fontes.svg)

## Limites

- Linhas retas esquemáticas entre nós do grafo; conexão vem só das arestas do grafo, nunca de proximidade.
- Custos de literatura convertidos por índices dos EUA (ADR-0023); não são custos brasileiros validados.
- Oferta de CO₂ por unidade é estimativa de cenário (classe C), não medição nem fluxo garantido.
- Selos de origem: LITERATURA e HIPÓTESE indicam que pelo menos um parâmetro desses tipos entrou no resultado.

<!-- volatile -->
## Tempo de solução (informativo; varia entre execuções e máquinas)

| Preset | Alt. | Solução (s) | Folga MIP |
|---|---|---|---|
| W1-ibge | b | 0,10 | 0,0e+00 |
| W1-ibge | c | 7,98 | 7,8e-05 |
| W2-ibge | b | 1,12 | 1,9e-03 |
| W2-ibge | c | 6,27 | 7,2e-05 |
| W3-ibge | b | 1,14 | 1,5e-03 |
| W3-ibge | c | 5,73 | 2,4e-05 |
| P-ana | b | 1,28 | 3,9e-04 |
| P-ana | c | 7,37 | 3,6e-05 |
| W2-ibge-sensitivity-r2 | b | 0,03 | 0,0e+00 |
| W2-ibge-sensitivity-r2 | c | 2,91 | 2,1e-03 |
