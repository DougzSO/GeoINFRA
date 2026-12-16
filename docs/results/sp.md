# Resultados do piloto São Paulo

> Gerado por `scripts/build_results_summary.py`. Não editar à mão: rode o script de novo.
> Alternativas de triagem exploratória; não são rotas aprovadas, viabilidade nem engenharia.

Data de geração: 2026-12-16
Commit do código: 15dec4e (com alterações locais)
Hash do contrato do piloto (`pilot.yaml`, JSON canônico): `873f5a6219960481`
Configurações executadas: b, c, d, e · opções: `{"multiple_optima_check": false, "shortfall_penalty_per_kt": 1000000}`
Parâmetros de custo: PIPE-CRF 0,1500 · PIPE-OM 0,0250 (a divisão CAPEX/OPEX deriva do custo da rede com estes dois valores; não é saída separada do motor)

## Dados de entrada por preset

| Preset | Fontes (com oferta) | Destino | Oferta baixa (kt/ano) | Oferta central (kt/ano) | Oferta alta (kt/ano) | Nós | Arestas | Hash dos parâmetros | Hash do grafo |
|---|---|---|---|---|---|---|---|---|---|
| W1-ibge | 131 de 131 | REPLAN | 7.081,6 | 8.422,4 | 9.599,7 | 4.870 | 7.879 | `d0b35e16fe59` | `dbb3b799ba16` |
| W2-ibge | 131 de 131 | REPLAN | 7.081,6 | 8.422,4 | 9.599,7 | 4.845 | 7.782 | `d0b35e16fe59` | `719efff84349` |
| W3-ibge | 131 de 131 | REPLAN | 7.081,6 | 8.422,4 | 9.599,7 | 4.337 | 6.739 | `d0b35e16fe59` | `782c1ffb25c8` |
| P-ana | 131 de 131 | REPLAN | 7.081,6 | 8.422,4 | 9.599,7 | 5.273 | 8.657 | `d0b35e16fe59` | `0783757b1420` |
| W2-ibge-sensitivity-r2 | 24 de 24 | REPLAN | 1.198,3 | 1.425,2 | 1.624,4 | 1.611 | 2.070 | `d0b35e16fe59` | `5d70146cf681` |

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
| W1-ibge | d | optimal | 8.422,4 | 0,0 | 0,0 | 0,0 | 0 | 459.732.069 | 0 | 459.732.069 | 54,58 | USD · 2024 | LITERATURA+HIPÓTESE |
| W1-ibge | e | optimal | 8.422,4 | 0,0 | 0,0 | 0,0 | 0 | 459.732.069 | 0 | 459.732.069 | 54,58 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge | b | optimal | 6.853,2 | 1.569,2 | 6,4 | 6.310,9 | 503.447.359 | 83.907.893 | 1.569.156.000 | 2.156.511.252 | 85,70 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge | c | optimal | 8.422,4 | 0,0 | 942,1 | 6.152,6 | 587.477.485 | 97.912.914 | 0 | 685.390.399 | 81,38 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge | d | optimal | 8.422,4 | 0,0 | 0,0 | 0,0 | 0 | 459.732.069 | 0 | 459.732.069 | 54,58 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge | e | optimal | 8.422,4 | 0,0 | 0,0 | 0,0 | 0 | 459.732.069 | 0 | 459.732.069 | 54,58 | USD · 2024 | LITERATURA+HIPÓTESE |
| W3-ibge | b | optimal | 7.077,4 | 1.345,0 | 22,5 | 6.057,4 | 491.136.223 | 81.856.037 | 1.344.981.000 | 1.917.973.260 | 80,96 | USD · 2024 | LITERATURA+HIPÓTESE |
| W3-ibge | c | optimal | 8.422,4 | 0,0 | 943,7 | 5.969,0 | 573.542.770 | 95.590.462 | 0 | 669.133.232 | 79,45 | USD · 2024 | LITERATURA+HIPÓTESE |
| W3-ibge | d | optimal | 8.422,4 | 0,0 | 0,0 | 0,0 | 0 | 459.732.069 | 0 | 459.732.069 | 54,58 | USD · 2024 | LITERATURA+HIPÓTESE |
| W3-ibge | e | optimal | 8.422,4 | 0,0 | 0,0 | 0,0 | 0 | 459.732.069 | 0 | 459.732.069 | 54,58 | USD · 2024 | LITERATURA+HIPÓTESE |
| P-ana | b | optimal | 7.113,4 | 1.309,0 | 46,8 | 7.323,0 | 576.541.100 | 96.090.183 | 1.308.965.000 | 1.981.596.283 | 94,56 | USD · 2024 | LITERATURA+HIPÓTESE |
| P-ana | c | optimal | 8.422,4 | 0,0 | 944,7 | 6.205,5 | 591.963.987 | 98.660.665 | 0 | 690.624.652 | 82,00 | USD · 2024 | LITERATURA+HIPÓTESE |
| P-ana | d | optimal | 8.422,4 | 0,0 | 0,0 | 0,0 | 0 | 459.732.069 | 0 | 459.732.069 | 54,58 | USD · 2024 | LITERATURA+HIPÓTESE |
| P-ana | e | optimal | 8.422,4 | 0,0 | 0,0 | 0,0 | 0 | 459.732.069 | 0 | 459.732.069 | 54,58 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge-sensitivity-r2 | b | optimal | 1.425,2 | 0,0 | 3,4 | 2.975,2 | 222.520.835 | 37.086.806 | 0 | 259.607.640 | 182,16 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge-sensitivity-r2 | c | optimal | 1.411,4 | 13,8 | 836,7 | 1.212,2 | 162.328.852 | 27.054.809 | 13.758.000 | 203.141.661 | 134,18 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge-sensitivity-r2 | d | optimal | 1.425,2 | 0,0 | 0,0 | 0,0 | 0 | 82.729.747 | 0 | 82.729.747 | 58,05 | USD · 2024 | LITERATURA+HIPÓTESE |
| W2-ibge-sensitivity-r2 | e | optimal | 1.425,2 | 0,0 | 0,0 | 0,0 | 0 | 82.729.747 | 0 | 82.729.747 | 58,05 | USD · 2024 | LITERATURA+HIPÓTESE |

