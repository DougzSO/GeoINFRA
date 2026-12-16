# Resultados do piloto Espírito Santo

> Gerado por `scripts/build_results_summary.py`. Não editar à mão: rode o script de novo.
> Alternativas de triagem exploratória; não são rotas aprovadas, viabilidade nem engenharia.

Data de geração: 2026-12-16
Commit do código: 5eec5a9 (com alterações locais)
Hash do contrato do piloto (`pilot.yaml`, JSON canônico): `e9ec63931541ba86`
Configurações executadas: a · opções: `{"multiple_optima_check": false}`
Parâmetros de custo: PIPE-CRF 0,1500 · PIPE-OM 0,0250 (a divisão CAPEX/OPEX deriva do custo da rede com estes dois valores; não é saída separada do motor)

## Dados de entrada por preset

| Preset | Fontes (com oferta) | Destino | Oferta baixa (kt/ano) | Oferta central (kt/ano) | Oferta alta (kt/ano) | Nós | Arestas | Hash dos parâmetros | Hash do grafo |
|---|---|---|---|---|---|---|---|---|---|
| corridors-8E | 1 de 3 | D1, D2 | 229,6 | 394,0 | 558,5 | 1.623 | 1.941 | `6b3de19e6444` | `e23e9cc4900b` |

## Base de oferta e grade (lidas do contrato do piloto)

- Tabela de oferta: 5 registros (classe estimated, hypothesis only: 1, classe unknown: 4).
- Maior oferta individual (cenário central): 394,0 kt por unidade e período declarado.
- Unidade da oferta no contrato: kt CO2 per unstated period. Period is not stated in the source layers; annualisation is none. Only O3 has a value (hypothesis from the 10B-1 candidate scenarios, ClimateTrace 2023 layer value times a capture range); O1, O2 and C1 have no value and stay excluded and visible.
- Grade: células de 250 m.
- Rede de referência (ADR-0034): um nó de tronco a cada 10 km.

## Resultados por alternativa

Valores anuais em USD de 2024 (moeda e ano-base na tabela). LCOT = custo anualizado de transporte do sistema dividido pelo CO₂ entregue; é parcial (itens não incluídos abaixo) e não inclui captura. O LCOT não inclui a penalidade de déficit: uma alternativa que entrega menos (coluna "Não atendido") não é comparável com outra que entrega tudo.

| Preset | Alt. | Status | Entregue (kt/ano) | Não atendido (kt/ano) | Tronco (km) | Ramal (km) | CAPEX anualizado | OPEX | Penalidade de déficit | Custo anual (com penalidade) | LCOT | Moeda · ano | Selos |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| corridors-8E | a | optimal | 394,0 | 0,0 | 0,2 | 190,7 | 14.153.451 | 2.358.909 | 0 | 16.512.360 | 41,91 | USD · 2024 | LITERATURA+HIPÓTESE |

## Dispersão do LCOT entre as fontes

| Preset | Alt. | Fontes atendidas | LCOT mínimo | LCOT mediano | LCOT máximo |
|---|---|---|---|---|---|
| corridors-8E | a | 1 | 41,91 | 41,91 | 41,91 |

## Modal por usina

| Preset | Alt. | Usinas por modal | LCOT por modal (moeda/t) |
|---|---|---|---|
| corridors-8E | a | duto: 1 | duto 41,91 |

**Ferrovia não habilitada** (sem terminal ferroviário com fonte no contrato do piloto). Nota do contrato: The pilot supplies no rail terminals.

## O que o custo não inclui

- compressão não incluída; condicionamento não incluído; liquefação não incluída; carga e descarga em hub não incluídas; terminais não incluídos; descarga, recondicionamento e ramal no destino não incluídos

## Figuras

![LCOT por alternativa](figures/es-lcot.svg)

![Trechos usados no preset corridors-8E](figures/es-mapa.svg)

![LCOT por fonte](figures/es-lcot-fontes.svg)

## Limites

- Linhas retas esquemáticas entre nós do grafo; conexão vem só das arestas do grafo, nunca de proximidade.
- Custos de literatura convertidos por índices dos EUA (ADR-0023); não são custos brasileiros validados.
- HYPOTHETICAL DEMONSTRATION. ES has one supply node with a hypothesised offer (O3, class HIPÓTESE) and hypothetical resistance-index corridors: the result is neither a route, a cost estimate for a real asset, nor a feasibility claim (ADR-0010, ADR-0030, ADR-0036). Truck and the reference network use declared hypotheses (UTGC Cacimbas as entry point; gas lines of the 8A inventory as right of way, reuse for CO2 not presumed).
- Selos de origem: LITERATURA e HIPÓTESE indicam que pelo menos um parâmetro desses tipos entrou no resultado.

<!-- volatile -->
## Tempo de solução (informativo; varia entre execuções e máquinas)

| Preset | Alt. | Solução (s) | Folga MIP |
|---|---|---|---|
| corridors-8E | a | 0,00 | 0,0e+00 |
