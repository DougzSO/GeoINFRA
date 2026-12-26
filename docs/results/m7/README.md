# M7: curvas de custo e sensibilidade

> Gerado por `scripts/build_sensitivity.py`. Não editar à mão: rode o script de novo.
> Custos de literatura estrangeira, parciais. Não são custos brasileiros validados.

Valores em USD de 2024 por tonelada de CO₂. Vazões, distâncias e casos de referência são escolhas ilustrativas deste relatório.

**Os modais não têm o mesmo escopo.** O duto não inclui compressão nem condicionamento. Caminhão, ferrovia e navio incluem liquefação, mas não terminais, e nenhum inclui condicionamento. A comparação entre modais é indicativa.

## Curvas

![LCOT por distância, 0,2 Mt/ano](curvas-200kt.svg)

![LCOT por distância, 1,0 Mt/ano](curvas-1000kt.svg)

![LCOT por distância, 3,0 Mt/ano](curvas-3000kt.svg)

## Distâncias de equilíbrio

Interpoladas numa grade de 20 km. Um par que não aparece não se cruza entre 20 e 800 km.

| Vazão (Mt/ano) | Mais barato abaixo | Mais barato acima | km | Fora do domínio |
|---|---|---|---|---|
| 0,2 | duto | caminhão | 66 | sim |
| 0,2 | duto | ferrovia | 53 | sim |
| 0,2 | duto | navio | 73 | sim |
| 0,2 | caminhão | ferrovia | 30 | não |
| 0,2 | caminhão | navio | 82 | sim |
| 0,2 | ferrovia | navio | 170 | sim |
| 1,0 | duto | ferrovia | 208 | não |
| 1,0 | duto | navio | 191 | sim |
| 1,0 | caminhão | ferrovia | 30 | não |
| 1,0 | caminhão | navio | 82 | sim |
| 1,0 | ferrovia | navio | 170 | sim |
| 3,0 | duto | navio | 378 | não |
| 3,0 | caminhão | ferrovia | 30 | não |
| 3,0 | caminhão | navio | 82 | sim |
| 3,0 | ferrovia | navio | 170 | sim |

## Sensibilidade (um fator por vez)

### Duto, 1,0 Mt/ano, 100 km: base 9,68

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| linha de CAPEX do duto | 5,44 | 15,95 | 10,52 | McCollum e Ogden (2006), linhas baixa e alta (envelope de estudos) |
| fator de terreno (PIPE-FT) | 8,80 | 11,44 | 2,64 | HIPÓTESE registrada, 1,0 a 1,3 |
| vazão (cenários de oferta) | 10,84 | 8,89 | 1,94 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-pipeline-1000kt-100km.svg)

### Caminhão, 1,0 Mt/ano, 100 km: base 22,10

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 14,21 | 22,10 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 22,10 | 22,10 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-road-1000kt-100km.svg)

### Ferrovia, 1,0 Mt/ano, 100 km: base 16,08

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 8,19 | 16,08 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 16,08 | 16,08 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-rail-1000kt-100km.svg)

### Duto, 1,0 Mt/ano, 300 km: base 33,51

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| linha de CAPEX do duto | 17,42 | 55,21 | 37,79 | McCollum e Ogden (2006), linhas baixa e alta (envelope de estudos) |
| fator de terreno (PIPE-FT) | 30,47 | 39,61 | 9,14 | HIPÓTESE registrada, 1,0 a 1,3 |
| vazão (cenários de oferta) | 37,51 | 30,78 | 6,73 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-pipeline-1000kt-300km.svg)

### Caminhão, 1,0 Mt/ano, 300 km: base 50,51

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 42,62 | 50,51 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 50,51 | 50,51 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-road-1000kt-300km.svg)

### Ferrovia, 1,0 Mt/ano, 300 km: base 27,34

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 19,45 | 27,34 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 27,34 | 27,34 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-rail-1000kt-300km.svg)

### Duto, 3,0 Mt/ano, 100 km: base 4,74

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| linha de CAPEX do duto | 2,66 | 9,21 | 6,55 | McCollum e Ogden (2006), linhas baixa e alta (envelope de estudos) |
| fator de terreno (PIPE-FT) | 4,31 | 5,60 | 1,29 | HIPÓTESE registrada, 1,0 a 1,3 |
| vazão (cenários de oferta) | 5,31 | 4,36 | 0,95 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-pipeline-3000kt-100km.svg)

### Caminhão, 3,0 Mt/ano, 100 km: base 22,10

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 14,21 | 22,10 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 22,10 | 22,10 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-road-3000kt-100km.svg)

### Ferrovia, 3,0 Mt/ano, 100 km: base 16,08

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 8,19 | 16,08 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 16,08 | 16,08 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-rail-3000kt-100km.svg)

### Duto, 3,0 Mt/ano, 300 km: base 16,41

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| linha de CAPEX do duto | 8,53 | 31,88 | 23,35 | McCollum e Ogden (2006), linhas baixa e alta (envelope de estudos) |
| fator de terreno (PIPE-FT) | 14,92 | 19,39 | 4,48 | HIPÓTESE registrada, 1,0 a 1,3 |
| vazão (cenários de oferta) | 18,37 | 15,07 | 3,30 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-pipeline-3000kt-300km.svg)

### Caminhão, 3,0 Mt/ano, 300 km: base 50,51

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 42,62 | 50,51 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 50,51 | 50,51 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-road-3000kt-300km.svg)

### Ferrovia, 3,0 Mt/ano, 300 km: base 27,34

| Fator | Extremo baixo | Extremo alto | Amplitude | Origem da faixa |
|---|---|---|---|---|
| liquefação na cadeia | 19,45 | 27,34 | 7,89 | ADR-0038: opção com e sem liquefação |
| vazão (cenários de oferta) | 27,34 | 27,34 | 0,00 | SP-1c/SP-2, razão baixo/central e alto/central do total de SP |

![tornado](tornado-rail-3000kt-300km.svg)

## Fora da sensibilidade

| Fator | Motivo |
|---|---|
| taxa de desconto (PIPE-CRF) | sem faixa com fonte |
| energia e compressão | não estão no modelo de custo |
| câmbio | saída em USD; só a série do navio (EUR) e a harmonização dependem dele |
| uso de faixa existente (ADR-0024) | sem faixa com fonte |
| tarifas de caminhão, ferrovia e navio | fonte dá um valor único |
| fator de localização Brasil (PIPE-FL) | sem faixa com fonte |