## Dispersão do LCOT entre as fontes

| Preset | Alt. | Fontes atendidas | LCOT mínimo | LCOT mediano | LCOT máximo |
|---|---|---|---|---|---|
| W1-ibge | b | 131 | 3,65 | 97,20 | 191,00 |
| W1-ibge | c | 131 | 3,48 | 75,39 | 164,94 |
| W1-ibge | d | 131 | 9,80 | 49,92 | 96,13 |
| W1-ibge | e | 131 | 9,80 | 49,92 | 96,13 |
| W2-ibge | b | 95 | 3,42 | 73,52 | 169,32 |
| W2-ibge | c | 131 | 3,50 | 75,99 | 166,08 |
| W2-ibge | d | 131 | 9,80 | 49,92 | 96,13 |
| W2-ibge | e | 131 | 9,80 | 49,92 | 96,13 |
| W3-ibge | b | 98 | 3,35 | 75,59 | 157,13 |
| W3-ibge | c | 131 | 2,97 | 74,08 | 162,54 |
| W3-ibge | d | 131 | 9,80 | 49,92 | 96,13 |
| W3-ibge | e | 131 | 9,80 | 49,92 | 96,13 |
| P-ana | b | 104 | 3,66 | 81,52 | 186,14 |
| P-ana | c | 131 | 3,53 | 73,00 | 168,93 |
| P-ana | d | 131 | 9,80 | 49,92 | 96,13 |
| P-ana | e | 131 | 9,80 | 49,92 | 96,13 |
| W2-ibge-sensitivity-r2 | b | 24 | 37,92 | 162,68 | 304,42 |
| W2-ibge-sensitivity-r2 | c | 23 | 28,94 | 122,27 | 202,93 |
| W2-ibge-sensitivity-r2 | d | 24 | 20,03 | 53,72 | 90,69 |
| W2-ibge-sensitivity-r2 | e | 24 | 20,03 | 53,72 | 90,69 |

## Modal por usina

| Preset | Alt. | Usinas por modal | LCOT por modal (moeda/t) |
|---|---|---|---|
| W1-ibge | b | duto: 131 | duto 103,61 |
| W1-ibge | c | duto: 131 | duto 80,71 |
| W1-ibge | d | caminhão: 131 | caminhão 54,58 |
| W1-ibge | e | caminhão: 131 | caminhão 54,58 |
| W2-ibge | b | duto: 95 | duto 85,70 |
| W2-ibge | c | duto: 131 | duto 81,38 |
| W2-ibge | d | caminhão: 131 | caminhão 54,58 |
| W2-ibge | e | caminhão: 131 | caminhão 54,58 |
| W3-ibge | b | duto: 98 | duto 80,96 |
| W3-ibge | c | duto: 131 | duto 79,45 |
| W3-ibge | d | caminhão: 131 | caminhão 54,58 |
| W3-ibge | e | caminhão: 131 | caminhão 54,58 |
| P-ana | b | duto: 104 | duto 94,56 |
| P-ana | c | duto: 131 | duto 82,00 |
| P-ana | d | caminhão: 131 | caminhão 54,58 |
| P-ana | e | caminhão: 131 | caminhão 54,58 |
| W2-ibge-sensitivity-r2 | b | duto: 24 | duto 182,16 |
| W2-ibge-sensitivity-r2 | c | duto: 23 | duto 134,18 |
| W2-ibge-sensitivity-r2 | d | caminhão: 24 | caminhão 58,05 |
| W2-ibge-sensitivity-r2 | e | caminhão: 24 | caminhão 58,05 |

**Por que d tem um só modal.** O MILP de d escolhe, por usina, o menor custo entre a rede compartilhada e o caminhão até a REPLAN. Em P-ana, W1-ibge, W2-ibge, W2-ibge-sensitivity-r2, W3-ibge o caminhão saiu mais barato para todas as usinas atendidas (modal único: caminhão); no preset W1-ibge o LCOT de d é 54,58 USD/t (demais alternativas: b 103,61; c 80,71; e 54,58). Isto não mostra que o caminhão é melhor: o custo do caminhão é uma taxa linear por t-km de Stolaroff et al. (2021), CO₂ criogênico, com a liquefação de um valor de navio europeu (transferência de contexto) e **sem terminal**; o da rede não tem compressão; o escopo não é equivalente e nenhuma das duas inclui captura. O recebimento por caminhão na REPLAN é HIPÓTESE (sem terminal documentado). Os km rodoviários vêm da matriz sobre as rodovias do IBGE rasterizadas, não de uma rede viária verificada.

**Ferrovia não habilitada** (sem terminal ferroviário com fonte no contrato do piloto). Nota do contrato: Not enabled. The pilot has no rail terminal with a source: the IPR terminal layers (21, 37, 367) carry no rail attribute and none is registered under reference_infrastructure.terminals. The IBGE rail raster exists (sp1a.ibge_rail, 10,981 cells) but a route on it needs an origin and a destination rail terminal.

## Escopo do custo por modal

| Modal | Inclui | Falta |
|---|---|---|
| duto | duto (capital e O&M) | compressão, condicionamento |
| caminhão | frete (retorno vazio embutido), liquefação | condicionamento, carga e descarga em hub, terminais |

**Escopo não equivalente:** carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); terminais (falta em: caminhão).

Nenhum modal inclui captura.

## d e e com e sem liquefação no caminhão

Liquefação: 5,3 EUR/t de 2009 (Zero Emissions Platform, 2011, valor da cadeia de navio, Europa), convertida pelo IHPC da área do euro e pela taxa USD/EUR do BCE para 7,89 USD/t de 2024. Origem LITERATURA, **transferência de contexto**. Ligada por padrão. Penalidade de déficit de 1.000.000 por kt (HIPÓTESE) nas duas opções.

| Preset | Alt. | Liquefação | Status | Usinas por duto | Usinas por caminhão | Não atendidas | LCOT | Escopo não equivalente |
|---|---|---|---|---|---|---|---|---|
| W1-ibge | d | com | optimal | 0 | 131 | 0 | 54,58 | carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); terminais (falta em: caminhão) |
| W1-ibge | d | sem | optimal | 0 | 131 | 0 | 46,69 | carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); liquefação (falta em: caminhão); terminais (falta em: caminhão) |
| W1-ibge | e | com | optimal | 0 | 131 | 0 | 54,58 | um só modal comparado |
| W1-ibge | e | sem | optimal | 0 | 131 | 0 | 46,69 | um só modal comparado |
| W2-ibge | d | com | optimal | 0 | 131 | 0 | 54,58 | carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); terminais (falta em: caminhão) |
| W2-ibge | d | sem | optimal | 0 | 131 | 0 | 46,69 | carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); liquefação (falta em: caminhão); terminais (falta em: caminhão) |
| W2-ibge | e | com | optimal | 0 | 131 | 0 | 54,58 | um só modal comparado |
| W2-ibge | e | sem | optimal | 0 | 131 | 0 | 46,69 | um só modal comparado |
| W3-ibge | d | com | optimal | 0 | 131 | 0 | 54,58 | carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); terminais (falta em: caminhão) |
| W3-ibge | d | sem | optimal | 0 | 131 | 0 | 46,69 | carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); liquefação (falta em: caminhão); terminais (falta em: caminhão) |
| W3-ibge | e | com | optimal | 0 | 131 | 0 | 54,58 | um só modal comparado |
| W3-ibge | e | sem | optimal | 0 | 131 | 0 | 46,69 | um só modal comparado |
| P-ana | d | com | optimal | 0 | 131 | 0 | 54,58 | carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); terminais (falta em: caminhão) |
| P-ana | d | sem | optimal | 0 | 131 | 0 | 46,69 | carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); liquefação (falta em: caminhão); terminais (falta em: caminhão) |
| P-ana | e | com | optimal | 0 | 131 | 0 | 54,58 | um só modal comparado |
| P-ana | e | sem | optimal | 0 | 131 | 0 | 46,69 | um só modal comparado |
| W2-ibge-sensitivity-r2 | d | com | optimal | 0 | 24 | 0 | 58,05 | carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); terminais (falta em: caminhão) |
| W2-ibge-sensitivity-r2 | d | sem | optimal | 0 | 24 | 0 | 50,16 | carga e descarga em hub (falta em: caminhão); compressão (falta em: duto); liquefação (falta em: caminhão); terminais (falta em: caminhão) |
| W2-ibge-sensitivity-r2 | e | com | optimal | 0 | 24 | 0 | 58,05 | um só modal comparado |
| W2-ibge-sensitivity-r2 | e | sem | optimal | 0 | 24 | 0 | 50,16 | um só modal comparado |

Usinas que mudam de decisão (duto, caminhão ou não atendida) ao ligar ou desligar a liquefação:

| Preset | Alt. | Usinas que mudam |
|---|---|---|
| W1-ibge | d | 0 |
| W1-ibge | e | 0 |
| W2-ibge | d | 0 |
| W2-ibge | e | 0 |
| W3-ibge | d | 0 |
| W3-ibge | e | 0 |
| P-ana | d | 0 |
| P-ana | e | 0 |
| W2-ibge-sensitivity-r2 | d | 0 |
| W2-ibge-sensitivity-r2 | e | 0 |

## Figuras

![LCOT por alternativa](figures/sp-lcot.svg)

![Trechos usados no preset W1-ibge](figures/sp-mapa.svg)

![LCOT por fonte](figures/sp-lcot-fontes.svg)

## Limites

- Linhas retas esquemáticas entre nós do grafo; conexão vem só das arestas do grafo, nunca de proximidade.
- Custos de literatura convertidos por índices dos EUA (ADR-0023) e, na liquefação, da área do euro (ADR-0038); não são custos brasileiros validados.
- Oferta de CO₂ por unidade é estimativa de cenário (classe C), não medição nem fluxo garantido.
- Selos de origem: LITERATURA e HIPÓTESE indicam que pelo menos um parâmetro desses tipos entrou no resultado.

<!-- volatile -->
## Tempo de solução (informativo; varia entre execuções e máquinas)

| Preset | Alt. | Solução (s) | Folga MIP |
|---|---|---|---|
| W1-ibge | b | 0,10 | 0,0e+00 |
| W1-ibge | c | 5,33 | 7,8e-05 |
| W1-ibge | d | 4,01 | 0,0e+00 |
| W1-ibge | e | 0,00 | 0,0e+00 |
| W2-ibge | b | 0,88 | 1,9e-03 |
| W2-ibge | c | 4,55 | 7,2e-05 |
| W2-ibge | d | 0,67 | 0,0e+00 |
| W2-ibge | e | 0,00 | 0,0e+00 |
| W3-ibge | b | 0,83 | 1,5e-03 |
| W3-ibge | c | 4,31 | 2,4e-05 |
| W3-ibge | d | 1,55 | 0,0e+00 |
| W3-ibge | e | 0,00 | 0,0e+00 |
| P-ana | b | 1,00 | 3,9e-04 |
| P-ana | c | 5,63 | 3,6e-05 |
| P-ana | d | 0,80 | 0,0e+00 |
| P-ana | e | 0,00 | 0,0e+00 |
| W2-ibge-sensitivity-r2 | b | 0,03 | 0,0e+00 |
| W2-ibge-sensitivity-r2 | c | 2,06 | 2,1e-03 |
| W2-ibge-sensitivity-r2 | d | 0,03 | 0,0e+00 |
| W2-ibge-sensitivity-r2 | e | 0,00 | 0,0e+00 |
